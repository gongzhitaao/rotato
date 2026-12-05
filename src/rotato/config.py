"""Local state: this machine's Bitwarden token and the secret-name cache.

State lives under ~/.config/rotato/ (override the whole dir with
ROTATO_CONFIG_DIR, or a single file with ROTATO_TOKEN_FILE /
ROTATO_SECRETS_FILE):

  token         this machine's read-only BWS access token (chmod 600)
  secrets.json  the name cache that `rotato refresh` writes:
                {"organization_id": ..., "secrets": {name: uuid}}

The cache holds names and uuids only, never values, so `list` and tab
completion are instant and work offline.  Older rotato versions wrote
{name: uuid} or {name: {"uuid": ...}}; those still load, so an upgraded machine
keeps working until its first refresh rewrites the file.
"""

import dataclasses
import getpass
import json
import os
import pathlib
import sys


def config_dir() -> pathlib.Path:
    override = os.environ.get("ROTATO_CONFIG_DIR")
    if override:
        return pathlib.Path(override)
    return pathlib.Path.home() / ".config" / "rotato"


def token_file() -> pathlib.Path:
    override = os.environ.get("ROTATO_TOKEN_FILE")
    return pathlib.Path(override) if override else config_dir() / "token"


def secrets_file() -> pathlib.Path:
    override = os.environ.get("ROTATO_SECRETS_FILE")
    if override:
        return pathlib.Path(override)
    return config_dir() / "secrets.json"


def read_token() -> str:
    """This machine's read-only BWS access token; exits if missing/empty."""
    path = token_file()
    try:
        token = path.read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise SystemExit(
            f"rotato: cannot read token file {path}; run 'rotato refresh'"
        ) from exc
    if not token:
        raise SystemExit(f"rotato: token file is empty: {path}")
    return token


def ensure_token() -> str:
    """Return the token, prompting for it (and storing it 0600) if missing."""
    path = token_file()
    if path.exists() and path.stat().st_size > 0:
        return read_token()
    path.parent.mkdir(parents=True, exist_ok=True)
    token = getpass.getpass(
        "Paste this machine's READ-ONLY BWS token: "
    ).strip()
    if not token:
        raise SystemExit("rotato: no token given")
    # 0600 from creation, and fchmod to tighten a pre-existing (e.g. empty,
    # world-readable) file we're about to overwrite — os.open's mode only
    # applies on create.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fobj:
        os.fchmod(fobj.fileno(), 0o600)
        fobj.write(token)
    print(f"wrote {path} (chmod 600)", file=sys.stderr)
    return token


@dataclasses.dataclass
class Cache:
    """The name cache: secret names -> uuids, plus the org to list from."""

    secrets: dict[str, str] = dataclasses.field(default_factory=dict)
    organization_id: str = ""

    def uuid_of(self, name_or_uuid: str) -> str | None:
        if name_or_uuid in self.secrets:
            return self.secrets[name_or_uuid]
        if name_or_uuid in self.secrets.values():
            return name_or_uuid
        return None


def _uuid_from_legacy(value) -> str | None:
    if isinstance(value, str):
        return value  # 0.1.x: {name: uuid}
    if isinstance(value, dict) and isinstance(value.get("uuid"), str):
        return value["uuid"]  # 0.2-0.4: {name: {"uuid": ..., "kind": ...}}
    return None


def load_cache() -> Cache:
    """The name cache; empty if absent or unparseable (never raises).

    It also runs during shell completion, which must not error.
    """
    try:
        data = json.loads(secrets_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        # ValueError covers JSONDecodeError and non-UTF-8 UnicodeDecodeError.
        return Cache()
    if not isinstance(data, dict):
        return Cache()
    if isinstance(data.get("secrets"), dict):
        secrets = {
            k: v for k, v in data["secrets"].items() if isinstance(v, str)
        }
        org = data.get("organization_id")
        return Cache(secrets, org if isinstance(org, str) else "")
    legacy = {k: _uuid_from_legacy(v) for k, v in data.items()}
    return Cache({k: v for k, v in legacy.items() if v})


def save_cache(cache: Cache) -> None:
    """Write the cache atomically (temp file in the same dir, then rename)."""
    path = secrets_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "organization_id": cache.organization_id,
        "secrets": dict(sorted(cache.secrets.items())),
    }
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
