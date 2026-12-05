"""Tests for rebuilding the name cache (rotato refresh)."""

# pylint: disable=redefined-outer-name

import pytest

import rotato.config as config
import rotato.refresh as refresh


class FakeClient:
    """Stands in for bws.BwsClient."""

    def __init__(self, listing, orgs=None):
        self.listing = listing
        self.orgs = orgs or {}
        self.listed_org = None

    def organization_of(self, uuid):
        if uuid not in self.orgs:
            raise SystemExit("rotato: bitwarden: not found")
        return self.orgs[uuid]

    def list_secrets(self, organization_id):
        self.listed_org = organization_id
        return self.listing


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("ROTATO_CONFIG_DIR", str(tmp_path))
    (tmp_path / "token").write_text("TOK")

    def install(client):
        monkeypatch.setattr(refresh.bws, "BwsClient", lambda token: client)
        return client

    return install


def test_writes_names_and_reports_diff(env, capsys):
    config.save_cache(config.Cache({"old": "U0", "keep": "U1"}, "ORG"))
    client = env(FakeClient([("keep", "U1"), ("new", "U2")]))
    cache = refresh.refresh()
    assert client.listed_org == "ORG"
    assert cache.secrets == {"keep": "U1", "new": "U2"}
    assert config.load_cache() == cache
    captured = capsys.readouterr()
    assert captured.out == ""  # print relies on stdout staying clean
    assert "2 secrets (1 new, 1 removed)" in captured.err
    assert "+ new" in captured.err
    assert "- old" in captured.err


def test_skips_duplicate_keys(env, capsys):
    config.save_cache(config.Cache({}, "ORG"))
    env(FakeClient([("dup", "U1"), ("dup", "U2"), ("ok", "U3")]))
    assert refresh.refresh().secrets == {"ok": "U3"}
    assert "share the key 'dup'" in capsys.readouterr().err


def test_learns_org_from_legacy_entry(env):
    config.save_cache(config.Cache({"stale": "GONE", "gl": "U1"}))
    client = env(FakeClient([("gl", "U1")], orgs={"U1": "ORG"}))
    assert refresh.refresh().organization_id == "ORG"
    assert client.listed_org == "ORG"


def test_asks_for_org_on_empty_cache(env, monkeypatch):
    client = env(FakeClient([("gl", "U1")]))
    monkeypatch.setattr("builtins.input", lambda prompt="": " ORG \n")
    refresh.refresh()
    assert client.listed_org == "ORG"
    assert config.load_cache().organization_id == "ORG"


def test_empty_org_answer_exits(env, monkeypatch):
    env(FakeClient([]))
    monkeypatch.setattr("builtins.input", lambda prompt="": "")
    with pytest.raises(SystemExit, match="organization"):
        refresh.refresh()
