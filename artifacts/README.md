# Release policy

The trusted [v1 bundle](releases/v1/model_card.md) ships with this checkout. The portable model, threshold, feature schema, calibration choice, reports and fictional samples have SHA-256 checksums. Checksums detect accidental changes and cannot authenticate a malicious release. Only use reviewed repository versions.

Training and evaluation write ignored candidates under experiments/v1. A clean reproduction may select another candidate within the 1% relative AP tolerance because timing breaks ties. The shipped candidate is XGB 4 with 18 rounds. [Parameters](releases/v1/experiments.json). The commit field identifies the base revision at training time. Implementation changes were still uncommitted during training.

Never overwrite an approved directory. Before publishing a successor, change the candidate and export version together, update MODEL_VERSION, review comparisons and legal attribution, verify parity and retain v1 for rollback.
