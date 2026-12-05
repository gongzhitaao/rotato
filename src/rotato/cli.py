"""rotato CLI: print your tokens from Bitwarden Secrets Manager by name.

rotato list            list secret names (from the local cache)
rotato print <name>    print a secret's current value
rotato refresh         re-fetch the secret names from Bitwarden
rotato self update     upgrade rotato to the latest release
"""

import argparse
import importlib.metadata
import os

from rotato import config, credential, refresh, selfupdate


def _cmd_list(args) -> int:
    del args  # unused
    for name in sorted(config.load_cache().secrets):
        print(name)
    return 0


def _cmd_print(args) -> int:
    print(credential.value_of(args.name))
    return 0


def _cmd_refresh(args) -> int:
    del args  # unused
    refresh.refresh()
    return 0


def _cmd_self_update(args) -> int:
    del args  # unused
    return selfupdate.run()


def _complete_names(prefix, **_kwargs):
    """Tab-complete cached secret names (never their values)."""
    return [n for n in config.load_cache().secrets if n.startswith(prefix)]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rotato",
        description="Print your tokens from Bitwarden Secrets Manager by name.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s " + importlib.metadata.version("rotato"),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list secret names").set_defaults(
        func=_cmd_list
    )

    p_print = sub.add_parser("print", help="print a secret's current value")
    p_print.add_argument(
        "name", help="secret name (see 'rotato list')"
    ).completer = _complete_names
    p_print.set_defaults(func=_cmd_print)

    sub.add_parser(
        "refresh", help="re-fetch secret names from Bitwarden"
    ).set_defaults(func=_cmd_refresh)

    p_self = sub.add_parser("self", help="manage rotato itself")
    self_sub = p_self.add_subparsers(dest="self_command", required=True)
    self_sub.add_parser(
        "update", help="upgrade rotato to the latest release"
    ).set_defaults(func=_cmd_self_update)

    return parser


def main(argv=None) -> int:
    parser = _build_parser()

    # Shell completion (argcomplete). Imported and invoked only while actually
    # completing, so normal runs don't pay for it.
    # Activate with: eval "$(register-python-argcomplete rotato)"
    if os.environ.get("_ARGCOMPLETE"):
        import argcomplete  # pylint: disable=import-outside-toplevel

        argcomplete.autocomplete(parser)

    args = parser.parse_args(argv)
    return args.func(args)
