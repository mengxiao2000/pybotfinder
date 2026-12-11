#!/usr/bin/env python3
"""Portable retraining using local raw data and the released account lists."""
import argparse
import json
from pathlib import Path
from pybotfinder import FeatureExtractor, ModelTrainer
from pybotfinder.evaluation import freeze_split

GRID = {'n_estimators': [100, 200], 'max_depth': [None, 15],
        'min_samples_leaf': [1, 2], 'max_features': ['sqrt', 'log2'],
        'min_samples_split': [2], 'max_samples': [None]}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', type=Path, default=Path('dataset'))
    parser.add_argument('--account-lists', type=Path, default=Path('account_list'))
    parser.add_argument('--output-dir', type=Path, default=Path('artifacts'))
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    extractor = FeatureExtractor(str(args.dataset/'profiles_dir'), str(args.dataset/'posts_dir'))
    label_by_uid = {}
    origin_by_uid = {}
    for path in sorted(args.account_lists.glob('*.txt')):
        if path.name.startswith('.'): continue
        label = int(path.name.startswith('bot'))
        for uid in path.read_text().split():
            if uid in label_by_uid and label_by_uid[uid] != label:
                raise ValueError('Conflicting labels for '+uid)
            label_by_uid[uid] = label
            origin_by_uid[uid] = 'updated' if path.stem.endswith('_20261211') else 'legacy'
    records = []
    for uid, label in sorted(label_by_uid.items(), key=lambda item: int(item[0])):
        features = extractor.extract_features(uid)
        if features is not None:
            features['label'] = label
            records.append(features)
    feature_file = args.output_dir/'features.json'
    extractor.save_features(records, str(feature_file))
    trainer = ModelTrainer(str(feature_file))
    X, y, names = trainer.load_features()
    trainer.feature_names = names
    provenance = [dict(user_id=r['user_id'], status='included', origin=origin_by_uid[r['user_id']]) for r in records]
    train_indices, test_indices = freeze_split(records, provenance)
    Xtrain, Xtest = X[train_indices], X[test_indices]
    ytrain, ytest = y[train_indices], y[test_indices]
    cv = trainer.train_with_cv(Xtrain,ytrain,param_grid=GRID,search_jobs=args.jobs)
    metrics = trainer.evaluate(Xtest,ytest)
    trainer.save_model(str(args.output_dir/'holdout_model.pkl'))
    trainer.model.fit(X,y)
    trainer.save_model(str(args.output_dir/'bot_detection_model.pkl'))
    result = {'accounts':len(records),'features':len(names),'cv_results':cv,'test_results':metrics}
    (args.output_dir/'training_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps(result,ensure_ascii=False))

if __name__ == '__main__':
    main()
