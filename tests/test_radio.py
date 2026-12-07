import pytest

from ridgehop import radio

# Official Meshtastic preset table (docs/about/overview/radio-settings.mdx): link budget with 22 dBm TX, 0 dBi antennas.
OFFICIAL_LINK_BUDGET_DB = {
    "SHORT_TURBO": 140,
    "SHORT_FAST": 143,
    "SHORT_SLOW": 145.5,
    "MEDIUM_TURBO": 145,
    "MEDIUM_FAST": 148,
    "MEDIUM_SLOW": 150.5,
    "LONG_TURBO": 150,
    "LONG_FAST": 153,
    "LONG_MODERATE": 156,
}


@pytest.mark.parametrize("modem,budget", OFFICIAL_LINK_BUDGET_DB.items())
def test_sensitivity_reproduces_official_meshtastic_table(modem, budget):
    r = radio.resolve(f"meshtastic/US/{modem}")
    assert r["sensitivity_dbm"] == pytest.approx(22 - budget, abs=0.5)


def test_firmware_regions_and_modems():
    d = radio.data()["meshtastic"]
    assert {"US", "EU_868", "ANZ", "EU_433", "CN", "JP", "IN", "BR_902", "LORA_24"} <= set(d["regions"])
    assert {"LONG_FAST", "LONG_SLOW", "LONG_MODERATE", "MEDIUM_FAST", "SHORT_FAST", "SHORT_TURBO"} <= set(
        d["modem_presets"]
    )
    for name, region in d["regions"].items():
        assert region["freq_start_mhz"] < region["freq_end_mhz"], name
        assert 0 < region["power_limit_dbm"] <= 36, name


def test_default_tx_power_is_capped_by_region_and_radio():
    assert radio.resolve("meshtastic/US/LONG_FAST")["tx_power_dbm"] == 22  # region 30, SX126x 22
    assert radio.resolve("meshtastic/JP/LONG_FAST")["tx_power_dbm"] == 13  # region 13


def test_band_centre_and_wide_lora():
    us = radio.resolve("meshtastic/US/LONG_FAST")
    assert us["frequency_mhz"] == pytest.approx(915.0)
    assert radio.resolve("meshtastic/LORA_24/LONG_FAST")["bandwidth_khz"] == 812.5


def test_overrides_win_over_preset():
    r = radio.resolve(
        "meshtastic/ANZ/LONG_FAST", freq_mhz=920.0, tx_power_dbm=17, antenna_gain_a_dbi=5, antenna_gain_b_dbi=0
    )
    assert (r["frequency_mhz"], r["tx_power_dbm"], r["antenna_gain_a_dbi"], r["antenna_gain_b_dbi"]) == (
        920.0,
        17,
        5,
        0,
    )
    assert r["warnings"] == []


def test_warnings_for_illegal_settings():
    r = radio.resolve("meshtastic/EU_868/LONG_FAST", tx_power_dbm=30, freq_mhz=915)
    assert any("region limit" in w for w in r["warnings"])
    assert any("outside the region band" in w for w in r["warnings"])


def test_case_insensitive_and_default():
    assert radio.resolve("Meshtastic/anz/long_fast")["frequency_mhz"] == pytest.approx(921.5)
    assert radio.resolve()["preset"] == radio.DEFAULT_PRESET


def test_lorawan_and_meshcore():
    dr2 = radio.resolve("lorawan/AU915/DR2")
    assert (dr2["spreading_factor"], dr2["bandwidth_khz"]) == (10, 125)
    assert dr2["tx_power_dbm"] + dr2["antenna_gain_a_dbi"] <= 30
    mc = radio.resolve("meshcore/firmware_default")
    assert (mc["spreading_factor"], mc["bandwidth_khz"], mc["tx_power_dbm"]) == (10, 250, 20)


@pytest.mark.parametrize("bad", ["meshtastic/XX/LONG_FAST", "meshtastic/US/VERY_LONG_SLOW", "foo", "lorawan/AU915"])
def test_unknown_preset(bad):
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve(bad)


def test_lorawan_us915_presets():
    # RP002-1.0.4 uplink table ([TTS-US915] in presets.yaml): DR0-DR3 on the 125 kHz channels, DR4 on the 500 kHz
    # channel. DR5/DR6 are LR-FHSS and DR8-DR13 are downlink-only, so they are not uplink presets.
    drs = [radio.resolve(f"lorawan/US915/DR{i}") for i in range(5)]
    assert [(r["spreading_factor"], r["bandwidth_khz"]) for r in drs] == [
        (10, 125),
        (9, 125),
        (8, 125),
        (7, 125),
        (8, 500),
    ]
    # Centre of the FSB2 uplinks TTN uses (903.9-905.3 MHz); the 500 kHz channel sits at the same 904.6 MHz.
    assert all(r["frequency_mhz"] == pytest.approx(904.6) for r in drs)
    # Conducted power / EIRP: 22 dBm radio plus 2 dBi antenna stays under the 30 dBm EIRP limit.
    assert all(r["tx_power_dbm"] + r["antenna_gain_a_dbi"] <= 30 for r in drs)
    assert all(r["warnings"] == [] for r in drs)
    assert any("EIRP exceeds" in w for w in radio.resolve("lorawan/US915/DR0", antenna_gain_a_dbi=10)["warnings"])


@pytest.mark.parametrize("bad", ["lorawan/US915/DR5", "lorawan/US915/DR8"])
def test_lorawan_us915_lists_uplink_data_rates_only(bad):
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve(bad)


def test_every_listed_preset_resolves():
    for name in radio.preset_names():
        r = radio.resolve(name)
        assert -150 < r["sensitivity_dbm"] < -100, name
