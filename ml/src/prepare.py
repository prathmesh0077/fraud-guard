from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from fraudguard_features import digest, TYPES

raw = Path("data/raw/paysim.csv")
out = Path("data/processed")
parts = []
keys = []
for i, df in enumerate(pd.read_csv(raw, chunksize=200000)):
    assert (
        df.columns.tolist()
        == "step type amount nameOrig oldbalanceOrg newbalanceOrig nameDest oldbalanceDest newbalanceDest isFraud isFlaggedFraud".split()
    )
    assert (
        not df.isna().any().any()
        and np.isfinite(df.select_dtypes("number")).all().all()
    )
    assert (
        df.type.isin(TYPES).all()
        and df.amount.ge(0).all()
        and df.isFraud.isin([0, 1]).all()
    )
    hashes = [
        pd.util.hash_pandas_object(d, index=False).values
        for d in (df, df.nameOrig, df.nameDest)
    ]
    keys.append(np.column_stack(hashes))
    block = df[["step", "type", "amount", "isFraud"]].astype(
        {"type": "category", "step": "int32", "isFraud": "int8"}
    )
    block.to_parquet(out / f"{i}.parquet", index=False)
    parts.append(block)
a = pd.concat(parts, ignore_index=True)
assert a.step.is_monotonic_increasing
g = a.groupby("step").isFraud.agg(["size", "sum"])
bounds = [
    int((g["size"].cumsum() - len(a) * q).abs().idxmin())
    for q in (0.6, 0.7, 0.8, 0.9, 1)
]
ends = [int(g.loc[:b, "size"].sum()) for b in bounds]
h = np.concatenate(keys)
del keys
counts = []
for i, (l, r) in enumerate(zip([0] + ends, ends)):
    s = a.iloc[l:r]
    assert s.isFraud.nunique() == 2
    counts.append(
        dict(
            rows=len(s),
            positives=int(s.isFraud.sum()),
            last_step=bounds[i],
            overlap_train=[
                int(np.intersect1d(h[: ends[0], j], h[l:r, j]).size) for j in (1, 2)
            ]
            if i
            else [],
        )
    )
report = dict(
    source=json.loads(raw.with_name("source.json").read_text()),
    url="https://www.kaggle.com/datasets/ealaxi/paysim1",
    sha256=digest(raw),
    rows=len(a),
    fraud=int(a.isFraud.sum()),
    zero=int(a.amount.eq(0).sum()),
    duplicate_hashes=len(h) - len(np.unique(h[:, 0])),
    parts=len(parts),
    splits=counts,
    fraud_only_steps=g.index[g["size"] == g["sum"]].tolist(),
)
print(report)
p = Path("data/manifests/split.json")
content = json.dumps(report, indent=2)
if p.exists() and p.read_text() != content:
    raise ValueError("Review changed dataset before replacing split manifest")
p.write_text(content)
g.to_csv("reports/step.csv")
by = a.groupby("type", observed=True)
by.amount.quantile([0, 0.25, 0.5, 0.75, 0.99, 1]).to_csv("reports/quantiles.csv")
fig, axes = plt.subplots(4, 2, figsize=(14, 16), layout="constrained")
ax = axes.ravel()
a.isFraud.value_counts().plot.bar(ax=ax[0], logy=True, title="Label frequency")
by.size().plot.bar(ax=ax[1], title="Transactions")
by.isFraud.mean().plot.bar(ax=ax[2], title="Fraud prevalence")
for label, s in a.groupby("isFraud"):
    ax[3].hist(np.log1p(s.amount), bins=50, density=True, alpha=0.6, label=str(label))
ax[3].legend()
ax[3].set_title("Log amount by label")
g["sum"].plot(ax=ax[4], title="Fraud per step")
g["size"].plot(ax=ax[5], title="Volume per step")
by.amount.quantile([0.25, 0.5, 0.75]).unstack().plot.bar(
    ax=ax[6], title="Amount quartiles"
)
a.groupby(pd.cut(np.log1p(a.amount), 15), observed=True).isFraud.mean().plot.bar(
    ax=ax[7], title="Fraud rate by log amount"
)
fig.savefig("reports/figures/eda.png")
