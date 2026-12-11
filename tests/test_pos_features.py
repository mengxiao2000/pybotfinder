import json
import math
from types import SimpleNamespace
from unittest.mock import patch

import pytest
import numpy as np

from pybotfinder.feature_extractor import FeatureExtractor, POS_FEATURE_NAMES, _pos_counts
from pybotfinder.model_trainer import ModelTrainer


def test_pos_mean_sample_std_and_zero_post_denominator():
    extractor = FeatureExtractor()
    with patch('pybotfinder.feature_extractor._pos_counts', side_effect=[(2, 1, 0, 1, 1), (0, 0, 0, 0, 0)]):
        features = extractor._extract_pos_features([{'text_raw': '本人正文'}, {'text_raw': '转发微博'}])
    assert features['avg_pos_noun_count'] == 1
    assert features['std_pos_noun_count'] == pytest.approx(math.sqrt(2))
    assert features['avg_pos_verb_count'] == .5
    assert len(features) == 10


def test_pos_flag_subtypes_are_grouped_by_documented_prefix():
    tagger = SimpleNamespace(cut=lambda *args, **kwargs: [SimpleNamespace(flag=s) for s in
                              ['n', 'nr', 'ns', 'vn', 'v', 'an', 'ad', 'd', 'r', 'rr', 'x', 'm']])
    _pos_counts.cache_clear()
    with patch('pybotfinder.feature_extractor._get_pos_tagger', return_value=tagger):
        assert _pos_counts('unique controlled input') == (3, 2, 2, 1, 2)
    _pos_counts.cache_clear()


def test_pos_never_reads_nested_original_or_other_users_repost_chain():
    post = {'text': '<a>我喜欢北京</a> [笑哭] #话题# https://example.com //@别人:大量第三方文字',
            'retweeted_status': {'text_raw': '第三方原文'}}
    assert FeatureExtractor._clean_text_for_pos(post) == '我喜欢北京'
    assert FeatureExtractor._clean_text_for_pos({'text_raw': '转发微博 [笑哭]'}) == ''


def test_empty_single_post_and_default_schema_are_stable():
    extractor = FeatureExtractor()
    assert all(extractor.extract_posts_features(None)[k] == 0 for k in POS_FEATURE_NAMES)
    single = extractor._extract_pos_features([{'text_raw': '我在北京读书'}])
    assert single['avg_pos_noun_count'] >= 1
    assert single['avg_pos_pronoun_count'] >= 1
    assert all(single[k] == 0 for k in POS_FEATURE_NAMES if k.startswith('std_'))
    assert all(math.isfinite(v) for v in single.values())


def test_owned_filter_deduplicates_and_ignores_foreign_recommendations():
    own = {'id': 1, 'user': {'id': 123}, 'text_raw': '我读书'}
    foreign = {'id': 2, 'user': {'id': 999}, 'text_raw': '推荐内容'}
    assert FeatureExtractor.owned_unique_posts([own, foreign, own, None], '123') == [own]


@pytest.mark.parametrize('records', [
    [{'user_id': '1', 'label': 0, 'x': 1}, {'user_id': '1', 'label': 0, 'x': 1}],
    [{'user_id': '1', 'label': 0, 'x': 1}, {'user_id': '2', 'label': 1, 'y': 1}],
    [{'user_id': '1', 'label': 0, 'source': 'human'}],
    [{'user_id': '1', 'label': 0, 'x': float('nan')}],
])
def test_training_rejects_leaking_or_broken_rows(tmp_path, records):
    path = tmp_path / 'features.json'
    path.write_text(json.dumps(records))
    with pytest.raises(ValueError):
        ModelTrainer(str(path)).load_features()


def test_actual_cv_training_supports_unicode_t7_temporary_path(tmp_path, monkeypatch):
    monkeypatch.setenv('JOBLIB_TEMP_FOLDER', str(tmp_path / '中文临时目录'))
    X = np.arange(80).reshape(40, 2)
    y = np.array([0, 1] * 20)
    trainer = ModelTrainer()
    result = trainer.train_with_cv(X, y, cv_folds=2,
                                  param_grid={'n_estimators': [5], 'max_depth': [2]}, search_jobs=2)
    assert len(result['cv_scores']) == 2
    assert trainer.model.predict_proba(X).shape == (40, 2)
