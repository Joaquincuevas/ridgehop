//! PyO3 bindings exposing `ridgehop_core::itm` as the optional `ridgehop_native` Python module.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyDict};
use ridgehop_core::itm::{self, ItmError, ItmParams};

fn extract_f64_vec(obj: &Bound<'_, PyAny>) -> PyResult<Vec<f64>> {
    if let Ok(bytes) = obj.cast::<PyBytes>() {
        let (chunks, rem) = bytes.as_bytes().as_chunks::<8>();
        if !rem.is_empty() {
            return Err(PyValueError::new_err(
                "elevation byte buffer length must be a multiple of 8",
            ));
        }
        return Ok(chunks.iter().map(|c| f64::from_ne_bytes(*c)).collect());
    }
    obj.extract::<Vec<f64>>()
}

fn map_itm_err(err: ItmError) -> PyErr {
    PyValueError::new_err(err.to_string())
}

#[allow(clippy::too_many_arguments)]
#[pyfunction]
#[pyo3(signature = (
    elev_m,
    step_m,
    h_tx_m,
    h_rx_m,
    f_mhz,
    *,
    time = 0.9,
    situation = 0.5,
    n0 = 301.0,
    eps = 15.0,
    sgm = 0.005,
    climate = 5,
    vertical = true,
))]
fn path_loss<'py>(
    py: Python<'py>,
    elev_m: &Bound<'py, PyAny>,
    step_m: f64,
    h_tx_m: f64,
    h_rx_m: f64,
    f_mhz: f64,
    time: f64,
    situation: f64,
    n0: f64,
    eps: f64,
    sgm: f64,
    climate: i32,
    vertical: bool,
) -> PyResult<Bound<'py, PyDict>> {
    let elev = extract_f64_vec(elev_m)?;
    let params = ItmParams {
        eps,
        sgm,
        n0,
        climate,
        vertical,
        time,
        situation,
    };
    let res = py
        .detach(|| itm::path_loss(&elev, step_m, h_tx_m, h_rx_m, f_mhz, &params))
        .map_err(map_itm_err)?;
    let d = PyDict::new(py);
    d.set_item("loss_db", res.loss_db)?;
    d.set_item("free_space_db", res.free_space_db)?;
    d.set_item("mode", res.mode)?;
    d.set_item("warning", res.warning)?;
    Ok(d)
}

#[allow(clippy::too_many_arguments)]
#[pyfunction]
#[pyo3(signature = (
    elev_m,
    step_m,
    h_tx_m,
    h_rx_m,
    f_mhz,
    *,
    time = 0.9,
    situation = 0.5,
    n0 = 301.0,
    eps = 15.0,
    sgm = 0.005,
    climate = 5,
    vertical = true,
))]
fn path_loss_radial(
    py: Python<'_>,
    elev_m: &Bound<'_, PyAny>,
    step_m: f64,
    h_tx_m: f64,
    h_rx_m: f64,
    f_mhz: f64,
    time: f64,
    situation: f64,
    n0: f64,
    eps: f64,
    sgm: f64,
    climate: i32,
    vertical: bool,
) -> PyResult<Vec<f64>> {
    let elev = extract_f64_vec(elev_m)?;
    let params = ItmParams {
        eps,
        sgm,
        n0,
        climate,
        vertical,
        time,
        situation,
    };
    py.detach(|| itm::path_loss_radial(&elev, step_m, h_tx_m, h_rx_m, f_mhz, &params))
        .map_err(map_itm_err)
}

#[pymodule]
fn ridgehop_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(path_loss, m)?)?;
    m.add_function(wrap_pyfunction!(path_loss_radial, m)?)?;
    Ok(())
}
