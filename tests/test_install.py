"""The package installs into a clean environment and the ``opentelescope`` command runs.

The wheel is built from this checkout with ``uv build`` and installed into a throwaway
tool directory, then ``opentelescope --help`` and ``opentelescope --version`` run from outside the
repository. Two installers, chosen by ``OPENTELESCOPE_INSTALL_TEST``:

* ``uv-offline`` (default, the offline suite): ``uv tool install --offline``, from the
  packages already in the uv cache. If the cache cannot provide them, the test is
  skipped, not failed: the offline suite never downloads anything.
* ``pipx`` (the ``install`` CI job on Linux, macOS and Windows): ``pipx install``, with
  network access, as a user would. Nothing is skipped in this mode.

``OPENTELESCOPE_INSTALL_TARGET`` installs something else than the local wheel, e.g.
``opentelescope==0.1.0`` once it is on PyPI.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from collections.abc import Sequence
from pathlib import Path

import pytest

import opentelescope

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = os.environ.get("OPENTELESCOPE_INSTALL_TEST", "uv-offline")
TARGET = os.environ.get("OPENTELESCOPE_INSTALL_TARGET")
OFFLINE = INSTALLER == "uv-offline"
TIMEOUT = 900  # seconds: pipx on Windows resolves and installs the scientific stack


def _unavailable(reason: str) -> None:
    """Skip in the offline suite; fail in the pipx (CI) mode, where it must work."""
    if OFFLINE:
        pytest.skip(reason)
    pytest.fail(reason)


def _run(
    command: Sequence[str | Path], *, cwd: Path, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(part) for part in command],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=TIMEOUT,
        check=False,
        # pipx refuses a home that other accounts can change (umask 002 makes the folders
        # it creates group-writable)
        preexec_fn=_private_umask if os.name == "posix" else None,
    )


def _private_umask() -> None:
    os.umask(0o022)


def _clean_env(home: Path) -> dict[str, str]:
    """The environment without this checkout's virtualenv, with a private cache."""
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "PYTHONPATH")}
    env["OPENTELESCOPE_CACHE"] = str(home / "cache")
    return env


@pytest.fixture(scope="module")
def wheel(tmp_path_factory: pytest.TempPathFactory) -> Path:
    uv = shutil.which("uv")
    if uv is None:
        _unavailable("uv is not installed")
    out = tmp_path_factory.mktemp("dist")
    command = [uv, "build", "--wheel", "--out-dir", out, ROOT]
    if OFFLINE:
        command.append("--offline")
    result = _run(command, cwd=out)
    if result.returncode != 0:
        _unavailable(f"uv build failed:\n{result.stderr[-2000:]}")
    (built,) = out.glob("opentelescope-*.whl")
    return built


def test_wheel_contents(wheel: Path) -> None:
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        dist_info = next(n.split("/")[0] for n in names if n.endswith(".dist-info/METADATA"))
        metadata = archive.read(f"{dist_info}/METADATA").decode()
        entry_points = archive.read(f"{dist_info}/entry_points.txt").decode()
    assert "opentelescope/__init__.py" in names
    assert "opentelescope/providers/__init__.py" in names
    assert "opentelescope/py.typed" in names  # type hints reach the package's users
    assert not [n for n in names if n.startswith(("tests/", "docs/", "scripts/"))]
    assert "Name: opentelescope" in metadata
    assert f"Version: {opentelescope.__version__}" in metadata
    assert "Requires-Python: >=3.11" in metadata
    assert "License-Expression: BSD-3-Clause" in metadata
    assert "opentelescope = opentelescope.cli:app" in entry_points


def _pipx() -> list[str]:
    """The pipx command: installed, else run through ``uvx`` (a developer machine)."""
    pipx = shutil.which("pipx")
    if pipx is not None:
        return [pipx]
    uvx = shutil.which("uvx")
    if uvx is not None:
        return [uvx, "pipx"]
    pytest.fail("pipx is not installed (nor uvx to run it)")


def test_sdist_contents(tmp_path: Path) -> None:
    uv = shutil.which("uv")
    if uv is None:
        _unavailable("uv is not installed")
    command = [uv, "build", "--sdist", "--out-dir", tmp_path, ROOT]
    if OFFLINE:
        command.append("--offline")
    result = _run(command, cwd=tmp_path)
    if result.returncode != 0:
        _unavailable(f"uv build failed:\n{result.stderr[-2000:]}")
    (sdist,) = tmp_path.glob("opentelescope-*.tar.gz")
    with tarfile.open(sdist) as archive:
        top = {name.split("/", 2)[1] for name in archive.getnames() if name.count("/") >= 1}
    assert top <= {
        "src",
        "tests",
        "API.md",
        "CHANGELOG.md",
        "README.md",
        "LICENSE",
        "pyproject.toml",
        "PKG-INFO",
        ".gitignore",  # always added by hatchling
    }, top
    assert {"src", "tests", "README.md", "LICENSE"} <= top


@pytest.fixture(scope="module")
def roman_command(wheel: Path, tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, Path]:
    """Install into a clean tool directory; ``(path of the opentelescope command, home)``."""
    home = tmp_path_factory.mktemp("install")
    bin_dir = home / "bin"
    env = _clean_env(home)
    target = TARGET or str(wheel)
    if INSTALLER == "pipx":
        pipx = _pipx()
        env.update(PIPX_HOME=str(home / "pipx"), PIPX_BIN_DIR=str(bin_dir))
        env["PIPX_MAN_DIR"] = str(home / "man")
        command = [*pipx, "install", "--python", sys.executable, target]
    elif INSTALLER == "uv-offline":
        uv = shutil.which("uv")
        if uv is None:
            pytest.skip("uv is not installed")
        env.update(UV_TOOL_DIR=str(home / "tools"), UV_TOOL_BIN_DIR=str(bin_dir))
        command = [uv, "tool", "install", "--offline", "--python", sys.executable, target]
    else:
        pytest.fail(f"unknown OPENTELESCOPE_INSTALL_TEST {INSTALLER!r}: use uv-offline or pipx")
    result = _run(command, cwd=home, env=env)
    if result.returncode != 0:
        _unavailable(f"{INSTALLER} install failed:\n{result.stdout[-1000:]}{result.stderr[-2000:]}")
    executable = bin_dir / ("opentelescope.exe" if os.name == "nt" else "opentelescope")
    assert executable.is_file(), f"{executable} not created; bin: {list(bin_dir.iterdir())}"
    return executable, home


def test_help_exits_zero(roman_command: tuple[Path, Path]) -> None:
    executable, home = roman_command
    result = _run([executable, "--help"], cwd=home, env=_clean_env(home))
    assert result.returncode == 0, result.stderr
    for command in ("search", "download", "info", "preview", "to-fits", "missions"):
        assert command in result.stdout


def test_version_is_the_installed_one(roman_command: tuple[Path, Path]) -> None:
    executable, home = roman_command
    result = _run([executable, "--version"], cwd=home, env=_clean_env(home))
    assert result.returncode == 0, result.stderr
    expected = TARGET.split("==")[-1] if TARGET and "==" in TARGET else opentelescope.__version__
    assert result.stdout.strip() == f"opentelescope {expected}"


def test_installed_command_lists_the_missions(roman_command: tuple[Path, Path]) -> None:
    """A command that imports the providers (astroquery, astropy) without network."""
    executable, home = roman_command
    result = _run([executable, "missions"], cwd=home, env=_clean_env(home))
    assert result.returncode == 0, result.stderr
    for mission in ("roman", "jwst", "hst"):
        assert mission in result.stdout
