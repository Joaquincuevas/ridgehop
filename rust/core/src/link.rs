//! Link budget, verdict and Fresnel zone geometry matching `src/ridgehop/link.py`.

/// Standard effective Earth radius factor (`link.K_FACTOR`).
pub const K_FACTOR: f64 = 4.0 / 3.0;

/// Speed of light in m/s (`link.C_M_S`).
pub const C_M_S: f64 = 299_792_458.0;

/// Minimum first-Fresnel-zone clearance ratio considered clear (`link.FRESNEL_OK`).
pub const FRESNEL_OK: f64 = 0.6;

/// Link margin threshold in dB for a `reachable` verdict (`link.MARGIN_OK_DB`).
pub const MARGIN_OK_DB: f64 = 10.0;

/// Maximum number of obstructions reported by [`geometry`] (`link.MAX_OBSTRUCTIONS`).
pub const MAX_OBSTRUCTIONS: usize = 5;

/// Link viability verdict matching `link.verdict`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Verdict {
    Reachable,
    Marginal,
    Unreachable,
}

impl Verdict {
    /// Lowercase string representation used in Python/JSON outputs.
    pub fn as_str(self) -> &'static str {
        match self {
            Self::Reachable => "reachable",
            Self::Marginal => "marginal",
            Self::Unreachable => "unreachable",
        }
    }
}

/// Radio link-budget parameters needed by [`margin_db`].
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct RadioBudget {
    pub tx_power_dbm: f64,
    pub antenna_gain_a_dbi: f64,
    pub antenna_gain_b_dbi: f64,
    pub cable_loss_db: f64,
    pub sensitivity_dbm: f64,
}

/// A single terrain obstruction point reported by [`geometry`].
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Obstruction {
    pub distance_km: f64,
    pub terrain_m: f64,
    pub above_line_m: f64,
    pub fresnel_clearance_ratio: f64,
    pub fresnel_radius_m: f64,
}

/// Line-of-sight and first-Fresnel-zone geometry over a terrain profile.
#[derive(Debug, Clone, PartialEq)]
pub struct Geometry {
    pub line_of_sight: bool,
    pub fresnel_min_clearance_ratio: f64,
    pub fresnel_clear: bool,
    pub main_obstruction: Obstruction,
    pub obstructions: Vec<Obstruction>,
}

/// Map link margin in dB to a [`Verdict`].
///
/// Mirrors `link.verdict(margin_db)` in `src/ridgehop/link.py`:
/// - `>= MARGIN_OK_DB` (10.0 dB) -> `Verdict::Reachable`
/// - `>= 0.0` -> `Verdict::Marginal`
/// - `< 0.0` -> `Verdict::Unreachable`
pub fn verdict(margin_db: f64) -> Verdict {
    let _ = margin_db;
    todo!("implement link::verdict matching link.verdict")
}

/// Compute link margin in dB over receiver sensitivity.
///
/// Mirrors `link.margin_db(loss_db, r)` in `src/ridgehop/link.py`:
/// `tx_power_dbm + antenna_gain_a_dbi + antenna_gain_b_dbi - cable_loss_db - loss_db - sensitivity_dbm`.
pub fn margin_db(loss_db: f64, radio: &RadioBudget) -> f64 {
    let _ = (loss_db, radio);
    todo!("implement link::margin_db matching link.margin_db")
}

/// First Fresnel zone radius in metres at distance `d_m` along a path of length `total_m`
/// at frequency `freq_mhz`.
///
/// Mirrors `r1 = sqrt(wavelength * d * (total - d) / total)` in `link.geometry`.
pub fn fresnel_radius_m(d_m: f64, total_m: f64, freq_mhz: f64) -> f64 {
    let _ = (d_m, total_m, freq_mhz);
    todo!("implement link::fresnel_radius_m matching r1 in link.geometry")
}

/// Clearance of the A->B line over terrain (with `k = 4/3` Earth bulge) and of the first Fresnel zone.
///
/// Mirrors `link.geometry(elev_m, step_m, h_a_m, h_b_m, f_mhz)` in `src/ridgehop/link.py`.
/// Expects `elev_m.len() >= 3` and `step_m > 0.0`.
pub fn geometry(elev_m: &[f64], step_m: f64, h_a_m: f64, h_b_m: f64, freq_mhz: f64) -> Geometry {
    let _ = (elev_m, step_m, h_a_m, h_b_m, freq_mhz);
    todo!("implement link::geometry matching link.geometry")
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_support::{assert_approx, load_vectors};
    use serde_json::Value;

    fn assert_obstruction(got: &Obstruction, exp: &Value, tol: f64, label: &str) {
        assert_approx(
            got.distance_km,
            exp["distance_km"].as_f64().unwrap(),
            tol,
            &format!("{label}.distance_km"),
        );
        assert_approx(
            got.terrain_m,
            exp["terrain_m"].as_f64().unwrap(),
            tol,
            &format!("{label}.terrain_m"),
        );
        assert_approx(
            got.above_line_m,
            exp["above_line_m"].as_f64().unwrap(),
            tol,
            &format!("{label}.above_line_m"),
        );
        assert_approx(
            got.fresnel_clearance_ratio,
            exp["fresnel_clearance_ratio"].as_f64().unwrap(),
            tol,
            &format!("{label}.fresnel_clearance_ratio"),
        );
        assert_approx(
            got.fresnel_radius_m,
            exp["fresnel_radius_m"].as_f64().unwrap(),
            tol,
            &format!("{label}.fresnel_radius_m"),
        );
    }

    #[test]
    #[ignore = "not implemented yet"]
    fn verdict_matches_vectors() {
        let data = load_vectors("verdict");
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let margin = case["margin_db"].as_f64().unwrap();
            let expected = case["expected"].as_str().unwrap();
            assert_eq!(verdict(margin).as_str(), expected, "{name}");
        }
    }

    #[test]
    #[ignore = "not implemented yet"]
    fn margin_db_matches_vectors() {
        let data = load_vectors("margin_db");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let loss = case["loss_db"].as_f64().unwrap();
            let r = &case["radio"];
            let budget = RadioBudget {
                tx_power_dbm: r["tx_power_dbm"].as_f64().unwrap(),
                antenna_gain_a_dbi: r["antenna_gain_a_dbi"].as_f64().unwrap(),
                antenna_gain_b_dbi: r["antenna_gain_b_dbi"].as_f64().unwrap(),
                cable_loss_db: r["cable_loss_db"].as_f64().unwrap(),
                sensitivity_dbm: r["sensitivity_dbm"].as_f64().unwrap(),
            };
            let expected = case["expected"].as_f64().unwrap();
            assert_approx(margin_db(loss, &budget), expected, tol, name);
        }
    }

    #[test]
    #[ignore = "not implemented yet"]
    fn fresnel_radius_m_matches_vectors() {
        let data = load_vectors("fresnel_radius_m");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let d_m = case["d_m"].as_f64().unwrap();
            let total_m = case["total_m"].as_f64().unwrap();
            let freq_mhz = case["freq_mhz"].as_f64().unwrap();
            let expected = case["expected"].as_f64().unwrap();
            assert_approx(
                fresnel_radius_m(d_m, total_m, freq_mhz),
                expected,
                tol,
                name,
            );
        }
    }

    #[test]
    #[ignore = "not implemented yet"]
    fn geometry_matches_vectors() {
        let data = load_vectors("geometry");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let elev: Vec<f64> = case["elev_m"]
                .as_array()
                .unwrap()
                .iter()
                .map(|v| v.as_f64().unwrap())
                .collect();
            let step = case["step_m"].as_f64().unwrap();
            let h_a = case["h_a_m"].as_f64().unwrap();
            let h_b = case["h_b_m"].as_f64().unwrap();
            let freq = case["freq_mhz"].as_f64().unwrap();
            let got = geometry(&elev, step, h_a, h_b, freq);
            let exp = &case["expected"];
            assert_eq!(
                got.line_of_sight,
                exp["line_of_sight"].as_bool().unwrap(),
                "{name}"
            );
            assert_eq!(
                got.fresnel_clear,
                exp["fresnel_clear"].as_bool().unwrap(),
                "{name}"
            );
            assert_approx(
                got.fresnel_min_clearance_ratio,
                exp["fresnel_min_clearance_ratio"].as_f64().unwrap(),
                tol,
                &format!("{name}.fresnel_min_clearance_ratio"),
            );
            assert_obstruction(
                &got.main_obstruction,
                &exp["main_obstruction"],
                tol,
                &format!("{name}.main"),
            );
            let exp_obs = exp["obstructions"].as_array().unwrap();
            assert_eq!(
                got.obstructions.len(),
                exp_obs.len(),
                "{name}: obstructions len"
            );
            for (i, (g, e)) in got.obstructions.iter().zip(exp_obs.iter()).enumerate() {
                assert_obstruction(g, e, tol, &format!("{name}.obstructions[{i}]"));
            }
        }
    }
}
