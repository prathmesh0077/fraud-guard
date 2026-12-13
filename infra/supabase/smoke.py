"""Exercise the production image on loopback against the restricted hosted role."""
import json
import os
import threading
import time
from urllib import request
from urllib.error import HTTPError

import uvicorn
from sqlalchemy.engine import make_url

from activate import HOST, REF


def main():
    url = make_url(os.environ["DATABASE_URL"])
    if (url.host, url.username, url.query.get("sslmode")) != (
        HOST,
        "fg_runtime." + REF,
        "verify-full",
    ):
        raise SystemExit("Unexpected database target or TLS configuration")
    server = uvicorn.Server(
        uvicorn.Config(
            "app.main:app", host="127.0.0.1", port=8000, access_log=False, log_level="warning"
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    headers = {}

    def call(path, data=None, method=None):
        req = request.Request(
            "http://127.0.0.1:8000/api/v1/" + path, headers=headers, method=method
        )
        if data is not None:
            csv = isinstance(data, str)
            req.add_header("Content-Type", "text/csv" if csv else "application/json")
            req.data = (data if csv else json.dumps(data)).encode()
        with request.urlopen(req, timeout=30) as response:
            return json.load(response)

    try:
        for _ in range(120):
            if server.started:
                break
            time.sleep(0.25)
        assert call("health/ready")["ready"]
        headers["Authorization"] = "Bearer " + call("sessions", method="POST")["token"]
        try:
            row = call("predictions", {"type": "TRANSFER", "amount": "12500.00"})
            assert call("transactions/" + row["transaction_id"]) == row
            batch = call("batches", "type,amount\nPAYMENT,25.50\nCASH_IN,100\n")
            assert batch["total_rows"] == 2
            assert call("analytics/summary")[0]["total"] == 3
            print("Prediction, history, CSV and analytics verified")
        finally:
            call("sessions/current", method="DELETE")
        try:
            call("transactions")
        except HTTPError as error:
            if error.code != 401:
                raise
        else:
            raise AssertionError("Deleted session still has access")
        print("Deleted session rejected")
    finally:
        server.should_exit = True
        thread.join(8)


if __name__ == "__main__":
    main()
