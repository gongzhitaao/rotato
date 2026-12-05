"""Tests for printing a secret's value (rotato print)."""

# Tests stub the module's private raw-fetch primitive.
# pylint: disable=protected-access

import pytest

import rotato.config as config
import rotato.credential as credential


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("ROTATO_CONFIG_DIR", str(tmp_path))
    config.save_cache(config.Cache({"gl": "U"}, "ORG"))


def _values(monkeypatch, value):
    monkeypatch.setattr(
        credential, "_raw_value", lambda u: value if u == "U" else "?"
    )


def test_by_name(monkeypatch):
    _values(monkeypatch, "PATVALUE")
    assert credential.value_of("gl") == "PATVALUE"


def test_by_uuid(monkeypatch):
    _values(monkeypatch, "PATVALUE")
    assert credential.value_of("U") == "PATVALUE"


def test_unknown_name_refreshes_once_then_finds(monkeypatch, capsys):
    calls = []

    def fake_refresh():
        calls.append(1)
        return config.Cache({"gl": "U", "new": "U"}, "ORG")

    monkeypatch.setattr(credential.refresh, "refresh", fake_refresh)
    _values(monkeypatch, "V")
    assert credential.value_of("new") == "V"
    assert calls == [1]
    assert capsys.readouterr().out == ""


def test_unknown_after_refresh_exits(monkeypatch):
    monkeypatch.setattr(
        credential.refresh, "refresh", lambda: config.Cache({}, "ORG")
    )
    with pytest.raises(SystemExit, match="rotato list"):
        credential.value_of("nope")


def test_strips_trailing_newline(monkeypatch):
    _values(monkeypatch, "PATVALUE\r\n")
    assert credential.value_of("gl") == "PATVALUE"


@pytest.mark.parametrize(
    "value",
    [
        "abc\nhost=evil",
        "\nPATVALUE",
        "a\0b",
        "-----BEGIN PRIVATE KEY-----\nMII\n-----END PRIVATE KEY-----\n",
    ],
)
def test_refuses_multiline_or_control_chars(monkeypatch, value):
    _values(monkeypatch, value)
    with pytest.raises(SystemExit, match="refusing"):
        credential.value_of("gl")


def test_raw_value_reads_token_and_fetches(monkeypatch):
    monkeypatch.setattr(credential.config, "read_token", lambda: "TOK")
    seen = {}

    class FakeClient:
        def __init__(self, access_token):
            seen["token"] = access_token

        def get_value(self, uuid):
            seen["uuid"] = uuid
            return "VALUE"

    monkeypatch.setattr(credential.bws, "BwsClient", FakeClient)
    assert credential._raw_value("U1") == "VALUE"
    assert seen == {"token": "TOK", "uuid": "U1"}
