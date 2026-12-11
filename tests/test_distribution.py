import hashlib
import json
from importlib.resources import files
import pytest

from pybotfinder import BotPredictor, __version__
from pybotfinder import cli


def test_default_model_and_packaged_account_lists_are_complete():
    package = files('pybotfinder')
    metadata = json.loads(package.joinpath('model_metadata.json').read_text())
    summary = json.loads(package.joinpath('dataset_summary.json').read_text())
    assert __version__ == metadata['package_version'] == '0.4.1'
    content = package.joinpath('bot_detection_model.pkl').read_bytes()
    assert len(content) > 1_000_000
    assert hashlib.sha256(content).hexdigest() == metadata['model_sha256']
    model = BotPredictor()
    assert len(model.feature_names) == model.model.n_features_in_ == 56
    ids = []
    for name, count in summary['lists'].items():
        values = package.joinpath('account_lists', name).read_text().split()
        assert len(values) == count and all(v.isdigit() for v in values)
        ids.extend(values)
    assert len(ids) == len(set(ids)) == 10804
    assert summary['lists']['bot_20261211.txt'] == 525
    assert summary['lists']['human_20261211.txt'] == 500


@pytest.mark.parametrize('name', ['collect', 'extract', 'train', 'predict'])
def test_console_entry_points_parse_help_without_arguments(name, monkeypatch):
    monkeypatch.setattr('sys.argv', ['pybotfinder-'+name, '--help'])
    with pytest.raises(SystemExit) as exit_info:
        getattr(cli, name)()
    assert exit_info.value.code == 0


def test_weibo_hour_features_are_independent_of_machine_timezone():
    from pybotfinder import FeatureExtractor
    from datetime import datetime
    ts = datetime.strptime('Thu Dec 10 12:00:00 +0800 2026', '%a %b %d %H:%M:%S %z %Y').timestamp()
    features = FeatureExtractor()._extract_hour_distribution_features([ts])
    assert features['hour_distribution_mean'] == 12


def test_collector_uses_real_cookie_header_and_refreshes_csrf(tmp_path):
    from pybotfinder import WeiboCollector
    collector = WeiboCollector(cookie='SUB=example; XSRF-TOKEN=a%2Fb', output_dir=str(tmp_path))
    assert collector.headers['Cookie'] == 'SUB=example; XSRF-TOKEN=a%2Fb'
    assert collector.headers['x-xsrf-token'] == 'a/b'
    assert not collector.cookies
    collector.set_cookie('SUB=replaced')
    assert collector.headers['Cookie'] == 'SUB=replaced'
    assert 'x-xsrf-token' not in collector.headers


def test_api_error_profile_is_not_converted_into_a_prediction():
    predictor = object.__new__(BotPredictor)
    with pytest.raises(ValueError):
        predictor.extract_features({'ok': 0, 'msg': 'not logged in'}, [])
