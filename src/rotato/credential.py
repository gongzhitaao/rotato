"""`rotato print` — emit a secret's current value by name.

Looks the name (or uuid) up in the cache, refreshing it once if the name is
unknown, then fetches the value live from Bitwarden.  Values are never cached.
This is the single fetch primitive: git credential helpers, env vars and
scripts all call `rotato print <name>`.
"""

import sys

from rotato import bws, config, refresh


def _raw_value(uuid: str) -> str:
    """The stored value of a Bitwarden secret, read-only, by uuid."""
    return bws.BwsClient(config.read_token()).get_value(uuid)


def _protocol_safe(value: str) -> str:
    """Return a value safe to emit on git's line-oriented credential wire.

    A trailing newline/carriage-return is a benign artifact of how the secret
    was stored (piped in, pasted from a file) and cannot corrupt the protocol —
    git's helper terminates the value line itself — so strip it.  An *interior*
    newline/carriage-return/NUL, however, lets the rest of the value be reparsed
    by git as attribute lines; refuse rather than emit an attacker-shaped
    credential.  This also refuses multi-line values such as private keys.
    """
    value = value.rstrip("\r\n")
    if any(c in value for c in ("\n", "\r", "\0")):
        raise SystemExit(
            "rotato: value contains a newline or control character; refusing "
            "to print it (it is not a single-line token)"
        )
    return value


def value_of(name_or_uuid: str) -> str:
    """The current value of a secret, by cached name or uuid."""
    uuid = config.load_cache().uuid_of(name_or_uuid)
    if uuid is None:
        print(f"'{name_or_uuid}' not cached; refreshing...", file=sys.stderr)
        uuid = refresh.refresh().uuid_of(name_or_uuid)
    if uuid is None:
        raise SystemExit(
            f"rotato: no secret named '{name_or_uuid}'; see 'rotato list'"
        )
    return _protocol_safe(_raw_value(uuid))
