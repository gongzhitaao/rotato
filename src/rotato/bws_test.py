"""Tests for the read-only Bitwarden wrapper (SDK faked)."""

# pylint: disable=redefined-outer-name,protected-access

import types
import uuid

import pytest

import rotato.bws as bws

_ORG = uuid.UUID("99999999-9999-9999-9999-999999999999")
_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")


def _ok(data):
    return types.SimpleNamespace(success=True, data=data, error_message=None)


def _err(msg):
    return types.SimpleNamespace(success=False, data=None, error_message=msg)


class FakeSecrets:
    """Stands in for the SDK's secrets() client."""

    def __init__(self, fail=False):
        self.fail = fail

    def get(self, secret_id):
        if self.fail:
            # the real SDK raises rather than returning success=False
            raise Exception("[404 Not Found] Resource not found.")  # pylint: disable=broad-exception-raised
        assert secret_id == str(_ID)
        return _ok(
            types.SimpleNamespace(value="VAL", organization_id=_ORG, id=_ID)
        )

    def list(self, organization_id):
        assert organization_id == str(_ORG)
        item = types.SimpleNamespace(key="gl", id=_ID)
        return _ok(types.SimpleNamespace(data=[item]))


class FakeSdk:
    """Stands in for bitwarden_sdk.BitwardenClient."""

    def __init__(self, login_ok=True, fail=False):
        self.login_ok = login_ok
        self._secrets = FakeSecrets(fail)

    def auth(self):
        def login(token):
            assert token
            if not self.login_ok:
                raise Exception("[401] Invalid access token")  # pylint: disable=broad-exception-raised
            return _ok(None)

        return types.SimpleNamespace(login_access_token=login)

    def secrets(self):
        return self._secrets


@pytest.fixture
def sdk(monkeypatch):
    def install(**kwargs):
        fake = FakeSdk(**kwargs)
        monkeypatch.setattr(
            bws.bitwarden_sdk, "BitwardenClient", lambda settings: fake
        )
        return fake

    return install


def test_get_value(sdk):
    sdk()
    assert bws.BwsClient("TOK").get_value(str(_ID)) == "VAL"


def test_organization_of_is_str(sdk):
    sdk()
    assert bws.BwsClient("TOK").organization_of(str(_ID)) == str(_ORG)


def test_list_secrets(sdk):
    sdk()
    assert bws.BwsClient("TOK").list_secrets(str(_ORG)) == [("gl", str(_ID))]


def test_login_failure_exits_cleanly(sdk):
    sdk(login_ok=False)
    with pytest.raises(SystemExit, match="Invalid access token"):
        bws.BwsClient("BAD")


def test_request_failure_exits_cleanly(sdk):
    sdk(fail=True)
    with pytest.raises(SystemExit, match="404 Not Found"):
        bws.BwsClient("TOK").get_value(str(_ID))


def test_in_band_failure_exits_cleanly(sdk):
    fake = sdk()
    fake._secrets.get = lambda secret_id: _err("in-band failure")
    with pytest.raises(SystemExit, match="in-band failure"):
        bws.BwsClient("TOK").get_value(str(_ID))
