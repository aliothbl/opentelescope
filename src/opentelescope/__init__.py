"""opentelescope: search, download, open, visualize and convert telescope images from MAST.

The public API is the set of names in ``__all__`` below plus the ``__all__`` of the
public modules it lists; ``API.md`` documents it and the versioning policy (SemVer;
see ``CHANGELOG.md``). Anything else, in particular names starting with ``_``, may
change in any release.

>>> import opentelescope as ot
>>> found = ot.search("roman", program=1006, filter="F213", level="L2", limit=1)  # doctest: +SKIP
>>> paths = ot.download("roman", found)  # doctest: +SKIP
>>> ot.save_png(ot.open_image(paths[0], apply_dq=True), "preview.png")  # doctest: +SKIP

Names are imported on first use, so ``import opentelescope`` (and the ``opentelescope``
command's start-up) stays fast.
"""

from __future__ import annotations

import importlib
import logging
from typing import TYPE_CHECKING, Any

__version__ = "0.1.0.dev0"

# A library does not configure handlers: the application (e.g. the CLI) configures logging.
logging.getLogger(__name__).addHandler(logging.NullHandler())

#: Public modules, imported on first access (``opentelescope.io``...).
_MODULES = ("archive", "config", "convert", "errors", "ids", "io", "providers", "viz")
#: Public functions and classes re-exported here: name -> (module, attribute).
_EXPORTS: dict[str, tuple[str, str]] = {
    "search": ("providers", "search"),
    "download": ("providers", "download"),
    "missions": ("providers", "missions"),
    "open_image": ("io", "open_image"),
    "preview": ("viz", "preview"),
    "save_png": ("viz", "save_png"),
    "to_fits": ("convert", "to_fits"),
    "Settings": ("config", "Settings"),
}

# Literal, for linters and IDEs; tests/test_public_api.py checks it against the two above.
__all__ = [
    "Settings",
    "__version__",
    "archive",
    "config",
    "convert",
    "download",
    "errors",
    "ids",
    "io",
    "missions",
    "open_image",
    "preview",
    "providers",
    "save_png",
    "search",
    "to_fits",
    "viz",
]

if TYPE_CHECKING:  # what static type checkers and IDEs see
    from . import archive, config, convert, errors, ids, io, providers, viz
    from .config import Settings
    from .convert import to_fits
    from .io import open_image
    from .providers import download, missions, search
    from .viz import preview, save_png


def __getattr__(name: str) -> Any:
    if name in _MODULES:
        return importlib.import_module(f".{name}", __name__)
    if name in _EXPORTS:
        module, attribute = _EXPORTS[name]
        value = getattr(importlib.import_module(f".{module}", __name__), attribute)
        globals()[name] = value  # later lookups skip __getattr__
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
