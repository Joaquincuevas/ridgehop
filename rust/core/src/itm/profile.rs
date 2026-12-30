//! Terrain profile analysis subroutines: horizons (`hzns`), linear least-squares (`zlsq1`)
//! and interdecile terrain irregularity (`dlthx`).
//!
//! Ported from `itmlogic` (MIT License) / NTIA ITM (public domain).

/// Find horizon takeoff angles `the` and horizon distances `dl` for a terrain profile.
pub(crate) fn hzns(
    elev: &[f64],
    step_m: f64,
    dist: f64,
    hg: [f64; 2],
    gme: f64,
) -> ([f64; 2], [f64; 2]) {
    let n = elev.len() - 1;
    let za = elev[0] + hg[0];
    let zb = elev[n] + hg[1];
    let qc = 0.5 * gme;
    let q = qc * dist;
    let slope = (zb - za) / dist;
    let mut the = [slope - q, -slope - q];
    let mut dl = [dist, dist];

    if n >= 2 {
        let mut sa = 0.0;
        let mut sb = dist;
        let mut wq = true;
        for &z in &elev[1..n] {
            sa += step_m;
            sb -= step_m;
            let q0 = z - (qc * sa + the[0]) * sa - za;
            if q0 > 0.0 {
                the[0] += q0 / sa;
                dl[0] = sa;
                wq = false;
            }
            if !wq {
                let q1 = z - (qc * sb + the[1]) * sb - zb;
                if q1 > 0.0 {
                    the[1] += q1 / sb;
                    dl[1] = sb;
                }
            }
        }
    }

    (the, dl)
}

/// Linear least-squares fit to `elev` between horizontal distances `x1` and `x2`.
/// Returns interpolated heights `(z0, zn)` at distance `0` and `n * step_m`.
pub(crate) fn zlsq1(elev: &[f64], step_m: f64, x1: f64, x2: f64) -> (f64, f64) {
    let n_total = (elev.len() - 1) as isize;
    let xn = n_total as f64;

    let mut xa = (x1 / step_m).max(0.0) as isize;
    let mut xb = n_total - (xn - x2 / step_m).max(0.0) as isize;

    if xb <= xa {
        xa = (xa - 1).max(0);
        xb = n_total - (n_total - xb + 1).max(0);
    }

    let mut ja = xa as usize;
    let jb = xb as usize;
    let span = jb - ja;
    let xa_f = (xb - xa) as f64;
    let mut x = -0.5 * xa_f;
    let xb_f = xb as f64 + x;

    let mut a = 0.5 * (elev[ja] + elev[jb]);
    let mut b = 0.5 * (elev[ja] - elev[jb]) * x;

    for _ in 2..=span {
        ja += 1;
        x += 1.0;
        let z = elev[ja];
        a += z;
        b += z * x;
    }

    a = if xa_f != 0.0 { a / xa_f } else { 0.0 };
    b = b * 12.0 / ((xa_f * xa_f + 2.0) * xa_f);

    let z0 = a - b * xb_f;
    let zn = a + b * (xn - xb_f);
    (z0, zn)
}

/// Return the `ir`-th element (0-based) when `vals` is sorted in descending order.
fn qtile(vals: &mut [f64], ir: usize) -> f64 {
    vals.select_nth_unstable_by(ir, |a, b| b.total_cmp(a));
    vals[ir]
}

/// Interdecile terrain irregularity `delta_h` between horizontal positions `x1` and `x2`.
pub(crate) fn dlthx(elev: &[f64], step_m: f64, x1: f64, x2: f64, scratch: &mut Vec<f64>) -> f64 {
    let np = elev.len() - 1;
    let mut xa = x1 / step_m;
    let mut xb = x2 / step_m;

    if xb - xa < 2.0 {
        return 0.0;
    }

    let ka = ((0.1 * (xb - xa + 8.0)) as usize).clamp(4, 25);
    let n = 10 * ka - 5;
    let kb = n - ka + 1;
    let sn = (n - 1) as f64;
    xb = (xb - xa) / sn;

    let mut k = (xa + 1.0) as isize;
    xa -= k as f64;

    scratch.clear();
    scratch.reserve(n);

    for _ in 0..n {
        while xa > 0.0 && k < np as isize {
            xa -= 1.0;
            k += 1;
        }
        let val = if k >= 1 && (k as usize) <= np {
            let ku = k as usize;
            elev[ku] + (elev[ku] - elev[ku - 1]) * xa
        } else {
            elev[np] + (elev[np] - elev[np - 1]) * xa
        };
        scratch.push(val);
        xa += xb;
    }

    let (mut z0, z1) = zlsq1(scratch, 1.0, 0.0, sn);
    let slope = (z1 - z0) / sn;
    for v in scratch.iter_mut() {
        *v -= z0;
        z0 += slope;
    }

    let q_hi = qtile(scratch, ka - 1);
    let q_lo = qtile(scratch, kb - 1);
    (q_hi - q_lo) / (1.0 - 0.8 * (-(x2 - x1) / 50e3).exp())
}
