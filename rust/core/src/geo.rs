//! Spherical Earth geometry matching `src/ridgehop/terrain.py` and `src/ridgehop/coverage.py`.

/// Mean Earth radius in metres (IUGG / WGS84), matching `terrain.EARTH_RADIUS_M`.
pub const EARTH_RADIUS_M: f64 = 6_371_008.8;

/// Great-circle distance in metres between two `(lat_deg, lon_deg)` points.
///
/// Mirrors `terrain._distance_rad(a, b) * terrain.EARTH_RADIUS_M` using the
/// haversine formula on a sphere of radius [`EARTH_RADIUS_M`].
pub fn distance_m(a: (f64, f64), b: (f64, f64)) -> f64 {
    let la1 = a.0.to_radians();
    let lo1 = a.1.to_radians();
    let la2 = b.0.to_radians();
    let lo2 = b.1.to_radians();
    let dlat = (la2 - la1) / 2.0;
    let dlon = (lo2 - lo1) / 2.0;
    let h = dlat.sin().powi(2) + la1.cos() * la2.cos() * dlon.sin().powi(2);
    let rad = 2.0 * h.min(1.0).sqrt().asin();
    rad * EARTH_RADIUS_M
}

/// Initial great-circle bearing in degrees `[0, 360)` from `a` to `b`, clockwise from true north.
///
/// Mirrors `terrain.bearing_deg(a, b)` in `src/ridgehop/terrain.py`.
/// Coordinates are `(lat_deg, lon_deg)`. Returns `0.0` for coincident points.
pub fn bearing_deg(a: (f64, f64), b: (f64, f64)) -> f64 {
    let lat_a = a.0.to_radians();
    let lat_b = b.0.to_radians();
    let delta_lon = b.1.to_radians() - a.1.to_radians();
    let east = delta_lon.sin() * lat_b.cos();
    let north = lat_a.cos() * lat_b.sin() - lat_a.sin() * lat_b.cos() * delta_lon.cos();
    let bearing = east.atan2(north).to_degrees().rem_euclid(360.0);
    // Wrapping a tiny negative angle can round up to 360. Keep it just below the upper bound.
    if bearing == 360.0 {
        bearing.next_down()
    } else {
        bearing
    }
}

/// Great-circle destination `(lat_deg, lon_deg)` starting from `(lat, lon)` along `bearing_deg`
/// for `dist_m` metres.
///
/// Mirrors `coverage.destination(lat, lon, bearing_deg, dist_m)` in `src/ridgehop/coverage.py`.
/// Longitude is normalised to `[-180, 180)`.
pub fn destination(lat: f64, lon: f64, bearing_deg: f64, dist_m: f64) -> (f64, f64) {
    let _ = (lat, lon, bearing_deg, dist_m);
    todo!("implement geo::destination matching coverage.destination")
}

/// Evenly spaced points `(lats_deg, lons_deg, total_distance_m)` along the great circle `a -> b`.
///
/// Mirrors `terrain.great_circle(a, b, samples)` in `src/ridgehop/terrain.py`.
/// Returns `None` when `a` and `b` are coincident (zero angular distance).
pub fn great_circle(
    a: (f64, f64),
    b: (f64, f64),
    samples: usize,
) -> Option<(Vec<f64>, Vec<f64>, f64)> {
    let _ = (a, b, samples);
    todo!("implement geo::great_circle matching terrain.great_circle")
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_support::{assert_approx, load_vectors};

    #[test]
    fn distance_m_matches_vectors() {
        let data = load_vectors("distance_m");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let a = (
                case["a"][0].as_f64().unwrap(),
                case["a"][1].as_f64().unwrap(),
            );
            let b = (
                case["b"][0].as_f64().unwrap(),
                case["b"][1].as_f64().unwrap(),
            );
            let expected = case["expected"].as_f64().unwrap();
            assert_approx(distance_m(a, b), expected, tol, name);
        }
    }

    #[test]
    fn distance_m_is_symmetric() {
        let a = (-33.4254, -70.6331);
        let b = (-33.4489, -70.6693);
        assert_approx(distance_m(a, b), distance_m(b, a), 1e-9, "symmetry");
    }

    #[test]
    fn bearing_deg_matches_vectors() {
        let data = load_vectors("bearing_deg");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let a = (
                case["a"][0].as_f64().unwrap(),
                case["a"][1].as_f64().unwrap(),
            );
            let b = (
                case["b"][0].as_f64().unwrap(),
                case["b"][1].as_f64().unwrap(),
            );
            let expected = case["expected"].as_f64().unwrap();
            assert_approx(bearing_deg(a, b), expected, tol, name);
        }
    }

    #[test]
    #[ignore = "not implemented yet"]
    fn destination_matches_vectors() {
        let data = load_vectors("destination");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let lat = case["lat"].as_f64().unwrap();
            let lon = case["lon"].as_f64().unwrap();
            let brg = case["bearing_deg"].as_f64().unwrap();
            let dist = case["dist_m"].as_f64().unwrap();
            let exp_lat = case["expected"][0].as_f64().unwrap();
            let exp_lon = case["expected"][1].as_f64().unwrap();
            let (got_lat, got_lon) = destination(lat, lon, brg, dist);
            assert_approx(got_lat, exp_lat, tol, &format!("{name}.lat"));
            assert_approx(got_lon, exp_lon, tol, &format!("{name}.lon"));
        }
    }

    #[test]
    #[ignore = "not implemented yet"]
    fn great_circle_matches_vectors() {
        let data = load_vectors("great_circle");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let a = (
                case["a"][0].as_f64().unwrap(),
                case["a"][1].as_f64().unwrap(),
            );
            let b = (
                case["b"][0].as_f64().unwrap(),
                case["b"][1].as_f64().unwrap(),
            );
            let samples = case["samples"].as_u64().unwrap() as usize;
            let got = great_circle(a, b, samples);
            if case["error"].as_bool().unwrap() {
                assert!(got.is_none(), "{name}: expected None for coincident points");
            } else {
                let (lats, lons, dist) = got.unwrap_or_else(|| panic!("{name}: expected Some"));
                let exp_lats = case["expected_lats"].as_array().unwrap();
                let exp_lons = case["expected_lons"].as_array().unwrap();
                let exp_dist = case["expected_distance_m"].as_f64().unwrap();
                assert_eq!(lats.len(), exp_lats.len(), "{name}: lats length");
                assert_eq!(lons.len(), exp_lons.len(), "{name}: lons length");
                for (i, (&g, e)) in lats.iter().zip(exp_lats.iter()).enumerate() {
                    assert_approx(g, e.as_f64().unwrap(), tol, &format!("{name}.lat[{i}]"));
                }
                for (i, (&g, e)) in lons.iter().zip(exp_lons.iter()).enumerate() {
                    assert_approx(g, e.as_f64().unwrap(), tol, &format!("{name}.lon[{i}]"));
                }
                assert_approx(dist, exp_dist, tol, &format!("{name}.distance_m"));
            }
        }
    }
}
