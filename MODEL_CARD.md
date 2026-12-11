# Model card: pybotfinder 0.4.0

- Snapshot: 2026-12-11; 10,804 labelled accounts (5,299 bot-class; 5,505 non-bot, including institutions).
- Inputs: 10 profile, 36 existing post and 10 jieba POS mean/standard-deviation features.
- POS text: author-owned originals and own repost comments only; HTML, URLs, mentions, topics, emoticons and the third-party repost chain removed. No nested original text.
- Estimator: RandomForestClassifier, balanced class weights; {"max_depth": 15, "max_features": "sqrt", "max_samples": null, "min_samples_leaf": 1, "min_samples_split": 2, "n_estimators": 200}.
- Holdout: 8,643 train / 2,161 test accounts, seed 42, labels stratified within old/new sources; 5-fold CV within training only, 16 preset configurations, positive-class F1 objective.
- Holdout accuracy 0.970847; macro-F1 0.970826; bot precision 0.977948; bot recall 0.962264; confusion matrix [[1078, 23], [40, 1020]] (rows=true, columns=predicted; class order 0,1).
- Same-data 46-feature comparison macro-F1 0.970826; added POS features did not show a clear improvement. Paired-bootstrap macro-F1 delta 0.00000; 95% conditional account interval [-0.00324, 0.00325].
- The distributed model is a subsequent full-data refit and was not used to compute the heldout numbers.
- New cohort labels use AI contextual reading, not independent human gold annotation; bot-class examples indicate suspected coordinated amplification, not individually confirmed software automation. Account-level tests do not establish campaign-level or external generalization.
- Runtime: scikit-learn 1.6.1, jieba 0.42.1; package dependencies constrain compatible versions. Model SHA256: e864d312e61cb42a04e0959eb7a972d18b9c275b17f8151975867a34895754ae.
