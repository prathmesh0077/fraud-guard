# PaySim data card

[Edgar Lopez-Rojas, Synthetic Financial Datasets For Fraud Detection](https://www.kaggle.com/datasets/ealaxi/paysim1) · Kaggle version 2 · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

The mobile-money simulator generated 6,362,620 events over steps 1–743 with 8,213 positives, 16 zero amounts and no repeated full-row hashes. [Split, checksum and overlap report](manifests/split.json). Exact-row duplicates are estimated with 64-bit hashes. Overlap counts compare unique sender and recipient hashes separately against training. Identifiers are discarded before model fitting.

Each processed part retains step, type, amount and isFraud. Only type and amount reach inference. [The publisher warns about balances](https://www.kaggle.com/ealaxi/paysim1/metadata) because of cancellation behavior. No guest data is used. The CSV and Parquet partitions stay local. Reports summarize transformed data. See [EDA](../reports/figures/eda.png), [step counts](../reports/step.csv) and [quantiles](../reports/quantiles.csv).

The last partition contains many fraud-only steps. Its prevalence is nearly eight times that in threshold validation. Compare the main test to the sensitivity slice, and avoid interpreting the test estimates as representative of a payment network.
