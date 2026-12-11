"""Stable Python library API for ridgehop."""

from importlib.metadata import version

from ridgehop._api import check_link, coverage, mesh, suggest_repeater

__version__ = version("ridgehop")
__all__ = ["__version__", "check_link", "coverage", "mesh", "suggest_repeater"]
