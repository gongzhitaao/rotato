"""Tests for the token file and the secret-name cache."""

import json
import stat

import pytest

import rotato.config as config

_U1 = "11111111-1111-1111-1111-111111111111"
_U2 = "22222222-2222-2222-2222-222222222222"


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("ROTATO_CONFIG_DIR", str(tmp_path))
    monkeypatch.delenv("ROTATO_TOKEN_FILE", raising=False)
    monkeypatch.delenv("ROTATO_SECRETS_FILE", raising=False)


def _write(tmp_path, data):
    (tmp_path / "secrets.json").write_text(json.dumps(data), encoding="utf-8")


def test_save_and_load_roundtrip():
    config.save_cache(config.Cache({"b": _U2, "a": _U1}, "ORG"))
    cache = config.load_cache()
    assert cache.secrets == {"a": _U1, "b": _U2}
    assert cache.organization_id == "ORG"


def test_uuid_of_by_name_and_uuid():
    cache = config.Cache({"gl": _U1})
    assert cache.uuid_of("gl") == _U1
    assert cache.uuid_of(_U1) == _U1
    assert cache.uuid_of("nope") is None


def test_loads_legacy_0_1_format(tmp_path):
    _write(tmp_path, {"legacy": _U1})
    assert config.load_cache().secrets == {"legacy": _U1}


def test_loads_legacy_0_4_format(tmp_path):
    _write(
        tmp_path,
        {
            "gl": {"uuid": _U1, "kind": "token"},
            "gh": {"uuid": _U2, "kind": "github-app", "app_id": "1"},
            "bad": {"kind": "token"},
        },
    )
    cache = config.load_cache()
    assert cache.secrets == {"gl": _U1, "gh": _U2}
    assert cache.organization_id == ""


def test_missing_cache_is_empty():
    assert config.load_cache() == config.Cache()


@pytest.mark.parametrize("raw", [b"\xff\xfe not utf-8", b"[1, 2]", b"{oops"])
def test_corrupt_cache_is_empty(tmp_path, raw):
    # completion reads the cache and must never crash
    (tmp_path / "secrets.json").write_bytes(raw)
    assert config.load_cache() == config.Cache()


def test_read_token_strips(tmp_path, monkeypatch):
    token = tmp_path / "tok"
    token.write_text("  sekret\n")
    monkeypatch.setenv("ROTATO_TOKEN_FILE", str(token))
    assert config.read_token() == "sekret"


def test_read_token_missing_points_at_refresh():
    with pytest.raises(SystemExit, match="rotato refresh"):
        config.read_token()


def test_ensure_token_prompts_and_writes_0600(tmp_path, monkeypatch):
    monkeypatch.setattr(config.getpass, "getpass", lambda prompt="": "TOK\n")
    assert config.ensure_token() == "TOK"
    path = tmp_path / "token"
    assert path.read_text() == "TOK"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_ensure_token_tightens_preexisting_empty_file(tmp_path, monkeypatch):
    path = tmp_path / "token"
    path.write_text("")
    path.chmod(0o644)
    monkeypatch.setattr(config.getpass, "getpass", lambda prompt="": "TOK")
    config.ensure_token()
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_ensure_token_keeps_existing(tmp_path, monkeypatch):
    (tmp_path / "token").write_text("OLD")

    def no_prompt(prompt=""):
        raise AssertionError("must not prompt")

    monkeypatch.setattr(config.getpass, "getpass", no_prompt)
    assert config.ensure_token() == "OLD"
