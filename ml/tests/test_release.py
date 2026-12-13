import shutil, json
import pytest
import numpy as np
from pathlib import Path
from fraudguard_features import Bundle, SCHEMA, transform, TYPES, digest

root = Path("artifacts/releases/v1")


def test_schema():
    assert SCHEMA["features"] == ["log_amount"] + ["type_" + t for t in TYPES]
    x = transform(TYPES, range(5))
    np.testing.assert_array_equal(x[:, 1:], np.eye(5))
    np.testing.assert_allclose(x[:, 0], np.log1p(range(5)))
    with pytest.raises(ValueError):
        transform(["bad"], [5])


def test_splits():
    p = Path("data/manifests/split.json")
    assert digest(p) == Bundle(root).meta["split"]
    parts = json.loads(p.read_text())["splits"]
    assert all(0 < s["positives"] < s["rows"] for s in parts)
    assert np.all(np.diff([s["last_step"] for s in parts]) > 0)


def test_model():
    model = Bundle(root)
    a = model.samples
    result = model.predict([r["type"] for r in a], [r["amount"] for r in a])
    assert any(r["flagged_for_review"] for r in result)
    for actual, saved in zip(result, a):
        assert actual["fraud_probability"] == pytest.approx(saved["fraud_probability"])
        assert 0 <= actual["risk_score"] <= 100
        assert actual["flagged_for_review"] == (
            actual["fraud_probability"] >= model.threshold
        )
        e = actual["explanation"]
        assert e["base"] + sum(e["effects"].values()) == pytest.approx(
            e["margin"], abs=0.0002
        )
    assert (
        model.threshold
        == max(
            model.report["thresholds"],
            key=lambda p: (p["f1"], p["precision"], p["threshold"]),
        )["threshold"]
    )


def test_corruption(tmp_path):
    shutil.copytree(root, tmp_path / "model")
    (tmp_path / "model" / "model.ubj").write_bytes(b"invalid")
    with pytest.raises(ValueError):
        Bundle(tmp_path / "model")
