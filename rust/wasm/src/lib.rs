//! Minimal C-ABI WebAssembly exports over `ridgehop-core::itm` for the browser web map.
//!
//! Built for `wasm32-unknown-unknown` with zero external crates. Callers allocate reusable
//! `f64` buffers via [`alloc_f64`] and release them with [`free_f64`].

use std::alloc::{alloc, dealloc, Layout};
use std::slice;

use ridgehop_core::itm::{self, ItmError, ItmParams};

const ERR_TOO_FEW_POINTS: i32 = -1;
const ERR_FREQ_OUT_OF_RANGE: i32 = -2;

fn error_code(err: ItmError) -> i32 {
    match err {
        ItmError::TooFewPoints => ERR_TOO_FEW_POINTS,
        ItmError::FrequencyOutOfRange => ERR_FREQ_OUT_OF_RANGE,
    }
}

fn mode_code(mode: &str) -> i32 {
    match mode {
        "line of sight" => 0,
        "single horizon, diffraction dominant" => 1,
        "single horizon, troposcatter dominant" => 2,
        "double horizon, diffraction dominant" => 3,
        "double horizon, troposcatter dominant" => 4,
        _ => -1,
    }
}

/// Allocate a buffer of `len` `f64` elements in WASM linear memory.
#[no_mangle]
pub extern "C" fn alloc_f64(len: usize) -> *mut f64 {
    if len == 0 {
        return std::ptr::null_mut();
    }
    let Ok(layout) = Layout::array::<f64>(len) else {
        return std::ptr::null_mut();
    };
    // SAFETY: `len > 0` guarantees a non-zero layout size.
    unsafe { alloc(layout).cast::<f64>() }
}

/// Free a buffer previously allocated by [`alloc_f64`] with the same `len`.
///
/// # Safety
/// `ptr` must have been returned by `alloc_f64(len)` and not freed yet.
#[no_mangle]
pub unsafe extern "C" fn free_f64(ptr: *mut f64, len: usize) {
    if ptr.is_null() || len == 0 {
        return;
    }
    if let Ok(layout) = Layout::array::<f64>(len) {
        // SAFETY: caller guarantees `ptr` came from `alloc_f64(len)`.
        unsafe { dealloc(ptr.cast::<u8>(), layout) };
    }
}

/// Evaluate point-to-point ITM path loss for one profile.
///
/// Writes 4 `f64` values to `out_ptr`: `[loss_db, free_space_db, mode_code, warning]`.
/// Returns `0` on success, `-1` if `elev_len < 3`, or `-2` if `f_mhz` is outside `20..=20000`.
///
/// # Safety
/// `elev_ptr` must point to `elev_len` readable `f64`s and `out_ptr` to 4 writable `f64`s.
#[no_mangle]
#[allow(clippy::too_many_arguments)]
pub unsafe extern "C" fn path_loss_f64(
    elev_ptr: *const f64,
    elev_len: usize,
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
    vertical: i32,
    out_ptr: *mut f64,
) -> i32 {
    if elev_len < 3 {
        return ERR_TOO_FEW_POINTS;
    }
    if elev_ptr.is_null() || out_ptr.is_null() {
        return ERR_TOO_FEW_POINTS;
    }
    let elev = unsafe { slice::from_raw_parts(elev_ptr, elev_len) };
    let out = unsafe { slice::from_raw_parts_mut(out_ptr, 4) };
    let params = ItmParams {
        eps,
        sgm,
        n0,
        climate,
        vertical: vertical != 0,
        time,
        situation,
    };
    match itm::path_loss(elev, step_m, h_tx_m, h_rx_m, f_mhz, &params) {
        Ok(res) => {
            out[0] = res.loss_db;
            out[1] = res.free_space_db;
            out[2] = f64::from(mode_code(res.mode));
            out[3] = f64::from(res.warning);
            0
        }
        Err(err) => error_code(err),
    }
}

/// Evaluate ITM path loss at every point along a growing radial profile.
///
/// Writes `elev_len - 1` `f64` loss values (dB) to `out_ptr`.
/// Returns `0` on success, `-1` if `elev_len < 3`, or `-2` if `f_mhz` is outside `20..=20000`.
///
/// # Safety
/// `elev_ptr` must point to `elev_len` readable `f64`s and `out_ptr` to `elev_len - 1` writable `f64`s.
#[no_mangle]
#[allow(clippy::too_many_arguments)]
pub unsafe extern "C" fn path_loss_radial_f64(
    elev_ptr: *const f64,
    elev_len: usize,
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
    vertical: i32,
    out_ptr: *mut f64,
) -> i32 {
    if elev_len < 3 {
        return ERR_TOO_FEW_POINTS;
    }
    if elev_ptr.is_null() || out_ptr.is_null() {
        return ERR_TOO_FEW_POINTS;
    }
    let elev = unsafe { slice::from_raw_parts(elev_ptr, elev_len) };
    let out = unsafe { slice::from_raw_parts_mut(out_ptr, elev_len - 1) };
    let params = ItmParams {
        eps,
        sgm,
        n0,
        climate,
        vertical: vertical != 0,
        time,
        situation,
    };
    match itm::path_loss_radial(elev, step_m, h_tx_m, h_rx_m, f_mhz, &params) {
        Ok(losses) => {
            out.copy_from_slice(&losses);
            0
        }
        Err(err) => error_code(err),
    }
}
