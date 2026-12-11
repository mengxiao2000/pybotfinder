import numpy as np

from pybotfinder.evaluation import freeze_split, metrics, paired_bootstrap


def test_account_split_keeps_uid_unique_and_origin_class_stratified():
    records, provenance = [], []
    for origin in ['legacy', 'updated']:
        for label in [0, 1]:
            for i in range(20):
                uid = f'{origin}_{label}_{i}'
                records.append(dict(user_id=uid, label=label))
                provenance.append(dict(user_id=uid, status='included', origin=origin))
    train, test = freeze_split(records, provenance)
    assert len(train) == 64 and len(test) == 16
    assert not {records[i]['user_id'] for i in train} & {records[i]['user_id'] for i in test}
    assert all(sum(records[i]['label'] == label and provenance[i]['origin'] == origin for i in test) == 4
               for origin in ['legacy', 'updated'] for label in [0, 1])


def test_threshold_ties_match_random_forest_human_class_first():
    result = metrics(np.array([0, 1]), np.array([.5, .9]))
    assert result['confusion_matrix'] == [[1, 0], [0, 1]]


def test_paired_bootstrap_equal_predictions_have_zero_delta_and_interval():
    y = np.array([0, 0, 1, 1])
    probabilities = np.array([.1, .8, .2, .9])
    result = paired_bootstrap(y, probabilities, probabilities, ['a0', 'a0', 'a1', 'a1'], repetitions=100)
    assert result['macro_f1_delta'] == 0
    assert result['percentile_95_ci'] == [0, 0]
