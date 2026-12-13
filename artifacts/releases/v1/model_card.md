# FraudGuard v1

Educational PaySim demonstration only. Never use for banking decisions.
Derived from Edgar Lopez-Rojas, [PaySim v2](https://www.kaggle.com/datasets/ealaxi/paysim1), CC BY-SA 4.0. Derived reports and model shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

XGB 4 uses log amount and transaction type. No balances, identifiers, time or rule flags. Selection by chronological validation average precision, calibration by identity, review at 0.12079863 by validation F1.

Locked test average precision 0.26174, F1 0.30645. Excluding fraud-only steps gives F1 0.30156. Temporal prevalence shifts undermine calibration. Similar transactions cannot be distinguished. Missing account history and demographic information prevent conclusions about customer behavior or fairness. SHAP explains raw margins, never causation. See metrics.json for splits, errors and step bootstrap intervals.
