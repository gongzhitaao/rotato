# rotato

Print your tokens from
[Bitwarden Secrets Manager](https://bitwarden.com/products/secrets-manager/)
by name, so you never have to remember a UUID.

```bash
rotato list              # what secrets are there?
rotato print <name>      # print one's current value
rotato refresh           # pick up secrets added in Bitwarden
rotato self update       # upgrade rotato
```

## Install

```bash
uv tool install rotato
rotato refresh           # first run: asks for this machine's read-only token
```

`refresh` lists every secret this machine's **read-only** Bitwarden machine
account can see and caches their names (the secret's key in Bitwarden) in
`~/.config/rotato/secrets.json`.  Values are never cached: `print` fetches the
current value every time, so a token you rotate in Bitwarden is picked up
immediately.  If you `print` a name that isn't cached yet, rotato refreshes
once by itself.

The token is stored at `~/.config/rotato/token` (chmod 600).  On a machine with
no cache yet, the first `refresh` also asks for your Bitwarden organization id
(the Bitwarden SDK can't derive it from the token).

`print` refuses values with interior newlines or control characters (e.g. a
private key), since it is meant to emit single-line tokens.

## Use it

```bash
export GITLAB_TOKEN="$(rotato print gitlab_default)"
```

As a git credential helper, e.g. for gitlab.com:

```bash
git config --global credential.https://gitlab.com.username <git-user>
git config --global credential.https://gitlab.com.helper \
  '!f() { test "$1" = get || return 0; v=$(rotato print gitlab_default) || exit 1; printf "password=%s\n" "$v"; }; f'
```

## Shell completion

`rotato print <tab>` completes cached secret names (never values), via
[argcomplete](https://pypi.org/project/argcomplete/):

```bash
uv tool install argcomplete
eval "$(register-python-argcomplete rotato)"            # bash, in ~/.bashrc
eval "$(register-python-argcomplete -s zsh rotato)"     # zsh, in ~/.zshrc
```

## Development

```bash
uv sync
uv run pytest
uv run ruff format && uv run ruff check
uv run pylint src/rotato
```

Releases: bump `version` in `pyproject.toml`, then publish a GitHub release
tagged `v<version>`; CI publishes it to PyPI.

## License

[MIT](https://github.com/gongzhitaao/rotato/blob/main/LICENSE).
