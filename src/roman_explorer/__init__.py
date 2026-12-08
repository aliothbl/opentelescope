"""roman-explorer: search, download, open, visualize and convert Roman WFI images."""

import logging

__version__ = "0.1.0.dev0"

# A library does not configure handlers: the application (e.g. the CLI) configures logging.
logging.getLogger(__name__).addHandler(logging.NullHandler())

__all__ = ["__version__"]
