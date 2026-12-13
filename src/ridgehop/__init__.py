"""ridgehop: will your LoRa link reach? Terrain-aware link planning (ITM + Copernicus GLO-30).

The stable library API is ``check_link``, ``check_profile``, ``suggest_repeater``, ``coverage_map`` and ``check_mesh``.
Their names don't reuse a submodule's name, so ``from ridgehop import coverage, mesh`` still gives you the modules.
"""

from importlib.metadata import version

from ridgehop._api import check_link, check_mesh, check_profile, coverage_map, suggest_repeater

__version__ = version("ridgehop")
__all__ = ["__version__", "check_link", "check_mesh", "check_profile", "coverage_map", "suggest_repeater"]
