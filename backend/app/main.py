from fastapi import (
    FastAPI,
    Body,
    Depends,
    HTTPException,
    Header,
    Request,
    Response,
    Query,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, ValidationError, field_validator
from sqlalchemy.exc import SQLAlchemyError
from contextlib import asynccontextmanager
from uuid import UUID, uuid4
from datetime import datetime
from pathlib import Path
from collections import defaultdict, deque
import logging, os, csv, io, time, secrets, hashlib, json, threading
from fraudguard_features import Bundle, TYPES
from .store import db, engine, query, one, register, cleanup, persist, SELECT, BATCH

version = os.getenv("MODEL_VERSION", "v1")
model = None
prefix = "/api/v1"
maxbytes = int(os.getenv("MAX_CSV_BYTES", 1048576))
batch_lock = threading.Lock()
buckets = defaultdict(deque)
lock = threading.Lock()


def limit(scope, key, count, period):
    now = time.monotonic()
    with lock:
        if len(buckets) > 5000:
            for k in list(buckets):
                if not buckets[k] or buckets[k][-1] < now - 3600:
                    del buckets[k]
            if len(buckets) > 5000 and (scope, key) not in buckets:
                raise HTTPException(429, "Service busy")
        q = buckets[scope, key]
        while q and q[0] <= now - period:
            q.popleft()
        if len(q) >= count:
            raise HTTPException(429, "Too many requests. Please try later.")
        q.append(now)


@asynccontextmanager
async def lifespan(app):
    global model
    try:
        candidate = Bundle(
            Path(os.getenv("MODEL_PATH", "artifacts/releases")) / version
        )
        assert candidate.meta["version"] == version
        candidate.predict(["TRANSFER"], ["1"])
        model = candidate
    except Exception:
        logging.error("Model verification failed")
    if model:
        try:
            with engine.begin() as c:
                query(c, "SET LOCAL search_path=fraudguard")
                cleanup(c)
                register(c, model)
        except SQLAlchemyError:
            logging.warning("Database unavailable at startup")
        except ValueError:
            model = None
    yield
    engine.dispose()


app = FastAPI(title="FraudGuard · simulated data only", lifespan=lifespan)


def error(r, status, message, fields=None):
    return JSONResponse(
        dict(code=f"FG{status}", message=message, request_id=r.state.id, fields=fields),
        status_code=status,
    )


@app.exception_handler(HTTPException)
async def http_error(r, e):
    return error(r, e.status_code, e.detail)


@app.exception_handler(RequestValidationError)
async def invalid(r, e):
    return error(r, 422, "Check input fields", [list(x["loc"]) for x in e.errors()])


@app.middleware("http")
async def handle(r, call_next):
    r.state.id = uuid4().hex
    start = time.time()
    try:
        if r.method == "POST":
            cap = maxbytes if r.url.path.endswith("/batches") else 4096
            body = bytearray()
            async for chunk in r.stream():
                if len(body) + len(chunk) > cap:
                    return error(r, 413, "Request too large")
                body.extend(chunk)
            r._body = bytes(body)
        res = await call_next(r)
    except SQLAlchemyError:
        res = error(r, 503, "Database unavailable. Retry shortly.")
    except Exception:
        res = error(r, 500, "Unexpected processing error")
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Request-ID"] = r.state.id
    logging.getLogger("uvicorn.error").info(
        json.dumps(
            dict(
                time=start,
                id=r.state.id,
                route=getattr(r.scope.get("route"), "path", "unknown"),
                status=res.status_code,
                ms=round((time.time() - start) * 1000),
                version=version,
                rows=getattr(r.state, "rows", None),
            )
        )
    )
    return res


app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ["ALLOWED_ORIGINS"].split(","),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)


class Transaction(BaseModel, extra="forbid"):
    type: str
    amount: str = Field(pattern=r"^[0-9]{1,9}(\.[0-9]{1,2})?$")

    @field_validator("type")
    @classmethod
    def valid(cls, v):
        if v not in TYPES:
            raise ValueError("Unknown category")
        return v


def fingerprint(token):
    return hashlib.sha256(token.encode()).hexdigest()


def active():
    if model is None:
        raise HTTPException(503, "Model unavailable")
    return model


@app.get(prefix + "/health/live")
def live():
    return {"live": True}


@app.get(prefix + "/health/ready")
def ready(c=Depends(db, scope="function"), b=Depends(active)):
    try:
        register(c, b)
    except ValueError:
        raise HTTPException(503, "Model conflict")
    return {"ready": True, "model": version}


@app.post(prefix + "/sessions")
def create(r: Request, c=Depends(db, scope="function")):
    limit("session", r.client.host, 10, 3600)
    cleanup(c)
    token = secrets.token_urlsafe(32)
    return dict(
        token=token,
        **one(
            c,
            "INSERT INTO guest_sessions(token_hash,expires_at) VALUES(:h, now()+:hours*interval '1 hour') RETURNING expires_at",
            h=fingerprint(token),
            hours=int(os.getenv("SESSION_TTL_HOURS", 24)),
        ),
    )


def session(
    r: Request, authorization: str = Header(""), c=Depends(db, scope="function")
):
    row = query(
        c,
        "SELECT id FROM guest_sessions WHERE token_hash=:h AND expires_at>now()",
        h=fingerprint(authorization[7:] if authorization.startswith("Bearer ") else ""),
    ).first()
    if not row:
        raise HTTPException(401, "Session expired. Try again to start a new session.")
    if r.method == "GET":
        limit("read", row.id, 120, 60)
    return row.id


@app.delete(prefix + "/sessions/current")
def clear(sid=Depends(session), c=Depends(db, scope="function")):
    query(c, "DELETE FROM guest_sessions WHERE id=:sid", sid=sid)
    return {"deleted": True}


key_header = Header(None, alias="Idempotency-Key", max_length=96)


@app.post(prefix + "/predictions")
def predict(
    item: Transaction,
    sid=Depends(session),
    c=Depends(db, scope="function"),
    b=Depends(active),
    key: str | None = key_header,
):
    limit("predict", sid, 30, 60)
    return persist(c, b, sid, [item], key)


@app.get(prefix + "/predictions/{id}")
def prediction(id: UUID, sid=Depends(session), c=Depends(db, scope="function")):
    return one(c, SELECT + " AND p.id=:id", sid=sid, id=id)


@app.get(prefix + "/transactions/{id}")
def transaction(id: UUID, sid=Depends(session), c=Depends(db, scope="function")):
    return one(c, SELECT + " AND t.id=:id", sid=sid, id=id)


@app.get(prefix + "/transactions")
def history(
    q: str = Query("", pattern="^[a-fA-F0-9-]{0,36}$"),
    type: str = "",
    source: str = "",
    flagged: bool | None = None,
    min_amount: float = 0,
    max_amount: float = 1e9,
    min_risk: float = 0,
    max_risk: float = 100,
    start: datetime | None = None,
    end: datetime | None = None,
    batch_id: UUID | None = None,
    cursor: UUID | None = None,
    limit: int = Query(25, ge=1, le=100),
    sid=Depends(session),
    c=Depends(db, scope="function"),
):
    sql = (
        SELECT
        + " AND t.id::text LIKE :q AND t.amount BETWEEN :lo AND :hi AND p.risk_score BETWEEN :min AND :max"
    )
    params = dict(
        sid=sid,
        q=q.lower() + "%",
        lo=min_amount,
        hi=max_amount,
        min=min_risk,
        max=max_risk,
        n=limit + 1,
    )
    for col, val, op in [
        ("t.transaction_type", type, "="),
        ("t.source", source, "="),
        ("p.flagged_for_review", flagged, "="),
        ("t.created_at", start, ">="),
        ("t.created_at", end, "<="),
        ("t.batch_id", batch_id, "="),
    ]:
        if val is not None and val != "":
            key = "p" + str(len(params))
            sql += " AND " + col + op + ":" + key
            params[key] = val
    if cursor:
        sql += " AND (t.created_at,t.id)<(SELECT created_at,id FROM transactions WHERE id=:cursor AND session_id=:sid)"
        params["cursor"] = cursor
    rows = query(
        c, sql + " ORDER BY t.created_at DESC,t.id DESC LIMIT :n", **params
    ).all()
    return dict(
        items=[dict(x) for x in rows[:limit]],
        next=rows[limit - 1].transaction_id if len(rows) > limit else None,
    )


@app.post(prefix + "/batches")
def upload(
    r: Request,
    content: bytes = Body(media_type="text/csv"),
    sid=Depends(session),
    c=Depends(db, scope="function"),
    b=Depends(active),
    key: str | None = key_header,
):
    limit("batch", sid, 3, 600)
    if r.headers.get("content-type", "").split(";")[0] != "text/csv":
        raise HTTPException(415, "Upload UTF-8 CSV")
    if not batch_lock.acquire(False):
        raise HTTPException(429, "Another batch is running")
    try:
        reader = csv.reader(io.StringIO(content.decode("utf-8-sig")), strict=True)
        if next(reader, None) != ["type", "amount"]:
            raise HTTPException(422, "Expected header type,amount")
        items = []
        errors = []
        for i, row in enumerate(reader, 1):
            if i > int(os.getenv("MAX_BATCH_ROWS", 500)):
                raise HTTPException(413, "Too many rows")
            try:
                items.append(
                    Transaction(**dict(zip(["type", "amount"], row, strict=True)))
                )
            except (ValidationError, ValueError):
                errors.append(str(i + 1))
        if errors:
            raise HTTPException(422, "Check CSV lines " + ", ".join(errors))
        if not items:
            raise HTTPException(422, "CSV is empty")
        r.state.rows = len(items)
        return persist(c, b, sid, items, key, True)
    except (UnicodeError, csv.Error):
        raise HTTPException(422, "Malformed UTF-8 CSV")
    finally:
        batch_lock.release()


@app.get(prefix + "/batches")
def batches(sid=Depends(session), c=Depends(db, scope="function")):
    return [dict(x) for x in query(c, BATCH + " ORDER BY created_at DESC", sid=sid)]


@app.get(prefix + "/batches/{id}")
def batch(
    id: UUID,
    page: int = Query(1, ge=1),
    sid=Depends(session),
    c=Depends(db, scope="function"),
):
    summary = one(c, BATCH + " AND id=:id", id=id, sid=sid)
    return dict(
        **summary,
        items=[
            dict(x)
            for x in query(
                c,
                SELECT
                + " AND t.batch_id=:id ORDER BY batch_row_number LIMIT 25 OFFSET :o",
                sid=sid,
                id=id,
                o=(page - 1) * 25,
            )
        ],
    )


@app.get(prefix + "/batches/{id}/export")
def export(id: UUID, sid=Depends(session), c=Depends(db, scope="function")):
    one(c, BATCH + " AND id=:id", id=id, sid=sid)
    stream = io.StringIO()
    writer = csv.DictWriter(
        stream,
        fieldnames="batch_row_number transaction_id type amount fraud_probability risk_score flagged_for_review decision_threshold model_version".split(),
        extrasaction="ignore",
    )
    writer.writeheader()
    writer.writerows(
        query(
            c, SELECT + " AND t.batch_id=:id ORDER BY batch_row_number", sid=sid, id=id
        )
    )
    return Response(
        stream.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=results.csv"},
    )


@app.get(prefix + "/analytics/{kind}")
def analytics(
    kind: str,
    hours: int = Query(24, ge=1, le=24),
    sid=Depends(session),
    c=Depends(db, scope="function"),
):
    expr = {
        "summary": "'all'::text",
        "timeseries": "date_trunc('hour',t.created_at)",
        "types": "t.transaction_type",
        "risk-distribution": "least(9,floor(p.risk_score/10))",
    }.get(kind)
    if not expr:
        raise HTTPException(404, "Unknown report")
    sql = (
        "SELECT "
        + expr
        + " AS bucket,count(*) AS total,sum(t.amount) AS volume,count(*) FILTER (WHERE p.flagged_for_review) AS flagged FROM transactions t JOIN predictions p ON t.id=p.transaction_id WHERE t.session_id=:sid AND t.created_at>=now()-:h*interval '1 hour' GROUP BY 1 ORDER BY 1"
    )
    return [dict(x) for x in query(c, sql, sid=sid, h=hours)]


@app.get(prefix + "/model/{kind}")
def report(kind: str, b=Depends(active)):
    result = {
        "info": b.meta,
        "metrics": b.report,
        "explanations": b.report["importance"],
        "thresholds": b.report["thresholds"],
    }.get(kind)
    if result is None:
        raise HTTPException(404, "Unknown report")
    return result


@app.get(prefix + "/demo/scenarios")
def demo(b=Depends(active)):
    return b.samples
