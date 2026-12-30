"""Pérdida de trayecto Longley-Rice (ITM) punto a punto.

Usa el port en Python de itmlogic (MIT) con las mismas convenciones que
point_to_point_ITM() de SPLAT! 1.4.2, que es lo que corre el Site Planner de
Meshtastic: refractividad escalada por la elevación media del perfil,
mdvar=12 y avar(tiempo, 0, situación). Ver docs/decisions.md.
"""

import importlib
import math
import os
from typing import Protocol, TypedDict, cast

import numpy as np
from itmlogic.misc.qerfi import qerfi
from itmlogic.preparatory_subroutines.qlrpfl import qlrpfl
from itmlogic.statistics.avar import avar


class _NativeItm(Protocol):
    def path_loss(
        self,
        elev_m: bytes | list[float],
        step_m: float,
        h_tx_m: float,
        h_rx_m: float,
        f_mhz: float,
        *,
        time: float = ...,
        situation: float = ...,
        n0: float = ...,
        eps: float = ...,
        sgm: float = ...,
        climate: int = ...,
        vertical: bool = ...,
    ) -> dict: ...

    def path_loss_radial(
        self,
        elev_m: bytes | list[float],
        step_m: float,
        h_tx_m: float,
        h_rx_m: float,
        f_mhz: float,
        *,
        time: float = ...,
        situation: float = ...,
        n0: float = ...,
        eps: float = ...,
        sgm: float = ...,
        climate: int = ...,
        vertical: bool = ...,
    ) -> list[float]: ...


_native_mod: _NativeItm | None
try:
    _native_mod = cast(_NativeItm, importlib.import_module("ridgehop_native"))
except ImportError:
    _native_mod = None


def _active_native() -> _NativeItm | None:
    if _native_mod is not None and os.environ.get("RIDGEHOP_NATIVE") != "0":
        return _native_mod
    return None


def native_available() -> bool:
    """True when the optional ``ridgehop_native`` Rust accelerator is importable and enabled."""
    return _active_native() is not None


def _native_elev(elev_m) -> bytes | list[float]:
    if isinstance(elev_m, np.ndarray):
        return np.ascontiguousarray(elev_m, dtype=np.float64).tobytes()
    return [float(z) for z in elev_m]


class ItmDefaults(TypedDict):
    eps: float
    sgm: float
    n0: float
    climate: int
    vertical: bool
    time: float
    situation: float


# Defaults del Site Planner de Meshtastic (parameters.md).
DEFAULTS: ItmDefaults = {
    "eps": 15.0,  # permitividad relativa del suelo
    "sgm": 0.005,  # conductividad del suelo, S/m
    "n0": 301.0,  # refractividad de superficie, N-units
    "climate": 5,  # continental templado
    "vertical": True,
    "time": 0.9,  # fracción de tiempo
    "situation": 0.5,  # fracción de situaciones
}


def path_loss(
    elev_m,
    step_m: float,
    h_tx_m: float,
    h_rx_m: float,
    f_mhz: float,
    *,
    time: float = DEFAULTS["time"],
    situation: float = DEFAULTS["situation"],
    n0: float = DEFAULTS["n0"],
    eps: float = DEFAULTS["eps"],
    sgm: float = DEFAULTS["sgm"],
    climate: int = DEFAULTS["climate"],
    vertical: bool = DEFAULTS["vertical"],
) -> dict:
    """Pérdida básica de transmisión (dB) sobre un perfil equiespaciado A→B."""
    if (native := _active_native()) is not None:
        return native.path_loss(
            _native_elev(elev_m),
            float(step_m),
            float(h_tx_m),
            float(h_rx_m),
            float(f_mhz),
            time=time,
            situation=situation,
            n0=n0,
            eps=eps,
            sgm=sgm,
            climate=climate,
            vertical=vertical,
        )
    elev = [float(z) for z in elev_m]
    n = len(elev) - 1
    if n < 2:
        raise ValueError("the profile needs at least 3 points")
    if not 20 <= f_mhz <= 20000:
        raise ValueError("ITM is valid between 20 MHz and 20 GHz")
    pfl = [n, float(step_m)] + elev  # itmlogic indexa con pfl[0]: debe ser int

    # Elevación media del perfil, mismo rango de índices que SPLAT!.
    ja = int(3.0 + 0.1 * n)
    jb = n - ja + 6
    zsys = sum(pfl[ja - 1 : jb]) / (jb - ja + 1)

    wn = f_mhz / 47.7
    ens = n0 * math.exp(-zsys / 9460.0) if zsys != 0 else n0
    zq = complex(eps, 376.62 * sgm / wn)
    zgnd = np.sqrt(zq - 1)
    if vertical:
        zgnd = zgnd / zq

    prop = {
        "hg": [float(h_tx_m), float(h_rx_m)],
        "fmhz": f_mhz,
        "wn": wn,
        "ens": ens,
        "gme": 157e-9 * (1 - 0.04665 * math.exp(ens / 179.3)),
        "zgnd": zgnd,
        "pfl": pfl,
        "kwx": 0,
        "klim": climate,
        "klimx": climate,
        "mdvarx": 12,
        "lvar": 5,
        "mdp": -1,
    }
    prop = qlrpfl(prop)
    free_space = 8.685890 * math.log(2 * wn * prop["dist"])
    zt, zc = qerfi([time, situation])
    variability, prop = avar(zt, 0, zc, prop)

    q = prop["dist"] - prop["dla"]
    if q < 0:
        mode = "line of sight"
    else:
        mode = "single horizon" if int(q) == 0 else "double horizon"
        diffraction = prop["dist"] <= prop["dlsa"] or prop["dist"] <= prop.get("dx", math.inf)
        mode += ", diffraction dominant" if diffraction else ", troposcatter dominant"

    return {
        "loss_db": float(free_space + variability),
        "free_space_db": float(free_space),
        "mode": mode,
        "warning": int(prop["kwx"]),
    }


def path_loss_radial(
    elev_m,
    step_m: float,
    h_tx_m: float,
    h_rx_m: float,
    f_mhz: float,
    *,
    time: float = DEFAULTS["time"],
    situation: float = DEFAULTS["situation"],
    n0: float = DEFAULTS["n0"],
    eps: float = DEFAULTS["eps"],
    sgm: float = DEFAULTS["sgm"],
    climate: int = DEFAULTS["climate"],
    vertical: bool = DEFAULTS["vertical"],
) -> list[float]:
    """Basic transmission loss (dB) at every point along a growing radial profile."""
    if (native := _active_native()) is not None:
        return native.path_loss_radial(
            _native_elev(elev_m),
            float(step_m),
            float(h_tx_m),
            float(h_rx_m),
            float(f_mhz),
            time=time,
            situation=situation,
            n0=n0,
            eps=eps,
            sgm=sgm,
            climate=climate,
            vertical=vertical,
        )
    elev = [float(z) for z in elev_m]
    points = len(elev) - 1
    if points < 2:
        raise ValueError("the profile needs at least 3 points")
    if not 20 <= f_mhz <= 20000:
        raise ValueError("ITM is valid between 20 MHz and 20 GHz")
    out = [0.0] * points
    for k in range(1, points):
        out[k] = path_loss(
            elev[: k + 2],
            step_m,
            h_tx_m,
            h_rx_m,
            f_mhz,
            time=time,
            situation=situation,
            n0=n0,
            eps=eps,
            sgm=sgm,
            climate=climate,
            vertical=vertical,
        )["loss_db"]
    out[0] = out[1]
    return out
