"""Tests for rotato self update."""

import types

import rotato.selfupdate as selfupdate


def test_uv_tool_runs_upgrade(monkeypatch):
    monkeypatch.setattr(
        selfupdate.sys, "prefix", "/home/u/.local/share/uv/tools/rotato"
    )
    monkeypatch.setattr(selfupdate.shutil, "which", lambda name: "/bin/uv")
    seen = {}

    def fake_run(argv, check):
        seen["argv"] = argv
        seen["check"] = check
        return types.SimpleNamespace(returncode=0)

    monkeypatch.setattr(selfupdate.subprocess, "run", fake_run)
    assert selfupdate.run() == 0
    assert seen["argv"] == ["/bin/uv", "tool", "upgrade", "rotato"]
    assert seen["check"] is False  # exit code is passed through instead


def test_non_uv_install_explains(monkeypatch, capsys):
    monkeypatch.setattr(selfupdate.sys, "prefix", "/usr")
    monkeypatch.setattr(selfupdate.shutil, "which", lambda name: "/bin/uv")
    assert selfupdate.run() == 1
    assert "pipx upgrade rotato" in capsys.readouterr().err


def test_uv_missing_explains(monkeypatch):
    monkeypatch.setattr(
        selfupdate.sys, "prefix", "/home/u/.local/share/uv/tools/rotato"
    )
    monkeypatch.setattr(selfupdate.shutil, "which", lambda name: None)
    assert selfupdate.run() == 1
