"""Compare all public samples with the deployed inference runtime."""

import json
from fraudguard_features import Bundle

bundle = Bundle("artifacts/releases/v1")
samples = bundle.samples
assert samples == json.load(open("/public/samples.json"))
assert bundle.report == json.load(open("/public/metrics.json"))
for offset in range(0, len(samples), 500):
    rows = samples[offset : offset + 500]
    result = bundle.predict([r["type"] for r in rows], [r["amount"] for r in rows])
    for saved, p in zip(rows, result):
        assert abs(p["fraud_probability"] - saved["fraud_probability"]) < 1e-6
        assert p["flagged_for_review"] == saved["flagged_for_review"]
print("Deployment parity confirmed", len(samples))
