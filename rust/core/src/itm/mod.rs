//! Longley-Rice / Irregular Terrain Model (ITM) point-to-point path loss.
//!
//! Matches the exact conventions of `src/ridgehop/itm.py` (`path_loss`), ported from
//! `itmlogic` (MIT License) and NTIA/ITS ITM (public domain).

mod complex;
mod profile;
mod prop;
mod stats;

use std::fmt;

use complex::Complex;
use prop::{qlrpfl, Prop};
use stats::{avar, qerfi};

/// ITM environment and statistical parameters, defaulting to `itm.DEFAULTS`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ItmParams {
    pub eps: f64,
    pub sgm: f64,
    pub n0: f64,
    pub climate: i32,
    pub vertical: bool,
    pub time: f64,
    pub situation: f64,
}

impl Default for ItmParams {
    fn default() -> Self {
        Self {
            eps: 15.0,
            sgm: 0.005,
            n0: 301.0,
            climate: 5,
            vertical: true,
            time: 0.9,
            situation: 0.5,
        }
    }
}

/// Output of a single point-to-point ITM path loss evaluation.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ItmResult {
    pub loss_db: f64,
    pub free_space_db: f64,
    pub mode: &'static str,
    pub warning: i32,
}

/// Input validation errors matching `src/ridgehop/itm.py`.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum ItmError {
    TooFewPoints,
    FrequencyOutOfRange,
}

impl fmt::Display for ItmError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::TooFewPoints => f.write_str("the profile needs at least 3 points"),
            Self::FrequencyOutOfRange => f.write_str("ITM is valid between 20 MHz and 20 GHz"),
        }
    }
}

impl std::error::Error for ItmError {}

fn validate(len: usize, f_mhz: f64) -> Result<(), ItmError> {
    if len < 3 {
        return Err(ItmError::TooFewPoints);
    }
    if !(20.0..=20_000.0).contains(&f_mhz) {
        return Err(ItmError::FrequencyOutOfRange);
    }
    Ok(())
}

fn ground_impedance(wn: f64, params: &ItmParams) -> Complex {
    let zq = Complex::new(params.eps, 376.62 * params.sgm / wn);
    let zgnd = zq.sub(Complex::new(1.0, 0.0)).sqrt();
    if params.vertical {
        zgnd.div(zq)
    } else {
        zgnd
    }
}

fn mode_text(prop: &Prop) -> &'static str {
    let q = prop.dist - prop.dla;
    if q < 0.0 {
        return "line of sight";
    }
    let single = (q as i64) == 0;
    let diffraction = prop.dist <= prop.dlsa || prop.dist <= prop.dx;
    match (single, diffraction) {
        (true, true) => "single horizon, diffraction dominant",
        (true, false) => "single horizon, troposcatter dominant",
        (false, true) => "double horizon, diffraction dominant",
        (false, false) => "double horizon, troposcatter dominant",
    }
}

#[allow(clippy::too_many_arguments)]
fn eval_profile(
    elev_m: &[f64],
    step_m: f64,
    h_tx_m: f64,
    h_rx_m: f64,
    wn: f64,
    zgnd: Complex,
    zt: f64,
    zc: f64,
    zsys: f64,
    params: &ItmParams,
    scratch: &mut Vec<f64>,
) -> ItmResult {
    let ens = if zsys != 0.0 {
        params.n0 * (-zsys / 9460.0).exp()
    } else {
        params.n0
    };
    let gme = 157e-9 * (1.0 - 0.04665 * (ens / 179.3).exp());
    let mut prop = Prop::new([h_tx_m, h_rx_m], wn, ens, gme, zgnd, params.climate);
    qlrpfl(elev_m, step_m, &mut prop, scratch);

    let free_space = 8.685890 * (2.0 * wn * prop.dist).ln();
    let variability = avar(zt, 0.0, zc, &mut prop);

    ItmResult {
        loss_db: free_space + variability,
        free_space_db: free_space,
        mode: mode_text(&prop),
        warning: prop.kwx,
    }
}

/// Basic transmission loss (dB) over an equally spaced elevation profile `A -> B`.
///
/// Matches `ridgehop.itm.path_loss()` in `src/ridgehop/itm.py`.
pub fn path_loss(
    elev_m: &[f64],
    step_m: f64,
    h_tx_m: f64,
    h_rx_m: f64,
    f_mhz: f64,
    params: &ItmParams,
) -> Result<ItmResult, ItmError> {
    validate(elev_m.len(), f_mhz)?;
    let n = elev_m.len() - 1;
    let ja = (3.0 + 0.1 * n as f64) as usize;
    let jb = n + 6 - ja;
    let zsys: f64 = elev_m[(ja - 3)..(jb - 2)].iter().sum::<f64>() / (jb - ja + 1) as f64;

    let wn = f_mhz / 47.7;
    let zgnd = ground_impedance(wn, params);
    let zt = qerfi(params.time);
    let zc = qerfi(params.situation);
    let mut scratch = Vec::with_capacity(256);

    Ok(eval_profile(
        elev_m,
        step_m,
        h_tx_m,
        h_rx_m,
        wn,
        zgnd,
        zt,
        zc,
        zsys,
        params,
        &mut scratch,
    ))
}

/// Path loss (dB) at every point along a growing radial profile.
///
/// `elev_m` has length `points + 1`, with the transmitter site at index `0` and the `points`
/// sweep distances at indices `1..=points`. Returns a vector of length `points` where element `k`
/// (`k >= 1`) is `path_loss(&elev_m[..=k + 1], ...)?.loss_db`, and element `0` equals element `1`
/// (matching `coverage.point_margin` and `coverage.sweep`).
pub fn path_loss_radial(
    elev_m: &[f64],
    step_m: f64,
    h_tx_m: f64,
    h_rx_m: f64,
    f_mhz: f64,
    params: &ItmParams,
) -> Result<Vec<f64>, ItmError> {
    validate(elev_m.len(), f_mhz)?;
    let points = elev_m.len() - 1;
    let wn = f_mhz / 47.7;
    let zgnd = ground_impedance(wn, params);
    let zt = qerfi(params.time);
    let zc = qerfi(params.situation);

    // Prefix sums for O(1) mean elevation (zsys) per growing prefix.
    let mut psum = Vec::with_capacity(elev_m.len() + 1);
    psum.push(0.0);
    let mut acc = 0.0;
    for &z in elev_m {
        acc += z;
        psum.push(acc);
    }

    let mut scratch = Vec::with_capacity(256);
    let mut out = vec![0.0; points];
    for (k, slot) in out.iter_mut().enumerate().skip(1) {
        let n = k + 1;
        let ja = (3.0 + 0.1 * n as f64) as usize;
        let jb = n + 6 - ja;
        let zsys = (psum[jb - 2] - psum[ja - 3]) / (jb - ja + 1) as f64;
        let res = eval_profile(
            &elev_m[..=n],
            step_m,
            h_tx_m,
            h_rx_m,
            wn,
            zgnd,
            zt,
            zc,
            zsys,
            params,
            &mut scratch,
        );
        *slot = res.loss_db;
    }
    out[0] = out[1];
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_too_few_points_and_bad_frequency() {
        let params = ItmParams::default();
        assert_eq!(
            path_loss(&[100.0, 100.0], 100.0, 2.0, 2.0, 915.0, &params),
            Err(ItmError::TooFewPoints)
        );
        assert_eq!(
            path_loss(&[100.0, 100.0, 100.0], 100.0, 2.0, 2.0, 19.9, &params),
            Err(ItmError::FrequencyOutOfRange)
        );
        assert_eq!(
            path_loss(&[100.0, 100.0, 100.0], 100.0, 2.0, 2.0, 20_001.0, &params),
            Err(ItmError::FrequencyOutOfRange)
        );
    }

    #[test]
    fn flat_los_profile_matches_known_range() {
        let elev = vec![100.0; 101];
        let res = path_loss(&elev, 50.0, 10.0, 10.0, 915.0, &ItmParams::default()).unwrap();
        assert_eq!(res.mode, "line of sight");
        assert!(res.loss_db > res.free_space_db - 10.0 && res.loss_db < 150.0);
    }

    #[test]
    fn radial_matches_individual_calls() {
        let elev: Vec<f64> = (0..25)
            .map(|i| 100.0 + (i as f64 * 0.4).sin() * 35.0)
            .collect();
        let params = ItmParams::default();
        let radial = path_loss_radial(&elev, 100.0, 10.0, 2.0, 915.0, &params).unwrap();
        assert_eq!(radial.len(), elev.len() - 1);
        assert_eq!(radial[0], radial[1]);
        for k in 1..radial.len() {
            let single = path_loss(&elev[..=k + 1], 100.0, 10.0, 2.0, 915.0, &params).unwrap();
            assert!((radial[k] - single.loss_db).abs() < 1e-12);
        }
    }

    #[test]
    fn reference_links_match_ntia() {
        let path = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../../tests/reference/reference.json");
        let text = std::fs::read_to_string(&path).expect("read tests/reference/reference.json");
        let doc: serde_json::Value = serde_json::from_str(&text).expect("parse reference.json");
        let params = ItmParams::default();
        let links = doc["links"].as_array().expect("links array");
        assert!(!links.is_empty());
        for link in links {
            let name = link["name"].as_str().unwrap();
            let elev: Vec<f64> = link["elevation_m"]
                .as_array()
                .unwrap()
                .iter()
                .map(|v| v.as_f64().unwrap())
                .collect();
            let step = link["step_m"].as_f64().unwrap();
            let ha = link["height_a_m"].as_f64().unwrap();
            let hb = link["height_b_m"].as_f64().unwrap();
            let f_mhz = link["frequency_mhz"].as_f64().unwrap();
            let expected = link["ntia_loss_db"].as_f64().unwrap();
            let res = path_loss(&elev, step, ha, hb, f_mhz, &params).unwrap();
            assert!(
                (res.loss_db - expected).abs() < 0.05,
                "{name}: got {} vs ntia {}",
                res.loss_db,
                expected
            );
        }
    }
}
