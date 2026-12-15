"""Radio presets: turn a preset name plus explicit overrides into the numbers a link check needs."""

import difflib
import functools
import math
from importlib.resources import files

import yaml

DEFAULT_PRESET = "meshtastic/US/LONG_FAST"
MAX_LISTED_PRESETS = 100


@functools.cache
def data() -> dict:
    return yaml.safe_load(files("ridgehop").joinpath("presets.yaml").read_text(encoding="utf-8"))


def noise_floor_dbm(bw_khz: float, noise_figure_db: float | None = None) -> float:
    """Thermal noise floor plus receiver noise figure: -174 + 10·log10(BW) + NF (see presets.yaml [SENS])."""
    nf = data()["defaults"]["noise_figure_db"] if noise_figure_db is None else noise_figure_db
    return -174 + 10 * math.log10(bw_khz * 1000) + nf


def sensitivity_dbm(sf: int, bw_khz: float) -> float:
    """LoRa receiver sensitivity: -174 + 10·log10(BW) + NF + SNR limit (see presets.yaml [SENS])."""
    snr = data()["snr_limit_db"].get(sf)
    if snr is None:
        raise ValueError(f"unsupported spreading factor {sf}")
    return noise_floor_dbm(bw_khz) + snr


def preset_names() -> list[str]:
    d = data()
    names = [f"meshtastic/{r}/{m}" for r in d["meshtastic"]["regions"] for m in d["meshtastic"]["modem_presets"]]
    names += [f"lorawan/{r}/{dr}" for r, v in d["lorawan"]["regions"].items() for dr in v["data_rates"]]
    names += [f"meshcore/{n}" for n in d["meshcore"]]
    return names


def list_presets(filter: str | None = None) -> dict:
    """Without a filter: preset names grouped by family, names only. With one: the presets whose name contains it
    (case-insensitive; "-" and " " match "_"), with frequency, bandwidth, spreading factor and sensitivity."""
    query = (filter or "").strip().lower().replace("-", "_").replace(" ", "_")
    if not query:
        d = data()
        return {
            "families": {
                "meshtastic": {
                    "name_format": "meshtastic/<region>/<modem_preset>",
                    "regions": list(d["meshtastic"]["regions"]),
                    "modem_presets": list(d["meshtastic"]["modem_presets"]),
                },
                "lorawan": {
                    "name_format": "lorawan/<region>/<data_rate>",
                    "regions": {r: list(v["data_rates"]) for r, v in d["lorawan"]["regions"].items()},
                },
                "meshcore": {"name_format": "meshcore/<preset>", "presets": list(d["meshcore"])},
            },
            "count": len(preset_names()),
        }
    names = [n for n in preset_names() if query in n.lower()]
    if not names:
        raise ValueError(
            f"no preset name contains '{(filter or '').strip()}'; call without a filter to list the families"
        )
    presets = []
    for name in names[:MAX_LISTED_PRESETS]:
        r = resolve(name)
        presets.append(
            {
                "name": name,
                "frequency_mhz": round(r["frequency_mhz"], 4),
                "bandwidth_khz": r["bandwidth_khz"],
                "spreading_factor": r["spreading_factor"],
                "sensitivity_dbm": round(r["sensitivity_dbm"], 1),
            }
        )
    return {"presets": presets, "count": len(names), "truncated": len(names) > MAX_LISTED_PRESETS}


def _base(preset: str) -> dict:
    d = data()
    dflt = d["defaults"]
    parts = preset.strip().split("/")
    kind = parts[0].lower()
    try:
        if kind == "meshtastic" and len(parts) == 3:
            region_name, modem_name = parts[1].upper(), parts[2].upper()
            canonical = {}
            if region_name not in d["meshtastic"]["regions"]:  # a country code, e.g. CL -> ANZ
                region_name = d["meshtastic"]["country_aliases"][region_name]
                canonical = {"preset": f"meshtastic/{region_name}/{modem_name}"}
            region = d["meshtastic"]["regions"][region_name]
            modem = d["meshtastic"]["modem_presets"][modem_name]
            wide = region.get("wide_lora", False)
            bw = modem.get("bw_wide_khz", modem["bw_khz"]) if wide else modem["bw_khz"]
            return {
                **canonical,
                "frequency_mhz": (region["freq_start_mhz"] + region["freq_end_mhz"]) / 2,
                "sf": modem["sf"],
                "bw_khz": bw,
                "tx_power_dbm": min(region["power_limit_dbm"], dflt["radio_max_power_dbm"]),
                "max_power_dbm": region["power_limit_dbm"],
                "band_mhz": [region["freq_start_mhz"], region["freq_end_mhz"]],
            }
        if kind == "lorawan" and len(parts) == 3:
            region = d["lorawan"]["regions"][parts[1].upper()]
            dr = region["data_rates"][parts[2].upper()]
            return {
                "frequency_mhz": region["frequency_mhz"],
                "sf": dr["sf"],
                "bw_khz": dr["bw_khz"],
                "tx_power_dbm": min(dflt["radio_max_power_dbm"], region["max_eirp_dbm"] - dflt["antenna_gain_dbi"]),
                "max_eirp_dbm": region["max_eirp_dbm"],
            }
        if kind == "meshcore" and len(parts) == 2:
            p = d["meshcore"][parts[1].lower()]
            return {k: p[k] for k in ("frequency_mhz", "sf", "bw_khz", "tx_power_dbm")}
    except KeyError:
        pass
    msg = f"unknown preset '{preset}'."
    names = preset_names()
    by_upper = {n.upper(): n for n in names}
    matches = difflib.get_close_matches(preset.strip().upper(), list(by_upper), n=3)
    if matches:
        msg += f" Did you mean: {', '.join(by_upper[m] for m in matches)}?"
    else:
        msg += (
            " Examples: meshtastic/US/LONG_FAST, meshtastic/EU_868/MEDIUM_FAST, "
            "lorawan/AU915/DR2, meshcore/firmware_default"
        )
    raise ValueError(msg)


def resolve(
    preset: str | None = None,
    *,
    freq_mhz: float | None = None,
    tx_power_dbm: float | None = None,
    antenna_gain_a_dbi: float | None = None,
    antenna_gain_b_dbi: float | None = None,
    sensitivity_dbm_override: float | None = None,
    cable_loss_db: float | None = None,
) -> dict:
    """Preset values, with any explicit argument taking precedence."""
    name = preset or DEFAULT_PRESET
    base = _base(name)
    dflt = data()["defaults"]
    r = {
        "preset": base.get("preset", name),
        "frequency_mhz": base["frequency_mhz"] if freq_mhz is None else freq_mhz,
        "spreading_factor": base["sf"],
        "bandwidth_khz": base["bw_khz"],
        "tx_power_dbm": base["tx_power_dbm"] if tx_power_dbm is None else tx_power_dbm,
        "antenna_gain_a_dbi": dflt["antenna_gain_dbi"] if antenna_gain_a_dbi is None else antenna_gain_a_dbi,
        "antenna_gain_b_dbi": dflt["antenna_gain_dbi"] if antenna_gain_b_dbi is None else antenna_gain_b_dbi,
        "cable_loss_db": dflt["cable_loss_db"] if cable_loss_db is None else cable_loss_db,
        "sensitivity_dbm": sensitivity_dbm(base["sf"], base["bw_khz"])
        if sensitivity_dbm_override is None
        else sensitivity_dbm_override,
        "warnings": [],
    }
    if not 20 <= r["frequency_mhz"] <= 20000:
        raise ValueError("freq_mhz must be between 20 and 20000 (ITM validity range)")
    if "max_power_dbm" in base and r["tx_power_dbm"] > base["max_power_dbm"]:
        r["warnings"].append(
            f"tx_power_dbm {r['tx_power_dbm']} exceeds the region limit of {base['max_power_dbm']} dBm"
        )
    if "max_eirp_dbm" in base and r["tx_power_dbm"] + r["antenna_gain_a_dbi"] > base["max_eirp_dbm"]:
        r["warnings"].append(f"EIRP exceeds the region limit of {base['max_eirp_dbm']} dBm")
    if "band_mhz" in base and not base["band_mhz"][0] <= r["frequency_mhz"] <= base["band_mhz"][1]:
        r["warnings"].append(f"freq_mhz {r['frequency_mhz']} is outside the region band {base['band_mhz']} MHz")
    return r
