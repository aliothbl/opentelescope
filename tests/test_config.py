from __future__ import annotations

import socket
import urllib.request
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from roman_explorer import __version__, config
from roman_explorer.cli import app
from roman_explorer.config import Settings

from .conftest import NetworkBlocked

pytest_plugins = ["pytester"]

FAKE_TOKEN = "tok-MUST-NOT-LEAK-123"


class TestCacheDir:
    def test_param_wins_over_env(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("ROMAN_EXPLORER_CACHE", str(tmp_path / "env"))
        assert Settings(cache_dir=tmp_path / "param").cache_dir == tmp_path / "param"

    def test_env_var_wins_over_xdg(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("ROMAN_EXPLORER_CACHE", str(tmp_path / "env"))
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
        assert config.default_cache_dir() == tmp_path / "env"

    def test_xdg(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
        assert config.default_cache_dir() == tmp_path / "xdg" / "roman-explorer"

    def test_home_fallback(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
        monkeypatch.setenv("HOME", str(tmp_path))
        assert config.default_cache_dir() == tmp_path / ".cache" / "roman-explorer"

    def test_subdirs(self, tmp_path: Path) -> None:
        s = Settings(cache_dir=tmp_path)
        assert s.searches_dir == tmp_path / "searches"
        assert s.files_dir == tmp_path / "files"

    def test_tilde_expanded(self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
        monkeypatch.setenv("HOME", str(tmp_path))
        assert Settings(cache_dir=Path("~/c")).cache_dir == tmp_path / "c"


class TestSettings:
    def test_defaults(self) -> None:
        s = Settings()
        assert s.timeout == 120.0
        assert s.retries == 5
        assert s.search_ttl == timedelta(hours=24)

    @pytest.mark.parametrize("kwargs", [{"timeout": 0}, {"retries": 0}, {"max_wait": -1}])
    def test_invalid(self, kwargs: dict[str, Any]) -> None:
        with pytest.raises(ValueError):
            Settings(**kwargs)


class TestToken:
    def test_read_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("MAST_API_TOKEN", f"  {FAKE_TOKEN}\n")
        assert config.mast_token() == FAKE_TOKEN

    @pytest.mark.parametrize("value", [None, "", "   "])
    def test_absent(self, monkeypatch: pytest.MonkeyPatch, value: str | None) -> None:
        if value is None:
            monkeypatch.delenv("MAST_API_TOKEN", raising=False)
        else:
            monkeypatch.setenv("MAST_API_TOKEN", value)
        assert config.mast_token() is None

    def test_not_in_settings_repr(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("MAST_API_TOKEN", FAKE_TOKEN)
        assert FAKE_TOKEN not in repr(Settings())


class TestNetworkBlock:
    def test_socket_connect_blocked(self) -> None:
        with pytest.raises(NetworkBlocked):
            socket.create_connection(("archive.stsci.edu", 443), timeout=1)

    def test_http_blocked(self) -> None:
        with pytest.raises(NetworkBlocked):
            urllib.request.urlopen("https://mast.stsci.edu", timeout=1)

    def test_remote_tests_are_not_blocked(self, pytester: pytest.Pytester) -> None:
        """The network block leaves ``remote`` tests unpatched and patches the others.

        Checked by identity of ``socket.create_connection``, without any I/O.
        """
        pytester.makeconftest((Path(__file__).parent / "conftest.py").read_text())
        pytester.makeini("[pytest]\nmarkers =\n    remote: real network\n")
        pytester.makepyfile(
            """
            import socket
            import pytest

            REAL = socket.create_connection

            @pytest.mark.remote
            def test_remote():
                assert socket.create_connection is REAL

            def test_offline():
                assert socket.create_connection is not REAL
            """
        )
        result = pytester.runpytest_inprocess("-p", "no:cacheprovider")
        result.assert_outcomes(passed=2)


class TestCliSkeleton:
    def test_version(self) -> None:
        result = CliRunner().invoke(app, ["--version"])
        assert result.exit_code == 0
        assert __version__ in result.output

    def test_help(self) -> None:
        result = CliRunner().invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "Roman WFI" in result.output
