"""Tests for the rotato CLI."""

# Completion tests reach the module's private completer and introspect
# argparse internals.
# pylint: disable=protected-access

import argparse

import argcomplete
import pytest

import rotato.cli as cli


@pytest.fixture(autouse=True)
def _isolate(tmp_path, monkeypatch):
    monkeypatch.setenv("ROTATO_CONFIG_DIR", str(tmp_path))
    cli.config.save_cache(
        cli.config.Cache({"gitlab_default": "U1", "raas": "U2"}, "ORG")
    )


def test_list_prints_sorted_names_only(capsys):
    assert cli.main(["list"]) == 0
    assert capsys.readouterr().out == "gitlab_default\nraas\n"


def test_print_outputs_value(monkeypatch, capsys):
    monkeypatch.setattr(cli.credential, "value_of", lambda n: f"VALUE-{n}")
    assert cli.main(["print", "raas"]) == 0
    assert capsys.readouterr().out == "VALUE-raas\n"


def test_refresh_dispatches(monkeypatch):
    calls = []
    monkeypatch.setattr(cli.refresh, "refresh", lambda: calls.append(1))
    assert cli.main(["refresh"]) == 0
    assert calls == [1]


def test_self_update_dispatches(monkeypatch):
    monkeypatch.setattr(cli.selfupdate, "run", lambda: 7)
    assert cli.main(["self", "update"]) == 7


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["self"],
        ["install", "uuid"],
        ["setup", "gitlab", "x"],
        ["gitlab-pat"],
        ["list", "secrets"],
    ],
)
def test_removed_or_incomplete_commands_exit_2(argv):
    with pytest.raises(SystemExit) as exc:
        cli.main(argv)
    assert exc.value.code == 2


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        cli.main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out.startswith("rotato ")


def test_complete_names():
    assert cli._complete_names("gi") == ["gitlab_default"]
    assert set(cli._complete_names("")) == {"gitlab_default", "raas"}


def test_print_has_name_completer():
    parser = cli._build_parser()
    subs = next(
        a for a in parser._actions if isinstance(a, argparse._SubParsersAction)
    )
    action = next(a for a in subs.choices["print"]._actions if a.dest == "name")
    assert action.completer is cli._complete_names


def test_autocomplete_only_under_env_guard(monkeypatch):
    seen = {}
    monkeypatch.setattr(
        argcomplete, "autocomplete", lambda parser: seen.setdefault("p", parser)
    )
    assert cli.main(["list"]) == 0
    assert "p" not in seen
    monkeypatch.setenv("_ARGCOMPLETE", "1")
    assert cli.main(["list"]) == 0
    assert isinstance(seen.get("p"), argparse.ArgumentParser)
