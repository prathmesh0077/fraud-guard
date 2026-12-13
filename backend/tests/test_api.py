import csv, io
import pytest
from fastapi.testclient import TestClient
from app.main import app, engine
from app.main import fingerprint
from sqlalchemy import text

item = {"type": "TRANSFER", "amount": "1200.12"}


@pytest.fixture(scope="module")
def client():
    with TestClient(app, base_url="http://testserver/api/v1") as c:
        yield c


def guest(c):
    r = c.post("/sessions")
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def test_access(client):
    assert client.get("/health/ready").status_code == 200
    assert client.get("/transactions").status_code == 401
    a, b = guest(client), guest(client)
    headers = {**a, "Idempotency-Key": "first"}

    def score(data):
        return client.post("/predictions", json=data, headers=headers)

    first = score(item).json()
    assert first == score(item).json()
    assert score(dict(item, amount="1")).status_code == 409
    for url in [
        "/transactions/" + first["transaction_id"],
        "/predictions/" + first["prediction_id"],
    ]:
        assert client.get(url, headers=a).json() == first
        assert client.get(url, headers=b).status_code == 404
    assert (
        len(
            client.get(
                "/transactions?q=" + first["transaction_id"][:5], headers=a
            ).json()["items"]
        )
        == 1
    )
    assert client.get("/analytics/summary", headers=a).json()[0]["total"] == 1
    assert not client.get("/transactions", headers=b).json()["items"]
    assert client.delete("/sessions/current", headers=a).is_success
    assert client.get("/transactions", headers=a).status_code == 401
    with engine.begin() as c:
        c.execute(
            text(
                "UPDATE fraudguard.guest_sessions SET expires_at=now() WHERE token_hash=:h"
            ),
            {"h": fingerprint(b["Authorization"][7:])},
        )
    assert client.get("/transactions", headers=b).status_code == 401


def test_validation(client):
    h = guest(client)
    for patch in [
        dict(balance=1),
        dict(amount=5),
        dict(amount="-1"),
        dict(amount="0.0001"),
        dict(type="other"),
        dict(amount="nan"),
        dict(amount="1000000000"),
    ]:
        r = client.post("/predictions", json={**item, **patch}, headers=h)
        assert r.status_code == 422 and r.json()["request_id"]
    assert client.post(
        "/predictions", headers=h, json=dict(item, amount="999999999.99")
    ).json()["warnings"]
    client.delete("/sessions/current", headers=h)


def test_batch(client):
    a, b = guest(client), guest(client)

    def post(body):
        return client.post(
            "/batches", headers={**a, "Content-Type": "text/csv"}, content=body
        )

    doc = "type,amount\n" + "TRANSFER,1200.12\n" * 500
    assert post("type,amount\nTRANSFER,0\nPAYMENT,xx").status_code == 422
    assert not client.get("/transactions", headers=a).json()["items"]
    assert post(doc + "PAYMENT,5\n").status_code == 413
    r = post(doc)
    assert r.status_code == 200, r.text
    url = "/batches/" + r.json()["id"]
    assert client.get(url, headers=b).status_code == 404
    assert client.get(url + "/export", headers=b).status_code == 404
    rows = list(
        csv.DictReader(io.StringIO(client.get(url + "/export", headers=a).text))
    )
    assert len(rows) == 500 and rows[-1]["batch_row_number"] == "500"
    single = client.post("/predictions", headers=a, json=item).json()
    assert float(rows[0]["fraud_probability"]) == pytest.approx(
        single["fraud_probability"]
    )
    first = client.get("/transactions?source=csv", headers=a).json()
    second = client.get(
        "/transactions?source=csv&cursor=" + first["next"], headers=a
    ).json()
    assert len({x["transaction_id"] for x in first["items"] + second["items"]}) == 50
    assert post(doc).status_code == 429
    assert post(b"x" * 1048577).status_code == 413
    for h in (a, b):
        client.delete("/sessions/current", headers=h)


def test_origins_and_failure(client, monkeypatch):
    headers = {
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
    }
    assert client.options("/predictions", headers=headers).status_code == 200
    headers["Origin"] = "https://unlisted.invalid"
    assert client.options("/predictions", headers=headers).status_code == 400
    from app import main

    monkeypatch.setattr(main, "model", None)
    assert client.get("/health/ready").status_code == 503
    assert client.get("/health/live").status_code == 200


def test_rollback_and_retry(client, monkeypatch):
    from app import main
    from sqlalchemy.exc import OperationalError

    h = {**guest(client), "Idempotency-Key": "rollback"}
    original = main.persist

    def broken(*args, **kwargs):
        original(*args, **kwargs)
        raise OperationalError("test", {}, RuntimeError("private"))

    with monkeypatch.context() as mp:
        mp.setattr(main, "persist", broken)
        r = client.post("/predictions", headers=h, json=item)
        assert r.status_code == 503 and "private" not in r.text
    assert not client.get("/transactions", headers=h).json()["items"]
    assert client.post("/predictions", headers=h, json=item).is_success
    assert client.post("/predictions", headers=h, json=item).is_success
    assert len(client.get("/transactions", headers=h).json()["items"]) == 1
    client.delete("/sessions/current", headers=h)
