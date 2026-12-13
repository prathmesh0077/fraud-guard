import time, statistics, json
import httpx

with httpx.Client(base_url="http://fraudguard-api:8000/api/v1/", timeout=20) as c:
    assert c.get("health/ready").raise_for_status().json()["ready"]
    c.headers["Authorization"] = (
        "Bearer " + c.post("sessions").raise_for_status().json()["token"]
    )

    def measure(f, count):
        times = []
        for _ in range(count):
            start = time.perf_counter()
            f().raise_for_status()
            times.append((time.perf_counter() - start) * 1000)
        return round(
            statistics.quantiles(times, n=20, method="inclusive")[-1]
            if count > 1
            else times[0],
            2,
        )

    single = measure(
        lambda: c.post("predictions", json={"type": "PAYMENT", "amount": "400"}), 25
    )
    batch = measure(
        lambda: c.post(
            "batches",
            headers={"Content-Type": "text/csv"},
            content="type,amount\n" + "CASH_OUT,550.77\n" * 500,
        ),
        1,
    )
    page = measure(lambda: c.get("transactions"), 25)
    print(
        json.dumps(
            {"single_p95_ms": single, "batch_500_ms": batch, "history_p95_ms": page}
        )
    )
    c.delete("sessions/current").raise_for_status()
