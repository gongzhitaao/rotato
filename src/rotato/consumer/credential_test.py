"""Tests for producing the usable credential (rotato print)."""

# Tests stub the module's private raw-fetch primitive.
# pylint: disable=protected-access

import pytest

import rotato.consumer.config as config
import rotato.consumer.credential as credential


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("ROTATO_CONFIG_DIR", str(tmp_path))


def test_token_entry_returns_raw_value(monkeypatch):
    config.record_secret("gl", config.Entry(uuid="U", kind=config.KIND_TOKEN))
    monkeypatch.setattr(
        credential, "_raw_value", lambda u: "PATVALUE" if u == "U" else "?"
    )
    assert credential.usable_credential("gl") == "PATVALUE"


def test_legacy_github_app_entry_refused_without_fetch(monkeypatch):
    # The stored value is a private key: refuse before even fetching it.
    config.record_secret("gh", config.Entry(uuid="P", kind="github-app"))

    def no_fetch(uuid):
        raise AssertionError("must not fetch a github-app secret")

    monkeypatch.setattr(credential, "_raw_value", no_fetch)
    with pytest.raises(SystemExit, match="no longer supported"):
        credential.usable_credential("gh")


def test_uninstalled_exits():
    with pytest.raises(SystemExit):
        credential.usable_credential("nope")


def test_rejects_control_char_value(monkeypatch):
    config.record_secret("gl", config.Entry(uuid="U", kind=config.KIND_TOKEN))
    monkeypatch.setattr(credential, "_raw_value", lambda u: "abc\nhost=evil")
    with pytest.raises(SystemExit):
        credential.usable_credential("gl")


def test_strips_trailing_newline(monkeypatch):
    config.record_secret("gl", config.Entry(uuid="U", kind=config.KIND_TOKEN))
    monkeypatch.setattr(credential, "_raw_value", lambda u: "PATVALUE\n")
    assert credential.usable_credential("gl") == "PATVALUE"


def test_rejects_leading_newline(monkeypatch):
    config.record_secret("gl", config.Entry(uuid="U", kind=config.KIND_TOKEN))
    monkeypatch.setattr(credential, "_raw_value", lambda u: "\nPATVALUE")
    with pytest.raises(SystemExit):
        credential.usable_credential("gl")


def test_raw_value_reads_token_and_fetches(monkeypatch):
    monkeypatch.setattr(credential.config, "read_token", lambda: "TOK")
    seen = {}

    class FakeClient:
        def __init__(self, access_token=None):
            seen["token"] = access_token

        def get_value(self, uuid):
            seen["uuid"] = uuid
            return "VALUE"

    monkeypatch.setattr(credential.bws, "BwsClient", FakeClient)
    assert credential._raw_value("U1") == "VALUE"
    assert seen == {"token": "TOK", "uuid": "U1"}
