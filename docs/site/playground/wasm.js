// Thin wrapper around ridgehop_itm.wasm (built from rust/wasm/ over ridgehop-core).
// Reuses two linear-memory f64 buffers across calls so repeated maps do not leak memory.

const MODES = [
  "line of sight",
  "single horizon, diffraction dominant",
  "single horizon, troposcatter dominant",
  "double horizon, diffraction dominant",
  "double horizon, troposcatter dominant",
];

function checkRc(rc) {
  if (rc === 0) return;
  if (rc === -1) throw new RangeError("the profile needs at least 3 points");
  if (rc === -2) throw new RangeError("ITM is valid between 20 MHz and 20 GHz");
  throw new Error(`ridgehop_itm.wasm returned error ${rc}`);
}

/**
 * Wrap an instantiated ridgehop_itm.wasm module with reusable scratch buffers.
 * Call `dispose()` if the instance is discarded; the browser page keeps one for its lifetime.
 */
export function createWasmItm(instance) {
  const { memory, alloc_f64, free_f64, path_loss_f64, path_loss_radial_f64 } = instance.exports;
  let inPtr = 0;
  let inCap = 0;
  let outPtr = 0;
  let outCap = 0;

  function ensureIn(len) {
    if (len <= inCap) return inPtr;
    if (inPtr) free_f64(inPtr, inCap);
    inPtr = alloc_f64(len);
    if (!inPtr) {
      inCap = 0;
      throw new Error("ridgehop_itm.wasm failed to allocate input buffer");
    }
    inCap = len;
    return inPtr;
  }

  function ensureOut(len) {
    if (len <= outCap) return outPtr;
    if (outPtr) free_f64(outPtr, outCap);
    outPtr = alloc_f64(len);
    if (!outPtr) {
      outCap = 0;
      throw new Error("ridgehop_itm.wasm failed to allocate output buffer");
    }
    outCap = len;
    return outPtr;
  }

  function writeInput(elev) {
    const arr = elev instanceof Float64Array ? elev : Float64Array.from(elev);
    const ptr = ensureIn(arr.length);
    new Float64Array(memory.buffer, ptr, arr.length).set(arr);
    return { ptr, len: arr.length };
  }

  return {
    pathLoss(elev, stepM, hTxM, hRxM, fMhz, time = 0.9, situation = 0.5, n0 = 301.0, eps = 15.0, sgm = 0.005, climate = 5, vertical = true) {
      const { ptr, len } = writeInput(elev);
      const out = ensureOut(4);
      const rc = path_loss_f64(ptr, len, stepM, hTxM, hRxM, fMhz, time, situation, n0, eps, sgm, climate, vertical ? 1 : 0, out);
      checkRc(rc);
      const view = new Float64Array(memory.buffer, out, 4);
      return {
        loss_db: view[0],
        free_space_db: view[1],
        mode: MODES[view[2]] ?? "",
        warning: Math.trunc(view[3]),
      };
    },

    pathLossRadial(elev, stepM, hTxM, hRxM, fMhz, time = 0.9, situation = 0.5, n0 = 301.0, eps = 15.0, sgm = 0.005, climate = 5, vertical = true) {
      const { ptr, len } = writeInput(elev);
      if (len < 3) checkRc(-1);
      const nOut = len - 1;
      const out = ensureOut(nOut);
      const rc = path_loss_radial_f64(ptr, len, stepM, hTxM, hRxM, fMhz, time, situation, n0, eps, sgm, climate, vertical ? 1 : 0, out);
      checkRc(rc);
      return new Float64Array(memory.buffer, out, nOut).slice();
    },

    dispose() {
      if (inPtr) free_f64(inPtr, inCap);
      if (outPtr) free_f64(outPtr, outCap);
      inPtr = inCap = outPtr = outCap = 0;
    },
  };
}
