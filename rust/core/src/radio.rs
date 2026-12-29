//! LoRa radio receiver calculations matching `src/ridgehop/radio.py` and `src/ridgehop/presets.yaml`.

/// Default receiver noise figure in dB (`presets.yaml` `defaults.noise_figure_db`).
pub const NOISE_FIGURE_DB: f64 = 6.5;

/// LoRa receiver sensitivity in dBm for spreading factor `sf` (6..=12) and bandwidth `bw_khz`.
///
/// Mirrors `radio.sensitivity_dbm(sf, bw_khz)` in `src/ridgehop/radio.py`:
/// `-174.0 + 10.0 * log10(bw_khz * 1000.0) + NOISE_FIGURE_DB + snr_limit_db(sf)`.
///
/// Minimum demodulation SNR limits per spreading factor (Semtech SX1276/77/78/79):
/// - SF6: `-5.0` dB
/// - SF7: `-7.5` dB
/// - SF8: `-10.0` dB
/// - SF9: `-12.5` dB
/// - SF10: `-15.0` dB
/// - SF11: `-17.5` dB
/// - SF12: `-20.0` dB
///
/// Returns `None` for unsupported spreading factors.
pub fn sensitivity_dbm(sf: u8, bw_khz: f64) -> Option<f64> {
    let _ = (sf, bw_khz);
    todo!("implement radio::sensitivity_dbm matching radio.sensitivity_dbm")
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::test_support::{assert_approx, load_vectors};

    #[test]
    #[ignore = "not implemented yet"]
    fn sensitivity_dbm_matches_vectors() {
        let data = load_vectors("sensitivity_dbm");
        let tol = data["tolerance"].as_f64().unwrap();
        for case in data["cases"].as_array().unwrap() {
            let name = case["name"].as_str().unwrap();
            let sf = case["sf"].as_u64().unwrap() as u8;
            let bw_khz = case["bw_khz"].as_f64().unwrap();
            let got = sensitivity_dbm(sf, bw_khz);
            if case["error"].as_bool().unwrap() {
                assert!(got.is_none(), "{name}: expected None for unsupported SF");
            } else {
                let expected = case["expected"].as_f64().unwrap();
                let val = got.unwrap_or_else(|| panic!("{name}: expected Some"));
                assert_approx(val, expected, tol, name);
            }
        }
    }
}
