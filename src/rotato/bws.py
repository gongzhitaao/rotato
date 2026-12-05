"""Thin read-only wrapper over the Bitwarden Secrets Manager SDK.

Isolated here so the rest of rotato depends only on these three calls.
Validated against bitwarden-sdk 2.1.0 (see the pin in pyproject); re-check the
method signatures if you bump it.
"""

import os

import bitwarden_sdk


def _call(fn, *args):
    """Run an SDK call; turn any failure into a clean one-line exit.

    The SDK raises a bare Exception carrying the server's message (e.g. 404 for
    a deleted secret, 401 for a bad token) rather than returning success=False.
    """
    try:
        resp = fn(*args)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        raise SystemExit(f"rotato: bitwarden: {exc}") from exc
    if not resp.success:  # defensive: the response schema allows it
        raise SystemExit(f"rotato: bitwarden: {resp.error_message}")
    return resp.data


class BwsClient:
    """Reads secrets visible to one (read-only) machine account."""

    def __init__(self, access_token: str):
        self._client = bitwarden_sdk.BitwardenClient(
            bitwarden_sdk.client_settings_from_dict(
                {
                    "apiUrl": os.environ.get(
                        "BWS_API_URL", "https://api.bitwarden.com"
                    ),
                    "identityUrl": os.environ.get(
                        "BWS_IDENTITY_URL", "https://identity.bitwarden.com"
                    ),
                    "deviceType": bitwarden_sdk.DeviceType.SDK,
                    "userAgent": "rotato",
                }
            )
        )
        _call(self._client.auth().login_access_token, access_token)

    def get_value(self, secret_id: str) -> str:
        return _call(self._client.secrets().get, secret_id).value

    def organization_of(self, secret_id: str) -> str:
        """The organization a secret belongs to (needed to list secrets)."""
        data = _call(self._client.secrets().get, secret_id)
        return str(data.organization_id)

    def list_secrets(self, organization_id: str) -> list[tuple[str, str]]:
        """(key, uuid) of every secret this machine account can read."""
        data = _call(self._client.secrets().list, organization_id)
        return [(s.key, str(s.id)) for s in data.data]
