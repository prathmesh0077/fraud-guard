import os, json, time, itertools, random, datetime, importlib.metadata as metadata
from pathlib import Path
import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn import metrics as sk
from sklearn.linear_model import LogisticRegression
from sklearn.isotonic import IsotonicRegression
from fraudguard_features import SCHEMA, TYPES, transform, calibrate, digest

root = Path("artifacts/experiments/v1")
root.mkdir(exist_ok=True, parents=True)


def save(name, obj):
    (root / (name + ".json")).write_text(json.dumps(obj, indent=2, allow_nan=False))


manifest = Path("data/manifests/split.json")
info = json.loads(manifest.read_text())
a = pd.concat(
    [pd.read_parquet(f"data/processed/{i}.parquet") for i in range(info["parts"])],
    ignore_index=True,
)
train, val, cal, tune, test = [
    a[a.step.between(l + 1, r["last_step"])]
    for l, r in zip([0] + [s["last_step"] for s in info["splits"]], info["splits"])
]
del a


def data(df):
    return transform(df.type, df.amount), df.isFraud.to_numpy()


x, y = data(train)
v, z = data(val)
ranges = {
    t: train[train.type == t].amount.quantile([0, 0.99, 1]).tolist() for t in TYPES
}
save("training_ranges", ranges)
save("feature_schema", SCHEMA)
mean, std = float(x[:, 0].mean()), float(x[:, 0].std())
save("preprocessing", dict(mean=mean, std=std))


def standard(features):
    b = features.astype(float)
    b[:, 0] = (b[:, 0] - mean) / std
    return b


results = [dict(name="Prevalence", ap=float(z.mean()))]
models = []


def record(name, model, params):
    linear = isinstance(model, LogisticRegression)

    def margin(xx):
        return (
            model.decision_function(standard(xx))
            if linear
            else model.inplace_predict(xx, predict_type="margin")
        )

    ap = float(sk.average_precision_score(z, margin(v)))
    start = time.perf_counter()
    for _ in range(50):
        margin(v[:1])
    us = (time.perf_counter() - start) * 20000
    results.append(dict(name=name, ap=ap, params=params, us=us))
    models.append((ap, linear, us, model, margin, name))
    print(results[-1])
    save("experiments", results)


for w in (None, "balanced"):
    record(
        f"Logistic {w or 'plain'}",
        LogisticRegression(class_weight=w, max_iter=500, tol=1e-9).fit(standard(x), y),
        dict(class_weight=w),
    )
d = xgb.QuantileDMatrix(x, label=y)
e = xgb.QuantileDMatrix(v, label=z, ref=d)
ratio = float((len(y) - y.sum()) / y.sum())
rng = random.Random(42)
for weight in (1, ratio**0.5, ratio):
    for depth, eta, sub, child in rng.sample(
        list(itertools.product([3, 5, 7], [0.05, 0.1], [0.8, 1], [1, 5])), 4
    ):
        params = dict(
            max_depth=depth,
            eta=eta,
            subsample=sub,
            min_child_weight=child,
            scale_pos_weight=weight,
            seed=42,
            tree_method="hist",
            objective="binary:logistic",
            eval_metric="aucpr",
            nthread=2,
        )
        model = xgb.train(
            params,
            d,
            500,
            evals=[(e, "validation")],
            early_stopping_rounds=30,
            verbose_eval=False,
        )
        record(
            "XGB " + str(len(results) - 2),
            model[: model.best_iteration + 1],
            dict(**params, rounds=model.best_iteration + 1),
        )
best = max(row[0] for row in models)
_, linear, _, winner, margin, name = min(
    (row for row in models if row[0] >= best * 0.99),
    key=lambda row: (not row[1], row[2]),
)
if linear:
    save(
        "model",
        dict(
            weights=winner.coef_[0].tolist(),
            bias=float(winner.intercept_[0]),
            ref=standard(x).mean(0).tolist(),
        ),
    )
else:
    winner.save_model(root / "model.ubj")
cx, cy = data(cal)
tx, ty = data(tune)
cm, tm = margin(cx), margin(tx)
platt = LogisticRegression(C=1e6, tol=1e-10).fit(cm[:, None], cy)
options = [
    dict(method="sigmoid", a=float(platt.coef_[0, 0]), b=float(platt.intercept_[0])),
    dict(method="identity", a=1, b=0),
]
if cy.sum() >= 200:
    iso = IsotonicRegression(out_of_bounds="clip").fit(cm, cy)
    options.append(
        dict(
            method="isotonic",
            x=iso.X_thresholds_.tolist(),
            y=iso.y_thresholds_.tolist(),
        )
    )
comparison = []
for opt in options:
    p = calibrate(tm, opt)
    comparison.append(
        dict(
            method=opt["method"],
            brier=float(sk.brier_score_loss(ty, p)),
            logloss=float(sk.log_loss(ty, p)),
            ap=float(sk.average_precision_score(ty, p)),
        )
    )
i = min(
    (i for i, r in enumerate(comparison) if r["ap"] >= 0.99 * comparison[1]["ap"]),
    key=lambda i: comparison[i]["logloss"],
)
save("calibration", options[i])
prob = calibrate(tm, options[i])
pr, rec, thr = sk.precision_recall_curve(ty, prob)
f = 2 * pr[:-1] * rec[:-1] / np.maximum(1e-30, pr[:-1] + rec[:-1])
idx = np.lexsort((thr, pr[:-1], f))[-1]
threshold = float(thr[idx])
save("threshold", dict(value=threshold))
points = [
    dict(
        threshold=float(thr[j]),
        precision=float(pr[j]),
        recall=float(rec[j]),
        f1=float(f[j]),
        alerts=int((prob >= thr[j]).sum()),
    )
    for j in np.unique(
        np.r_[np.linspace(0, len(thr) - 1, min(150, len(thr)), dtype=int), idx]
    )
]
save(
    "manifest",
    dict(
        version="v1",
        algorithm="Logistic regression" if linear else "XGBoost",
        selected=name,
        seed=42,
        schema="1",
        threshold=threshold,
        calibration=options[i]["method"],
        commit=os.environ["GIT_COMMIT"],
        trained=datetime.datetime.now(datetime.UTC).isoformat(),
        dataset=info["sha256"],
        split=digest(manifest),
        packages={
            n: metadata.version(n)
            for n in ["xgboost-cpu", "scikit-learn", "numpy", "pandas", "shap"]
        },
    ),
)
save("selection", dict(comparison=comparison, thresholds=points, rows=len(ty)))
print(name, comparison, threshold)
