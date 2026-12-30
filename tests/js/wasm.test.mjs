import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { createWasmItm } from "../../docs/site/playground/wasm.js";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const WASM_PATH = path.join(ROOT, "docs/site/playground/wasm/ridgehop_itm.wasm");
const REF_PATH = path.join(ROOT, "tests/reference/reference.json");

const hasWasm = fs.existsSync(WASM_PATH);
if (!hasWasm && process.env.RIDGEHOP_REQUIRE_WASM === "1") {
  throw new Error(`missing ${WASM_PATH}; run scripts/build_web_map.sh first`);
}

test("ridgehop_itm.wasm matches tests/reference/reference.json", { skip: !hasWasm && "wasm not built" }, async () => {
  const bytes = fs.readFileSync(WASM_PATH);
  const { instance } = await WebAssembly.instantiate(bytes);
  const itm = createWasmItm(instance);
  try {
    const ref = JSON.parse(fs.readFileSync(REF_PATH, "utf8"));
    for (const item of ref.links) {
      const res = itm.pathLoss(item.elevation_m, item.step_m, item.height_a_m, item.height_b_m, item.frequency_mhz);
      assert.ok(
        Math.abs(res.loss_db - item.ntia_loss_db) < 0.01,
        `${item.name}: wasm ${res.loss_db} vs NTIA ${item.ntia_loss_db}`,
      );
      assert.equal(res.warning, item.splat_err, `${item.name}: warning`);
      assert.ok(res.free_space_db > 0, `${item.name}: free_space_db`);
      assert.ok(res.mode.length > 0, `${item.name}: mode`);
    }
  } finally {
    itm.dispose();
  }
});

test("ridgehop_itm.wasm pathLossRadial matches individual pathLoss calls and reuses memory", { skip: !hasWasm && "wasm not built" }, async () => {
  const bytes = fs.readFileSync(WASM_PATH);
  const { instance } = await WebAssembly.instantiate(bytes);
  const itm = createWasmItm(instance);
  try {
    const elev = Float64Array.from({ length: 61 }, (_, i) => 500 + 80 * Math.sin(i / 6));
    const radial = itm.pathLossRadial(elev, 50.0, 10.0, 2.0, 915.0);
    assert.equal(radial.length, elev.length - 1);
    assert.equal(radial[0], radial[1]);
    for (let k = 1; k < radial.length; k++) {
      const single = itm.pathLoss(elev.subarray(0, k + 2), 50.0, 10.0, 2.0, 915.0);
      assert.ok(Math.abs(radial[k] - single.loss_db) < 1e-12, `k=${k}: ${radial[k]} vs ${single.loss_db}`);
    }

    // Repeated calls must not grow WASM linear memory without bound.
    const memBefore = instance.exports.memory.buffer.byteLength;
    for (let i = 0; i < 200; i++) {
      itm.pathLossRadial(elev, 50.0, 10.0, 2.0, 915.0);
    }
    assert.equal(instance.exports.memory.buffer.byteLength, memBefore);

    // Validation errors match Python itm.py.
    assert.throws(() => itm.pathLoss([10, 20], 50.0, 2.0, 2.0, 915.0), /at least 3 points/);
    assert.throws(() => itm.pathLoss([10, 20, 30], 50.0, 2.0, 2.0, 10.0), /20 MHz and 20 GHz/);
  } finally {
    itm.dispose();
  }
});
