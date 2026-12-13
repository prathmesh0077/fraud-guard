from pathlib import Path
import json, time, random
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import shap
from sklearn import metrics as sk
from sklearn.calibration import calibration_curve
from fraudguard_features import Bundle, digest, transform, TYPES

p = Path("artifacts/experiments/v1")


def get(k):
    return json.loads((p / (k + ".json")).read_text())


def write(k, x):
    (p / (k + ".json")).write_text(json.dumps(x, indent=2, allow_nan=False))


def seal():
    (p / "checksums.sha256").write_text(
        "".join(
            f"{digest(f)}  {f.name}\n"
            for f in sorted(p.iterdir())
            if f.suffix != ".sha256"
        )
    )


write("samples", [])
write("metrics", {})
seal()
b = Bundle(p)
info = json.loads(Path("data/manifests/split.json").read_text())
a = pd.concat(
    [
        pd.read_parquet(
            f"data/processed/{i}.parquet",
            filters=[("step", ">", info["splits"][3]["last_step"])],
        )
        for i in range(info["parts"])
    ],
    ignore_index=True,
)
y = a.isFraud.to_numpy()
x = transform(a.type, a.amount)
prob = np.concatenate([b.scores(k.type, k.amount)[0] for k in np.array_split(a, 32)])
pred = prob >= b.threshold


def metrics(mask):
    actual = y[mask]
    est = pred[mask]
    q = prob[mask]
    tn, fp, fn, tp = sk.confusion_matrix(actual, est, labels=[0, 1]).ravel().tolist()
    return dict(
        rows=len(actual),
        prevalence=float(actual.mean()),
        precision=tp / max(tp + fp, 1),
        recall=tp / max(tp + fn, 1),
        f1=2 * tp / max(2 * tp + fp + fn, 1),
        matrix=[tn, fp, fn, tp],
        normalized=[
            tn / max(1, tn + fp),
            fp / max(1, tn + fp),
            fn / max(1, fn + tp),
            tp / max(1, fn + tp),
        ],
        alerts_per_10000=float(est.mean() * 10000),
        ap=float(sk.average_precision_score(actual, q)) if tp + fn else None,
        roc=float(sk.roc_auc_score(actual, q)) if len(np.unique(actual)) > 1 else None,
        brier=float(sk.brier_score_loss(actual, q)),
        logloss=float(sk.log_loss(actual, q, labels=[0, 1])),
    )


result = metrics(slice(None))
print(result)
report = dict(
    **get("selection"),
    **b.meta,
    test=result,
    sensitivity=metrics(~a.step.isin(info["fraud_only_steps"])),
    byType={t: metrics(a.type == t) for t in TYPES},
    temporal={str(k): metrics(s.index) for k, s in a.groupby(a.step // 24)},
    candidates=get("experiments"),
    splits=info["splits"],
)
steps = (
    pd.crosstab(a.step, y * 2 + pred).reindex(columns=range(4), fill_value=0).to_numpy()
)
rng = np.random.default_rng(42)
tn, fp, fn, tp = steps[rng.integers(len(steps), size=(1000, len(steps)))].sum(1).T
report["ci95"] = dict(
    zip(
        ["precision", "recall", "f1"],
        np.quantile(
            [tp / np.maximum(tp + fp, 1), tp / (tp + fn), 2 * tp / (2 * tp + fp + fn)],
            [0.025, 0.975],
            axis=1,
        ).T.tolist(),
    )
)
prec, rec, _ = sk.precision_recall_curve(y, prob)
report["curve"] = [
    dict(recall=float(rec[i]), precision=float(prec[i]))
    for i in np.unique(np.linspace(len(prec) - 1, 0, 200, dtype=int))
]
observed, expected = calibration_curve(y, prob, n_bins=20, strategy="quantile")
report["reliability"] = [
    dict(expected=float(e), observed=float(o)) for e, o in zip(expected, observed)
]
report["examples"] = []
for truth in (0, 1):
    for flag in (False, True):
        for i in np.flatnonzero((y == truth) & (pred == flag))[:2]:
            report["examples"].append(
                dict(
                    type=str(a.type[i]),
                    amount=float(a.amount[i]),
                    label=truth,
                    flagged=flag,
                    score=float(prob[i] * 100),
                )
            )
sample = a.sample(min(3000, len(a)), random_state=42)
q, m, s = b.scores(sample.type, sample.amount)
xx = x[sample.index]
if hasattr(b, "model"):
    check = shap.TreeExplainer(b.model).shap_values(xx)
else:
    xx = xx.astype(float)
    xx[:, 0] = (xx[:, 0] - b.pre["mean"]) / b.pre["std"]
    check = shap.LinearExplainer(
        (np.array(b.linear["weights"]), b.linear["bias"]), np.array([b.linear["ref"]])
    ).shap_values(xx)
np.testing.assert_allclose(s[:, :-1], check, atol=0.0001)
np.testing.assert_allclose(q, prob[sample.index], atol=1e-6)
effects = np.column_stack([s[:, 0], s[:, 1:-1].sum(1)])
report["importance"] = dict(
    zip(["Amount", "Transaction type"], np.abs(effects).mean(0).tolist())
)
write(
    "explanation_metadata",
    dict(sample=3000, seed=42, units="raw margin", importance=report["importance"]),
)
fig, ax = plt.subplots(2, 2, figsize=(12, 9), layout="constrained")
ax[0, 0].plot(rec, prec)
ax[0, 0].axhline(y.mean(), ls="--")
ax[0, 0].set(
    xlabel="Recall", ylabel="Precision", title="Locked test and prevalence baseline"
)
ax[0, 1].scatter(np.log1p(sample.amount), effects[:, 0], s=2)
ax[0, 1].set(xlabel="Log amount", ylabel="Amount SHAP")
ax[1, 0].scatter(sample.type.astype(str), effects[:, 1], s=2)
ax[1, 0].set_ylabel("Type SHAP")
ax[1, 1].hist(effects, bins=30, label=["Amount", "Type"])
ax[1, 1].legend()
fig.savefig("reports/figures/explanation.png")
r = random.Random(42)
samples = []
for day, count in enumerate(
    [42, 55, 49, 68, 61, 83, 77, 92, 79, 108, 94, 103, 128, 116]
):
    for j in range(count):
        t = r.choice([*TYPES, "TRANSFER", "PAYMENT", "CASH_OUT"])
        amt = round(
            r.uniform(5000000, 10000000)
            if t in ("TRANSFER", "CASH_OUT") and r.random() < 0.12
            else r.uniform(100, 80000),
            2,
        )
        samples.append(
            dict(
                type=t,
                amount=str(amt),
                day=day,
                transaction_id=f"FG-{10200 + len(samples)}",
            )
        )
answers = b.predict([a["type"] for a in samples], [a["amount"] for a in samples])
for row, answer in zip(samples, answers):
    row.update(answer)
write("samples", samples)
write("metrics", report)
(p / "model_card.md").write_text(f"""# FraudGuard {b.meta["version"]}

Educational PaySim demonstration only. Never use for banking decisions.
Derived from Edgar Lopez-Rojas, [PaySim v2](https://www.kaggle.com/datasets/ealaxi/paysim1), CC BY-SA 4.0. Derived reports and model shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

{b.meta["selected"]} uses log amount and transaction type. No balances, identifiers, time or rule flags. Selection by chronological validation average precision, calibration by {b.cal["method"]}, review at {b.threshold:.8f} by validation F1.

Locked test average precision {result["ap"]:.5f}, F1 {result["f1"]:.5f}. Excluding fraud-only steps gives F1 {report["sensitivity"]["f1"]:.5f}. Temporal prevalence shifts undermine calibration. Similar transactions cannot be distinguished. Missing account history and demographic information prevent conclusions about customer behavior or fairness. SHAP explains raw margins, never causation. See metrics.json for splits, errors and step bootstrap intervals.
""")
seal()
assert Bundle(p).predict(["TRANSFER"], [5]) == b.predict(["TRANSFER"], [5])
