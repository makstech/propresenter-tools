import pytest

from propresenter_tools import build, check, load_rules, slide_action


@pytest.fixture
def make(tmp_path):
    """Build a bundle from {group: [slide text, ...]} and return its path."""

    def _make(content, arrangements=None, name='Song', **options):
        groups = [(g, [[slide_action(t)] for t in texts]) for g, texts in content.items()]
        return build(name, groups, arrangements, tmp_path, **options)

    return _make


@pytest.fixture
def problems(tmp_path):
    """The names of the rules that a file breaks."""

    def _problems(path, rules):
        file = tmp_path / 'rules.toml'
        file.write_text(rules, 'utf-8')
        return {p.rule for found in check(path, load_rules(file)).values() for p in found}

    return _problems
