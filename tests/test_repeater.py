import numpy as np
import pytest

from ridgehop import link, repeater, terrain

PROVIDENCIA = (-33.4261, -70.6106)
LO_BARNECHEA = (-33.3497, -70.5178)
ANZ = "meshtastic/ANZ/LONG_FAST"


def test_projection_round_trip():
    lat, lon = repeater._to_latlon(*repeater._to_xy(-33.40, -70.55, -33.43, -70.61), -33.43, -70.61)
    assert (float(lat), float(lon)) == pytest.approx((-33.40, -70.55), abs=1e-9)


def test_distance_to_segment():
    d = repeater._distance_to_segment(np.array([5.0, -3.0, 14.0]), np.array([2.0, 0.0, 0.0]), 10.0, 0.0)
    assert d == pytest.approx([2.0, 3.0, 4.0])


@pytest.mark.network
def test_finds_viable_repeater_providencia_lo_barnechea():
    r = repeater.suggest_repeater(PROVIDENCIA, LO_BARNECHEA, ANZ)
    assert r["direct_link"]["verdict"] == "unreachable"
    best = r["candidates"][0]
    assert best["verdict"] == "reachable"
    assert best["hop_a_to_repeater"]["line_of_sight"] and best["hop_repeater_to_b"]["line_of_sight"]
    assert best["min_margin_db"] == pytest.approx(
        min(best["hop_a_to_repeater"]["margin_db"], best["hop_repeater_to_b"]["margin_db"])
    )
    margins = [c["min_margin_db"] for c in r["candidates"]]
    assert margins == sorted(margins, reverse=True)
    assert "Best repeater" in r["summary"]


@pytest.mark.network
def test_candidates_stay_within_search_radius():
    r = repeater.suggest_repeater(PROVIDENCIA, LO_BARNECHEA, ANZ, search_radius_km=1.0, max_results=20)
    bx, by = repeater._to_xy(*LO_BARNECHEA, *PROVIDENCIA)
    for c in r["candidates"]:
        x, y = repeater._to_xy(c["lat"], c["lon"], *PROVIDENCIA)
        # +1 grid cell of slack for the summit refinement step
        assert repeater._distance_to_segment(x, y, bx, by) <= 1000 + 2 * 1000 * 2 / repeater.GRID_POINTS + 200


@pytest.mark.network
def test_best_site_matches_link_check():
    r = repeater.suggest_repeater(PROVIDENCIA, LO_BARNECHEA, ANZ, max_results=1)
    s = r["candidates"][0]
    hop = link.link_check(PROVIDENCIA, (s["lat"], s["lon"]), ANZ, height_a_m=2, height_b_m=5)
    assert hop["margin_db"] == pytest.approx(s["hop_a_to_repeater"]["margin_db"], abs=0.01)
    assert terrain.elevation(s["lat"], s["lon"])[0] == pytest.approx(s["elevation_m"])


def test_rejects_bad_radius():
    with pytest.raises(ValueError):
        repeater.suggest_repeater(PROVIDENCIA, LO_BARNECHEA, ANZ, search_radius_km=0.1)


# --- relay chains (#18) ---

NAN = float("nan")


def test_widest_path_prefers_strongest_weakest_hop():
    w = np.array(
        [
            [NAN, NAN, 30, 5],
            [NAN, NAN, 12, 40],
            [30, 12, NAN, NAN],
            [5, 40, NAN, NAN],
        ]
    )
    one, two, three = repeater._widest_path(w, 0, 1, 3)
    assert one is None  # no direct edge
    assert two == (12, [0, 2, 1])  # min(30, 12) beats min(5, 40)
    assert three is None  # 2 and 3 aren't connected, and paths never revisit a node


def test_widest_path_never_revisits_nodes():
    w = np.array([[NAN, NAN, 50], [NAN, NAN, 50], [50, 50, NAN]])
    results = repeater._widest_path(w, 0, 1, 4)
    assert results[1] == (50, [0, 2, 1])
    assert results[2] is None and results[3] is None


def test_pick_chain_uses_fewest_repeaters_that_close_the_link():
    options = [None, (3.0, [0, 2, 1]), (11.0, [0, 2, 3, 1]), (25.0, [0, 2, 3, 4, 1])]
    assert repeater._pick_chain(options) == (11.0, [0, 2, 3, 1])
    assert repeater._pick_chain([None, (-4.0, [0, 2, 1]), (2.0, [0, 3, 2, 1])]) == (2.0, [0, 3, 2, 1])
    assert repeater._pick_chain([(-9.0, [0, 2, 1]), (-3.0, [0, 3, 2, 1])]) == (-3.0, [0, 3, 2, 1])
    assert repeater._pick_chain([None, None]) is None


def test_chain_on_synthetic_terrain(monkeypatch):
    """Flat ground and a radio whose margin falls 2 dB/km: 10 km hops are reachable, 20 km ones are not."""
    a, b = (0.0, 0.0), (0.0, 0.3594)  # ~40 km due east
    sites = [(0.0, b[1] * f, 100.0) for f in (0.25, 0.5, 0.75)]
    monkeypatch.setattr(repeater, "_high_points", lambda *args, **kw: sites)
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.zeros(np.shape(lats)))
    monkeypatch.setattr(
        link,
        "evaluate",
        lambda prof, r, ha, hb: {
            "margin_db": 30 - 2 * prof["distance_m"] / 1000,
            "verdict": link.verdict(30 - 2 * prof["distance_m"] / 1000),
            "line_of_sight": True,
        },
    )
    c = repeater._chain(a, b, {}, 5000, 2, 2, 5, max_repeaters=3)
    assert [round(s["lon"], 4) for s in c["repeaters"]] == [round(s[1], 4) for s in sites]
    assert len(c["hops"]) == 4 and c["verdict"] == "reachable"
    assert c["min_margin_db"] == pytest.approx(min(h["margin_db"] for h in c["hops"]))

    c2 = repeater._chain(a, b, {}, 5000, 2, 2, 5, max_repeaters=2)
    assert len(c2["repeaters"]) <= 2 and c2["verdict"] == "unreachable"  # best effort, flagged honestly


def test_rejects_bad_max_repeaters():
    with pytest.raises(ValueError):
        repeater.suggest_repeater(PROVIDENCIA, LO_BARNECHEA, ANZ, max_repeaters=5)


def test_rejects_empty_candidates_before_terrain(monkeypatch):
    monkeypatch.setattr(terrain, "profile", lambda *a, **k: pytest.fail("no terrain"))
    with pytest.raises(ValueError, match="candidates must not be empty"):
        repeater.suggest_repeater((0, 0), (0, 0.1), candidates=[])


def test_grid_visibility_prefers_exposed_peak_over_shadowed_cell():
    z = np.full((15, 15), 100.0)
    z[10, 10] = 150.0  # exposed peak
    z[3, 3] = 160.0  # wall blocking (4, 4) from one side
    z[4, 4] = 150.0  # same height as peak, but shadowed by (3, 3)
    z[0, 0] = 150.0  # corner cell with unsampled outward rays
    vis = repeater._grid_visibility(z, reach=4)
    assert vis[10, 10] == pytest.approx(1.0)
    assert vis[4, 4] < vis[10, 10]
    assert vis[0, 0] < vis[10, 10]  # unsampled directions do not count as clear


def test_high_points_only_queries_corridor_cells(monkeypatch):
    queried = []

    def fake_elev(lats, lons):
        queried.append(len(lats))
        return np.zeros(len(lats))

    monkeypatch.setattr(terrain, "elevation", fake_elev)
    repeater._high_points((0.0, 0.0), (0.1, 0.1), radius_m=2000.0, max_candidates=2)
    # Initial grid query must skip corner cells outside the diagonal corridor.
    assert queried[0] < repeater.GRID_POINTS * repeater.GRID_POINTS


@pytest.mark.parametrize(
    ("name", "land"),
    [
        ("coast", lambda lons: np.where(lons < 0.05, 3.0 + 20 * lons, 0.0)),
        # Low land without a hill, down to the level of the sea.
        ("low land", lambda lons: np.where(lons < 0.05, np.where(np.sin(lons * 5000) > 0, 1.0, 0.0), 0.0)),
    ],
)
def test_high_points_are_not_in_the_sea(monkeypatch, name, land):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: land(np.asarray(lons)))
    # More than fit, so that every point on land is in.
    points = repeater._high_points((0.0, 0.0), (0.0, 0.1), radius_m=5000.0, max_candidates=1000, skip_sea=True)
    assert len(points) > 50
    assert all(lon < 0.05 and elev > 0 for _, lon, elev in points)


def test_a_small_island_is_a_high_point(monkeypatch):
    found = []

    def island(lats, lons):
        z = np.where(np.hypot(lats - 0.0104, lons - 0.0514) < 0.0006, 9.0, 0.0)
        found.append(bool(z.any()))
        return z

    monkeypatch.setattr(terrain, "elevation", island)
    points = repeater._high_points((0.0, 0.0), (0.0, 0.1), radius_m=5000.0, skip_sea=True)
    assert not found[0]  # it lies between the points of the search grid
    assert points and all(elev == 9.0 for *_, elev in points)


@pytest.mark.parametrize("max_repeaters", [1, 2])
def test_no_repeater_when_there_is_only_sea(monkeypatch, max_repeaters):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.zeros(np.shape(lats)))
    r = repeater.suggest_repeater((0.0, 0.0), (0.0, 0.2), "meshtastic/EU_868/LONG_FAST", max_repeaters=max_repeaters)
    assert "No single repeater" in r["summary"]
    assert r["candidates"] == []


def test_land_below_sea_level_is_not_sea(monkeypatch):
    monkeypatch.setattr(terrain, "elevation", lambda lats, lons: np.full(np.shape(lats), -28.0))
    assert repeater._high_points((0.0, 0.0), (0.0, 0.1), radius_m=5000.0, skip_sea=True)


def test_widest_path_matches_brute_force_on_small_graphs():
    import itertools

    def brute_force(w, src, dst, max_edges):
        others = [i for i in range(len(w)) if i not in (src, dst)]
        out = []
        for edges in range(1, max_edges + 1):
            best = None
            for mid in itertools.permutations(others, edges - 1):
                path = [src, *mid, dst]
                ms = [w[u, v] for u, v in zip(path[:-1], path[1:], strict=True)]
                if any(np.isnan(m) for m in ms):
                    continue
                bn = float(min(ms))
                if best is None or bn > best[0]:
                    best = (bn, path)
            out.append(best)
        return out

    rng = np.random.default_rng(7)
    for _ in range(25):
        n = 8
        w = rng.uniform(-20, 35, size=(n, n))
        w = (w + w.T) / 2
        np.fill_diagonal(w, np.nan)
        w[0, 1] = w[1, 0] = np.nan
        mask = rng.random((n, n)) < 0.25
        w[mask | mask.T] = np.nan
        got = repeater._pick_chain(repeater._widest_path(w, 0, 1, 4))
        want = repeater._pick_chain(brute_force(w, 0, 1, 4))
        assert (got is None) == (want is None)
        if got is not None:
            assert got[0] == pytest.approx(want[0])


def test_explicit_candidates_with_per_site_heights(monkeypatch):
    def ridge(lats, lons):
        lats, lons = np.asarray(lats, dtype=float), np.asarray(lons, dtype=float)
        return 80.0 * np.exp(-(((lons - 0.05) / 0.015) ** 2))

    monkeypatch.setattr(terrain, "elevation", ridge)
    a, b = (0.0, 0.0), (0.0, 0.10)
    cands = [
        {"name": "low-pole", "lat": 0.0, "lon": 0.05, "height_m": 2.0},
        {"name": "water-tower", "lat": 0.0, "lon": 0.05, "height_m": 30.0},
    ]
    res = repeater.suggest_repeater(a, b, ANZ, candidates=cands, max_repeaters=2)
    assert res["candidates_evaluated"] == 2
    assert res["candidates"][0]["name"] == "water-tower"
    assert res["candidates"][0]["height_m"] == 30.0
    assert res["candidates"][0]["min_margin_db"] > res["candidates"][1]["min_margin_db"]
    assert res["chain"] is not None
    assert res["chain"]["candidates_evaluated"] == 2
    assert all(r["name"] in {"low-pole", "water-tower"} for r in res["chain"]["repeaters"])


@pytest.mark.network
def test_chain_is_never_worse_than_the_best_single_site():
    r = repeater.suggest_repeater(PROVIDENCIA, LO_BARNECHEA, ANZ, max_repeaters=2, max_results=1)
    c = r["chain"]
    assert c is not None and 1 <= len(c["repeaters"]) <= 2
    assert c["min_margin_db"] == pytest.approx(min(h["margin_db"] for h in c["hops"]))
    assert c["verdict"] != "unreachable"
    assert len(c["repeaters"]) == 1  # one repeater already closes this link, so the chain shouldn't add more


@pytest.mark.network
def test_long_link_chain_hops_match_link_check():
    santiago, valparaiso = (-33.4372, -70.6506), (-33.0472, -71.6127)  # ~100 km across the coastal range
    r = repeater.suggest_repeater(santiago, valparaiso, ANZ, max_repeaters=3, search_radius_km=15)
    c = r["chain"]
    assert c is not None and len(c["hops"]) == len(c["repeaters"]) + 1 <= 4
    first = c["repeaters"][0]
    hop = link.link_check(santiago, (first["lat"], first["lon"]), ANZ, height_a_m=2, height_b_m=5)
    assert hop["margin_db"] == pytest.approx(c["hops"][0]["margin_db"], abs=0.01)
