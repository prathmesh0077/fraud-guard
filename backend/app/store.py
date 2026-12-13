from sqlalchemy import create_engine, text
from fastapi import HTTPException
import os, json, uuid, hashlib

engine = create_engine(
    os.environ["DATABASE_URL"],
    pool_size=2,
    max_overflow=1,
    pool_timeout=5,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={"connect_timeout": 5},
)


def db():
    with engine.begin() as conn:
        conn.execute(text("SET LOCAL search_path=fraudguard"))
        yield conn


def query(c, sql, **args):
    return c.execute(text(sql), args).mappings()


def one(c, sql, **args):
    row = query(c, sql, **args).first()
    if row is None:
        raise HTTPException(404, "Record unavailable")
    return dict(row)


def cleanup(c):
    query(
        c,
        "DELETE FROM guest_sessions WHERE id IN (SELECT id FROM guest_sessions WHERE expires_at <= now() ORDER BY expires_at, id LIMIT 50)",
    )


def register(c, b):
    query(
        c,
        "INSERT INTO model_versions(version,algorithm,feature_schema_version,calibration_method,threshold,artifact_checksum,metrics) VALUES(:v,:a,:s,:m,:t,:h,CAST(:r AS jsonb)) ON CONFLICT DO NOTHING",
        v=b.meta["version"],
        a=b.meta["algorithm"],
        s=b.meta["schema"],
        m=b.cal["method"],
        t=b.threshold,
        h=b.checksum,
        r=json.dumps(b.report),
    )
    if (
        one(
            c,
            "SELECT artifact_checksum FROM model_versions WHERE version=:v",
            v=b.meta["version"],
        )["artifact_checksum"]
        != b.checksum
    ):
        raise ValueError("Version conflict")


SELECT = """SELECT t.id transaction_id,t.transaction_type type,t.amount::text amount,t.source,t.created_at,t.batch_id,t.batch_row_number,p.id prediction_id,p.model_version,p.fraud_probability,p.risk_score,p.decision_threshold,p.flagged_for_review,p.explanation,p.warnings FROM transactions t JOIN predictions p ON p.transaction_id=t.id WHERE t.session_id=:sid"""
BATCH = (
    "SELECT id,total_rows,flagged_rows,created_at FROM batches WHERE session_id=:sid"
)


def persist(c, b, sid, items, key, batch=False):
    endpoint = "csv" if batch else "simulator"
    fingerprint = hashlib.sha256(
        json.dumps([a.model_dump() for a in items]).encode()
    ).hexdigest()
    query(c, "SELECT pg_advisory_xact_lock(421389)")
    params = dict(sid=sid, endpoint=endpoint, key=key)

    def result(id):
        return one(
            c,
            BATCH + " AND id=:id" if batch else SELECT + " AND t.id=:id",
            sid=sid,
            id=id,
        )

    if key:
        old = query(
            c,
            "SELECT hash,result FROM idempotency_keys WHERE session_id=:sid AND endpoint=:endpoint AND key=:key",
            **params,
        ).first()
        if old:
            if old.hash != fingerprint:
                raise HTTPException(409, "Use a new key for changed inputs")
            return result(old.result)
    cleanup(c)
    count = one(
        c,
        "SELECT count(*) total,count(*) FILTER(WHERE session_id=:sid) mine FROM transactions",
        sid=sid,
    )
    if count["mine"] + len(items) > int(os.getenv("MAX_SESSION_ROWS", 2000)) or count[
        "total"
    ] + len(items) > int(os.getenv("MAX_GLOBAL_ROWS", 25000)):
        raise HTTPException(429, "Storage limit reached. Clear history or try later.")
    bid = uuid.uuid4() if batch else None
    answers = b.predict([a.type for a in items], [a.amount for a in items])
    if batch:
        query(
            c,
            "INSERT INTO batches(id,session_id,total_rows,flagged_rows) VALUES(:id,:sid,:n,:f)",
            id=bid,
            sid=sid,
            n=len(items),
            f=sum(r["flagged_for_review"] for r in answers),
        )
    rows = [
        dict(
            tid=uuid.uuid4(),
            pid=uuid.uuid4(),
            sid=sid,
            bid=bid,
            seq=i if batch else None,
            t=item.type,
            a=item.amount,
            src=endpoint,
            **{
                k: json.dumps(v) if isinstance(v, (list, dict)) else v
                for k, v in answer.items()
            },
        )
        for i, (item, answer) in enumerate(zip(items, answers), 1)
    ]
    c.execute(
        text(
            "INSERT INTO transactions(id,session_id,batch_id,batch_row_number,transaction_type,amount,source) VALUES(:tid,:sid,:bid,:seq,:t,:a,:src)"
        ),
        rows,
    )
    c.execute(
        text(
            "INSERT INTO predictions(id,transaction_id,model_version,fraud_probability,risk_score,decision_threshold,flagged_for_review,explanation,warnings) VALUES(:pid,:tid,:model_version,:fraud_probability,:risk_score,:decision_threshold,:flagged_for_review,CAST(:explanation AS jsonb),CAST(:warnings AS jsonb))"
        ),
        rows,
    )
    identifier = bid or rows[0]["tid"]
    if key:
        query(
            c,
            "INSERT INTO idempotency_keys VALUES(:sid,:endpoint,:key,:h,:id)",
            **params,
            h=fingerprint,
            id=identifier,
        )
    return result(identifier)
