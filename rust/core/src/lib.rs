#![forbid(unsafe_code)]

//! Pure-Rust propagation, radio, geometry and repeater kernels for `ridgehop`.
//!
//! Each module mirrors its Python counterpart in `src/ridgehop/` and is tested
//! against shared JSON test vectors in `tests/vectors/`.

pub mod geo;
pub mod itm;
pub mod link;
pub mod radio;
pub mod repeater;

#[cfg(test)]
pub(crate) mod test_support {
    use serde_json::Value;
    use std::path::PathBuf;

    pub(crate) fn load_vectors(name: &str) -> Value {
        let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../../tests/vectors")
            .join(format!("{name}.json"));
        let raw = std::fs::read_to_string(&path)
            .unwrap_or_else(|e| panic!("failed to read {}: {e}", path.display()));
        serde_json::from_str(&raw)
            .unwrap_or_else(|e| panic!("failed to parse {}: {e}", path.display()))
    }

    pub(crate) fn assert_approx(got: f64, expected: f64, tol: f64, label: &str) {
        let diff = (got - expected).abs();
        assert!(
            diff <= tol,
            "{label}: got {got}, expected {expected} (diff {diff} > tol {tol})"
        );
    }

    pub(crate) fn parse_nullable_f64_slice(value: &Value) -> Vec<f64> {
        value
            .as_array()
            .expect("expected JSON array")
            .iter()
            .map(|v| v.as_f64().unwrap_or(f64::NAN))
            .collect()
    }
}
