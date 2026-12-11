"""Account-level splitting and paired model evaluation helpers."""
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, average_precision_score, classification_report, confusion_matrix, f1_score, roc_auc_score

def freeze_split(records, provenance, seed=42):
    by_uid = {r['user_id']: r for r in provenance if r['status'] == 'included'}
    train, test = [], []
    for origin in ['legacy', 'updated']:
        indices = np.array([i for i, r in enumerate(records) if by_uid[r['user_id']]['origin'] == origin])
        if not len(indices):
            continue
        labels = np.array([records[i]['label'] for i in indices])
        a, b = train_test_split(indices, test_size=.2, random_state=seed, stratify=labels)
        train.extend(a.tolist())
        test.extend(b.tolist())
    train, test = np.array(sorted(train)), np.array(sorted(test))
    assert not set(train) & set(test)
    assert len(train) + len(test) == len(records)
    assert not {records[i]['user_id'] for i in train} & {records[i]['user_id'] for i in test}
    return train, test

def metrics(y, probabilities):
    y = np.asarray(y)
    pred = (np.asarray(probabilities) > .5).astype(int)
    report = classification_report(y, pred, labels=[0, 1], target_names=['human', 'bot'],
                                   output_dict=True, zero_division=0)
    result = dict(n=len(y), accuracy=float(accuracy_score(y, pred)),
                  f1_macro=float(f1_score(y, pred, labels=[0, 1], average='macro', zero_division=0)),
                  f1_bot=float(f1_score(y, pred, zero_division=0)),
                  precision_bot=report['bot']['precision'], recall_bot=report['bot']['recall'],
                  precision_human=report['human']['precision'], recall_human=report['human']['recall'],
                  confusion_matrix=confusion_matrix(y, pred, labels=[0, 1]).tolist(), report=report)
    result['roc_auc'] = float(roc_auc_score(y, probabilities)) if len(set(y)) > 1 else None
    result['average_precision'] = float(average_precision_score(y, probabilities)) if len(set(y)) > 1 else None
    return result

def paired_bootstrap(y, baseline, pos, strata, repetitions=2000):
    rng = np.random.default_rng(20261211)
    y, b, c = np.asarray(y), np.asarray(baseline) > .5, np.asarray(pos) > .5
    groups = [np.flatnonzero(np.asarray(strata) == s) for s in sorted(set(strata))]
    def macro(truth, pred):
        tp = np.sum(truth & pred, axis=1)
        tn = np.sum(~truth & ~pred, axis=1)
        mistakes = np.sum(truth != pred, axis=1)
        return .5 * (2*tp / (2*tp + mistakes) + 2*tn / (2*tn + mistakes))
    deltas = []
    for _ in range(repetitions // 100):
        sample = np.concatenate([rng.choice(g, size=(100, len(g)), replace=True) for g in groups], axis=1)
        truth = y[sample].astype(bool)
        deltas.extend((macro(truth, c[sample]) - macro(truth, b[sample])).tolist())
    return dict(method='Paired account bootstrap stratified by origin and label', repetitions=len(deltas),
                macro_f1_delta=metrics(y, pos)['f1_macro']-metrics(y, baseline)['f1_macro'],
                percentile_95_ci=np.percentile(deltas, [2.5, 97.5]).tolist(),
                limitation='Conditional on this account sample; coordinated accounts may be correlated, and labels are not independent human gold.')
