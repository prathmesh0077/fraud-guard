"""The entire input surface of the classifier."""

import hashlib, json
from pathlib import Path
import numpy as np

TYPES = ("PAYMENT", "TRANSFER", "CASH_OUT", "CASH_IN", "DEBIT")
SCHEMA = {"version": "1", "features": ["log_amount", *["type_" + t for t in TYPES]]}


def transform(types, amounts):
    kinds = np.asarray(types)
    encoded = kinds[:, None] == TYPES
    values = np.asarray(amounts, dtype=float)
    if not (
        encoded.any(axis=1).all() and np.isfinite(values).all() and (values >= 0).all()
    ):
        raise ValueError("Invalid transaction")
    return np.column_stack((np.log1p(values), encoded)).astype("float32")


def digest(file):
    with open(file, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def calibrate(m, c):
    if c["method"] == "isotonic":
        return np.interp(m, c["x"], c["y"])
    return 1 / (1 + np.exp(-np.clip(c["a"] * m.astype(float) + c["b"], -700, 700)))


class Bundle:
    def __init__(self, path):
        p = Path(path)
        checks = dict(
            line.split()[::-1]
            for line in (p / "checksums.sha256").read_text().splitlines()
        )

        def checked(name):
            if digest(p / name) != checks[name]:
                raise ValueError("Invalid checksum")
            return p / name

        def load(name):
            return json.loads(checked(name + ".json").read_text())

        self.checksum = digest(p / "checksums.sha256")
        self.meta = load("manifest")
        if load("feature_schema") != SCHEMA:
            raise ValueError("Incompatible schema")
        self.cal = load("calibration")
        self.threshold = load("threshold")["value"]
        self.ranges = load("training_ranges")
        self.report = load("metrics")
        self.samples = load("samples")
        self.pre = load("preprocessing")
        if self.meta["algorithm"] == "XGBoost":
            import xgboost as xgb

            self.model = xgb.Booster(model_file=checked("model.ubj"))
            self.model.set_param({"nthread": 1})
        else:
            self.linear = load("model")

    def scores(self, types, amounts):
        x = transform(types, amounts)
        if hasattr(self, "model"):
            import xgboost as xgb

            data = xgb.DMatrix(x, nthread=1)
            m = self.model.predict(data, output_margin=True)
            s = self.model.predict(data, pred_contribs=True)
        else:
            x = x.astype(float)
            x[:, 0] = (x[:, 0] - self.pre["mean"]) / self.pre["std"]
            w = np.array(self.linear["weights"])
            ref = np.array(self.linear["ref"])
            m = x @ w + self.linear["bias"]
            s = np.column_stack(
                ((x - ref) * w, np.full(len(x), ref @ w + self.linear["bias"]))
            )
        np.testing.assert_allclose(s.sum(axis=1), m, atol=0.0002)
        return calibrate(m, self.cal), m, s

    def predict(self, types, amounts):
        prob, margin, contrib = self.scores(types, amounts)
        results = []
        for t, a, p, m, s in zip(types, amounts, prob, margin, contrib):
            lo, _, hi = self.ranges[t]
            effect = {"Amount": float(s[0]), "Transaction type": float(s[1:-1].sum())}
            description = " ".join(
                f"{k} {'raises' if v > 0 else 'lowers' if v < 0 else 'does not change'} the raw score."
                for k, v in effect.items()
            )
            results.append(
                dict(
                    fraud_probability=float(p),
                    risk_score=round(float(p) * 100, 2),
                    flagged_for_review=bool(p >= self.threshold),
                    decision_threshold=self.threshold,
                    model_version=self.meta["version"],
                    warnings=[] if lo <= float(a) <= hi else ["outside_training_range"],
                    explanation=dict(
                        base=float(s[-1]),
                        margin=float(m),
                        effects=effect,
                        text=description,
                    ),
                )
            )
        return results
