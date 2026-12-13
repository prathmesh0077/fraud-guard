# Interview guide

**Why avoid accuracy?** The locked test has 3,764 positives in 636,723 rows. Always predicting legitimate is already 99.41% accurate and catches no fraud. Average precision rewards ranking positives early and its baseline is prevalence.

**Why only two inputs?** PaySim cancellation logic makes balance values unreliable evidence. IDs risk memorization and the existing rule flag imports another decision. Step is reserved for splitting. Real deployment would require valid as-of timestamps, account velocity, prior behavior and an authorized feedback loop with delayed labels.

**How do weights and calibration interact?** Increasing positive weight can distort probabilities. Compare identity, sigmoid and isotonic on later natural-prevalence data. Identity won on validation log loss. This does not guarantee calibrated estimates under the test prevalence shift.

**Why F1?** It provides a reproducible compromise when no loss function is available. Real review budgets and costs would change the cutoff. Optimize those objectives on new validation data before a fresh holdout.

**What does SHAP explain?** Signed contributions reconstruct a raw model margin from its baseline. They are neither causal explanations nor probability changes. Group all five indicators to avoid misleading category explanations.

**How is serving kept consistent?** The same transformer is used everywhere. Bundle checksums, fixed ordering, saved thresholds, SHAP parity and single versus batch comparisons guard releases. A single CPU worker and native tree contributions avoid the notebook stack.

**How are visitors isolated?** Random tokens are hashed in storage. Queries scope by unexpired session ID, including exports. There is no identity recovery. A commercial service would need authenticated users, access controls, formal data governance, monitoring and independently validated performance.
