"""`rotato refresh` — rebuild the name cache from Bitwarden.

Lists every secret this machine's read-only account can see and records
name -> uuid, using each secret's Bitwarden key as its name.  Never fetches
values.  All messages go to stderr: `print` refreshes implicitly on an unknown
name, and its stdout must carry nothing but the credential.
"""

import collections
import sys

from rotato import bws, config


def _say(msg: str) -> None:
    print(msg, file=sys.stderr)


def _organization_id(client: bws.BwsClient, cache: config.Cache) -> str:
    """The org to list from: cached, else learned from a known secret, else
    asked for once (the SDK cannot derive it from the access token)."""
    if cache.organization_id:
        return cache.organization_id
    for uuid in cache.secrets.values():
        try:
            return client.organization_of(uuid)
        except SystemExit:
            continue  # stale uuid (secret deleted / access removed); try next
    org = input("Bitwarden organization id: ").strip()
    if not org:
        raise SystemExit("rotato: no organization id given")
    return org


def refresh() -> config.Cache:
    """Rebuild and save the cache; returns it."""
    client = bws.BwsClient(config.ensure_token())
    old = config.load_cache()
    org = _organization_id(client, old)

    by_key = collections.defaultdict(list)
    for key, uuid in client.list_secrets(org):
        by_key[key].append(uuid)
    secrets = {}
    for key, uuids in by_key.items():
        if len(uuids) > 1:
            _say(
                f"warning: {len(uuids)} secrets share the key '{key}'; "
                "skipping it (rename one in Bitwarden)"
            )
            continue
        secrets[key] = uuids[0]

    cache = config.Cache(secrets, org)
    config.save_cache(cache)

    added = sorted(secrets.keys() - old.secrets.keys())
    removed = sorted(old.secrets.keys() - secrets.keys())
    _say(f"{len(secrets)} secrets ({len(added)} new, {len(removed)} removed)")
    for name in added:
        _say(f"  + {name}")
    for name in removed:
        _say(f"  - {name}")
    return cache
