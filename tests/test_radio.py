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


@pytest.mark.parametrize("country,region", [("CL", "ANZ"), ("BR", "BR_902"), ("DE", "EU_868"), ("AR", "ANZ")])
def test_meshtastic_country_alias(country, region):
    # Meshtastic's region-by-country table ([MT-DOCS-COUNTRY] in presets.yaml): an ISO 3166-1 alpha-2 code works in
    # place of the region, and the result names the real region.
    r = radio.resolve(f"meshtastic/{country}/LONG_FAST")
    real = radio.resolve(f"meshtastic/{region}/LONG_FAST")
    assert r == real
    assert r["preset"] == f"meshtastic/{region}/LONG_FAST"
    assert radio.resolve(f"meshtastic/{country.lower()}/long_fast")["preset"] == f"meshtastic/{region}/LONG_FAST"
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve(f"meshtastic/{country}/NOT_A_MODEM")


def test_meshtastic_country_aliases_point_at_regions():
    d = radio.data()["meshtastic"]
    aliases = d["country_aliases"]
    assert all(len(code) == 2 and code.isupper() for code in aliases)
    assert set(aliases.values()) <= set(d["regions"])
    # A country code that is also a region name (US, JP, TW...) means that same region, so no alias hides a region.
    assert all(region == code for code, region in aliases.items() if code in d["regions"])
    # Aliases are not preset names of their own.
    assert not any(n.split("/")[1] in set(aliases) - set(d["regions"]) for n in radio.preset_names())


@pytest.mark.parametrize("bad", ["meshtastic/XX/LONG_FAST", "meshtastic/US/VERY_LONG_SLOW", "foo", "lorawan/AU915"])
def test_unknown_preset(bad):
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve(bad)


@pytest.mark.parametrize("sf", [5, 13])
def test_sensitivity_rejects_unsupported_spreading_factor(sf):
    with pytest.raises(ValueError, match="unsupported spreading factor"):
        radio.sensitivity_dbm(sf, 125)


@pytest.mark.parametrize("freq", [10, 30000])
def test_frequency_outside_itm_range_is_rejected(freq):
    with pytest.raises(ValueError, match="between 20 and 20000"):
        radio.resolve(freq_mhz=freq)


@pytest.mark.parametrize("freq", [20, 20000])
def test_frequency_range_is_inclusive(freq):
    # The edges are accepted; with the default US preset they only add the region band warning.
    r = radio.resolve(freq_mhz=freq)
    assert r["frequency_mhz"] == freq
    assert r["warnings"] == [f"freq_mhz {freq} is outside the region band [902.0, 928.0] MHz"]


def test_unknown_preset_suggests_close_names():
    with pytest.raises(ValueError, match=r"Did you mean: meshtastic/EU_868/LONG_FAST"):
        radio.resolve("meshtastic/EU868/LONG_FAST")
    with pytest.raises(ValueError, match=r"Did you mean: .*ANZ"):
        radio.resolve("meshtastic/ANX/LONG_FAST")
    # Up to three suggestions, and nonsense keeps the examples instead.
    with pytest.raises(ValueError) as e:
        radio.resolve("meshtastic/EU868/LONG_FAST")
    suggestions = e.value.args[0].split("Did you mean: ")[1].rstrip("?").split(", ")
    assert 1 <= len(suggestions) <= 3
    with pytest.raises(ValueError, match="Examples: meshtastic/US/LONG_FAST"):
        radio.resolve("foo")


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


def test_lorawan_eu868_dr0_and_dr6():
    # RP002 EU863-870 data rate table ([TTS-EU868] in presets.yaml): DR0 is SF12/125 kHz, DR6 is SF7/250 kHz.
    dr0 = radio.resolve("lorawan/EU868/DR0")
    assert (dr0["spreading_factor"], dr0["bandwidth_khz"]) == (12, 125)
    dr6 = radio.resolve("lorawan/EU868/DR6")
    assert (dr6["spreading_factor"], dr6["bandwidth_khz"]) == (7, 250)


def test_lorawan_eu868_presets():
    drs = [radio.resolve(f"lorawan/EU868/DR{i}") for i in range(7)]
    assert [(r["spreading_factor"], r["bandwidth_khz"]) for r in drs] == [
        (12, 125),
        (11, 125),
        (10, 125),
        (9, 125),
        (8, 125),
        (7, 125),
        (7, 250),
    ]
    # 868.3 MHz: a default channel (DR0-DR5) and the channel TTN uses for DR6.
    assert all(r["frequency_mhz"] == pytest.approx(868.3) for r in drs)
    # Default max EIRP is +16 dBm, so the default TX power is 16 - 2 dBi antenna = 14 dBm (below the 22 dBm radio).
    assert radio.data()["lorawan"]["regions"]["EU868"]["max_eirp_dbm"] == 16
    assert all(r["tx_power_dbm"] == 14 and r["warnings"] == [] for r in drs)
    assert any("EIRP exceeds" in w for w in radio.resolve("lorawan/EU868/DR0", tx_power_dbm=20)["warnings"])


@pytest.mark.parametrize("bad", ["lorawan/EU868/DR7", "lorawan/EU868/DR8"])
def test_lorawan_eu868_lists_lora_data_rates_only(bad):
    # DR7 is FSK and DR8-DR11 are LR-FHSS: not LoRa presets.
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve(bad)


def test_lorawan_kr920_presets():
    # RP002-1.0.4 KR920 table ([TTS-KR920] in presets.yaml): DR0-DR5 are SF12-SF7 at 125 kHz, CR 4/5.
    drs = [radio.resolve(f"lorawan/KR920/DR{i}") for i in range(6)]
    assert [(r["spreading_factor"], r["bandwidth_khz"]) for r in drs] == [
        (12, 125),
        (11, 125),
        (10, 125),
        (9, 125),
        (8, 125),
        (7, 125),
    ]
    # Centre of the seven KR_920_923_TTN uplinks (922.1-923.3 MHz).
    assert all(r["frequency_mhz"] == pytest.approx(922.7) for r in drs)
    # 14 dBm EIRP limit, well below AU915/US915: 12 dBm conducted plus the 2 dBi stock antenna.
    assert all(r["tx_power_dbm"] == 12 and r["warnings"] == [] for r in drs)
    assert any("limit of 14 dBm" in w for w in radio.resolve("lorawan/KR920/DR0", tx_power_dbm=14)["warnings"])
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve("lorawan/KR920/DR6")


def test_lorawan_in865_presets():
    # RP002-1.0.4 IN865 data rates ([TTS-IN865] in presets.yaml): DR0-DR5 are LoRa SF12-SF7 at 125 kHz; DR7 is FSK.
    drs = [radio.resolve(f"lorawan/IN865/DR{i}") for i in range(6)]
    assert [(r["spreading_factor"], r["bandwidth_khz"]) for r in drs] == [(sf, 125) for sf in range(12, 6, -1)]
    # Centre of the eight IN_865_867 uplinks (865.0625-866.785 MHz).
    assert all(r["frequency_mhz"] == pytest.approx(865.9) for r in drs)
    # 22 dBm radio plus 2 dBi antenna stays under the 30 dBm EIRP limit; a 10 dBi antenna does not.
    assert all(r["tx_power_dbm"] + r["antenna_gain_a_dbi"] <= 30 for r in drs)
    assert all(r["warnings"] == [] for r in drs)
    assert any("EIRP exceeds" in w for w in radio.resolve("lorawan/IN865/DR0", antenna_gain_a_dbi=10)["warnings"])
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve("lorawan/IN865/DR7")


# Centre of the two RP002 default channels of each AS923 group ([TTN-FP-AS923] in presets.yaml).
AS923_GROUP_CENTRE_MHZ = {"AS923_1": 923.3, "AS923_2": 921.5, "AS923_3": 916.7, "AS923_4": 917.4}


@pytest.mark.parametrize("region,centre", AS923_GROUP_CENTRE_MHZ.items())
def test_lorawan_as923_presets(region, centre):
    # RP002-1.0.4 AS923 data rates ([TTS-AS923] in presets.yaml), the same for all four groups: DR0-DR5 are SF12-SF7
    # at 125 kHz, the data rates of the default channels.
    drs = [radio.resolve(f"lorawan/{region}/DR{i}") for i in range(6)]
    assert [(r["spreading_factor"], r["bandwidth_khz"]) for r in drs] == [(sf, 125) for sf in range(12, 6, -1)]
    assert all(r["frequency_mhz"] == pytest.approx(centre) for r in drs)
    # 16 dBm EIRP limit: 14 dBm conducted plus the 2 dBi stock antenna.
    assert radio.data()["lorawan"]["regions"][region]["max_eirp_dbm"] == 16
    assert all(r["tx_power_dbm"] == 14 and r["warnings"] == [] for r in drs)
    assert any("limit of 16 dBm" in w for w in radio.resolve(f"lorawan/{region}/DR0", tx_power_dbm=16)["warnings"])
    with pytest.raises(ValueError, match="unknown preset"):
        radio.resolve(f"lorawan/{region}/DR7")


def test_every_listed_preset_resolves():
    for name in radio.preset_names():
        r = radio.resolve(name)
        assert -150 < r["sensitivity_dbm"] < -100, name


def test_list_presets_without_filter_groups_names_by_family():
    res = radio.list_presets()
    fams = res["families"]
    assert set(fams) == {"meshtastic", "lorawan", "meshcore"}
    assert "EU_868" in fams["meshtastic"]["regions"] and "LONG_FAST" in fams["meshtastic"]["modem_presets"]
    assert fams["lorawan"]["regions"]["US915"] == ["DR0", "DR1", "DR2", "DR3", "DR4"]
    assert fams["lorawan"]["regions"]["EU868"] == [f"DR{i}" for i in range(7)]
    assert fams["meshcore"]["presets"] == ["firmware_default"]
    assert res["count"] == len(radio.preset_names())
    # names only: no radio numbers, and small enough for an agent's context
    assert "frequency_mhz" not in str(res) and len(str(res)) < 3000
    m = fams["meshtastic"]
    assert len(m["regions"]) * len(m["modem_presets"]) + 55 + 1 == res["count"]


@pytest.mark.parametrize("empty", [None, "", "   "])
def test_list_presets_empty_filter_is_no_filter(empty):
    assert radio.list_presets(empty) == radio.list_presets()


def test_list_presets_filter_returns_numbers():
    res = radio.list_presets("meshtastic/EU_868/LONG_FAST")
    assert res["count"] == 1 and res["truncated"] is False
    (p,) = res["presets"]
    assert set(p) == {"name", "frequency_mhz", "bandwidth_khz", "spreading_factor", "sensitivity_dbm"}
    r = radio.resolve("meshtastic/EU_868/LONG_FAST")
    assert p["name"] == "meshtastic/EU_868/LONG_FAST"
    assert p["frequency_mhz"] == pytest.approx(r["frequency_mhz"]) and p["spreading_factor"] == 11
    assert p["bandwidth_khz"] == 250 and p["sensitivity_dbm"] == pytest.approx(r["sensitivity_dbm"], abs=0.05)


@pytest.mark.parametrize("spelling", ["EU_868", "eu_868", " Eu_868 ", "eu-868", "eu 868"])
def test_list_presets_filter_is_a_case_insensitive_substring(spelling):
    res = radio.list_presets(spelling)
    names = [p["name"] for p in res["presets"]]
    assert names and all("/EU_868/" in n for n in names)
    assert res["count"] == len(names) == len(radio.list_presets()["families"]["meshtastic"]["modem_presets"])


def test_list_presets_filter_spans_families():
    names = [p["name"] for p in radio.list_presets("DR4")["presets"]]
    assert "lorawan/US915/DR4" in names and all(n.startswith("lorawan/") for n in names)
    assert [p["name"] for p in radio.list_presets("meshcore")["presets"]] == ["meshcore/firmware_default"]


def test_list_presets_caps_long_results():
    res = radio.list_presets("meshtastic")
    assert res["count"] == len([n for n in radio.preset_names() if n.startswith("meshtastic/")])
    assert res["truncated"] is True and len(res["presets"]) == radio.MAX_LISTED_PRESETS < res["count"]


@pytest.mark.parametrize("bad", ["no_such", "LONG_FASTER", "lorawan/XX"])
def test_list_presets_no_match(bad):
    with pytest.raises(ValueError, match="no preset"):
        radio.list_presets(bad)
