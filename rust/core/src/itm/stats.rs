//! ITM variability statistics: `qerfi`, `curv`, and `avar`.
//!
//! Ported from `itmlogic` (MIT License) / NTIA ITM (public domain).

use super::prop::Prop;

/// Inverse of the standard normal complementary probability `Q(x) = q` (Hastings approximation).
/// Matches `itmlogic.misc.qerfi.qerfi` (rounded to 4 decimal places).
pub(crate) fn qerfi(q: f64) -> f64 {
    const C0: f64 = 2.515_516_698;
    const C1: f64 = 0.802_853;
    const C2: f64 = 0.010_328;
    const D1: f64 = 1.432_788;
    const D2: f64 = 0.189_269;
    const D3: f64 = 0.001_308;

    let x = 0.5 - q;
    let t = (0.5 - x.abs()).max(0.000_001);
    let w = (-2.0 * t.ln()).sqrt();
    let mut val = w - ((C2 * w + C1) * w + C0) / (((D3 * w + D2) * w + D1) * w + 1.0);
    if x < 0.0 {
        val = -val;
    }
    (val * 10_000.0).round_ties_even() / 10_000.0
}

#[inline]
fn curv(c1: f64, c2: f64, x1: f64, x2: f64, x3: f64, de: f64) -> f64 {
    let a = (de - x2) / x3;
    let b = (de / x1).powi(2);
    (c1 + c2 / (1.0 + a * a)) * b / (1.0 + b)
}

/// Quantile of attenuation from `lrprop` output for standard normal deviates `(zzt, zzl, zzc)`.
pub(crate) fn avar(zzt: f64, zzl: f64, zzc: f64, prop: &mut Prop) -> f64 {
    const THIRD: f64 = 1.0 / 3.0;
    const BV1: [f64; 7] = [-9.67, -0.62, 1.26, -9.21, -0.62, -0.39, 3.15];
    const BV2: [f64; 7] = [12.7, 9.19, 15.5, 9.05, 9.19, 2.86, 857.9];
    const XV1: [f64; 7] = [
        144.9e3, 228.9e3, 262.6e3, 84.1e3, 228.9e3, 141.7e3, 2222.0e3,
    ];
    const XV2: [f64; 7] = [
        190.3e3, 205.2e3, 185.2e3, 101.1e3, 205.2e3, 315.9e3, 164.8e3,
    ];
    const XV3: [f64; 7] = [133.8e3, 143.6e3, 99.8e3, 98.6e3, 143.6e3, 167.4e3, 116.3e3];
    const BSM1: [f64; 7] = [2.13, 2.66, 6.11, 1.98, 2.68, 6.86, 8.51];
    const BSM2: [f64; 7] = [159.5, 7.67, 6.65, 13.11, 7.16, 10.38, 169.8];
    const XSM1: [f64; 7] = [762.2e3, 100.4e3, 138.2e3, 139.1e3, 93.7e3, 187.8e3, 609.8e3];
    const XSM2: [f64; 7] = [
        123.6e3, 172.5e3, 242.2e3, 132.7e3, 186.8e3, 169.6e3, 119.9e3,
    ];
    const XSM3: [f64; 7] = [94.5e3, 136.4e3, 178.6e3, 193.5e3, 133.5e3, 108.9e3, 106.6e3];
    const BSP1: [f64; 7] = [2.11, 6.87, 10.08, 3.68, 4.75, 8.58, 8.43];
    const BSP2: [f64; 7] = [102.3, 15.53, 9.60, 159.3, 8.12, 13.97, 8.19];
    const XSP1: [f64; 7] = [636.9e3, 138.7e3, 165.3e3, 464.4e3, 93.2e3, 216.0e3, 136.2e3];
    const XSP2: [f64; 7] = [134.8e3, 143.7e3, 225.7e3, 93.1e3, 135.9e3, 152.0e3, 188.5e3];
    const XSP3: [f64; 7] = [95.6e3, 98.6e3, 129.7e3, 94.2e3, 113.4e3, 122.7e3, 122.9e3];
    const BSD1: [f64; 7] = [1.224, 0.801, 1.380, 1.000, 1.224, 1.518, 1.518];
    const BZD1: [f64; 7] = [1.282, 2.161, 1.282, 20.0, 1.282, 1.282, 1.282];
    const BFM1: [f64; 7] = [1.0, 1.0, 1.0, 1.0, 0.92, 1.0, 1.0];
    const BFM2: [f64; 7] = [0.0, 0.0, 0.0, 0.0, 0.25, 0.0, 0.0];
    const BFM3: [f64; 7] = [0.0, 0.0, 0.0, 0.0, 1.77, 0.0, 0.0];
    const BFP1: [f64; 7] = [1.0, 0.93, 1.0, 0.93, 0.93, 1.0, 1.0];
    const BFP2: [f64; 7] = [0.0, 0.31, 0.0, 0.19, 0.31, 0.0, 0.0];
    const BFP3: [f64; 7] = [0.0, 2.00, 0.0, 1.79, 2.00, 0.0, 0.0];

    const RT: f64 = 7.8;
    const RL: f64 = 24.0;

    if prop.lvar > 0 {
        if prop.lvar > 4 {
            if prop.klim <= 0 || prop.klim > 7 {
                prop.klim = 5;
                prop.kwx = prop.kwx.max(2);
            }
            let k = (prop.klim - 1) as usize;
            prop.cv1 = BV1[k];
            prop.cv2 = BV2[k];
            prop.yv1 = XV1[k];
            prop.yv2 = XV2[k];
            prop.yv3 = XV3[k];
            prop.csm1 = BSM1[k];
            prop.csm2 = BSM2[k];
            prop.ysm1 = XSM1[k];
            prop.ysm2 = XSM2[k];
            prop.ysm3 = XSM3[k];
            prop.csp1 = BSP1[k];
            prop.csp2 = BSP2[k];
            prop.ysp1 = XSP1[k];
            prop.ysp2 = XSP2[k];
            prop.ysp3 = XSP3[k];
            prop.csd1 = BSD1[k];
            prop.zd = BZD1[k];
            prop.cfm1 = BFM1[k];
            prop.cfm2 = BFM2[k];
            prop.cfm3 = BFM3[k];
            prop.cfp1 = BFP1[k];
            prop.cfp2 = BFP2[k];
            prop.cfp3 = BFP3[k];
        }

        if prop.lvar > 3 {
            prop.kdv = prop.mdvar;
            prop.ws = prop.kdv >= 20;
            if prop.ws {
                prop.kdv -= 20;
            }
            prop.wl = prop.kdv >= 10;
            if prop.wl {
                prop.kdv -= 10;
            }
            if prop.kdv < 0 || prop.kdv > 3 {
                prop.kdv = 0;
                prop.kwx = prop.kwx.max(2);
            }
        }

        if prop.lvar > 2 {
            let q = (0.133 * prop.wn).ln();
            prop.gm = prop.cfm1 + prop.cfm2 / ((prop.cfm3 * q).powi(2) + 1.0);
            prop.gp = prop.cfp1 + prop.cfp2 / ((prop.cfp3 * q).powi(2) + 1.0);
        }

        if prop.lvar > 1 {
            prop.dexa = (18e6 * prop.he[0]).sqrt()
                + (18e6 * prop.he[1]).sqrt()
                + (575.7e12 / prop.wn).powf(THIRD);
        }

        let de = if prop.dist < prop.dexa {
            130e3 * prop.dist / prop.dexa
        } else {
            130e3 + prop.dist - prop.dexa
        };

        prop.vmd = curv(prop.cv1, prop.cv2, prop.yv1, prop.yv2, prop.yv3, de);
        prop.sgtm = curv(prop.csm1, prop.csm2, prop.ysm1, prop.ysm2, prop.ysm3, de) * prop.gm;
        prop.sgtp = curv(prop.csp1, prop.csp2, prop.ysp1, prop.ysp2, prop.ysp3, de) * prop.gp;
        prop.sgtd = prop.sgtp * prop.csd1;
        prop.tgtd = (prop.sgtp - prop.sgtd) * prop.zd;

        prop.sgl = if prop.wl {
            0.0
        } else {
            let q = (1.0 - 0.8 * (-prop.dist / 50e3).exp()) * prop.dh * prop.wn;
            10.0 * q / (q + 13.0)
        };

        prop.vs0 = if prop.ws {
            0.0
        } else {
            (5.0 + 3.0 * (-de / 100e3).exp()).powi(2)
        };

        prop.lvar = 0;
    }

    let mut zt = zzt;
    let mut zl = zzl;
    let zc = zzc;

    if prop.kdv == 0 {
        zt = zc;
        zl = zc;
    } else if prop.kdv == 1 {
        zl = zc;
    } else if prop.kdv == 2 {
        zl = zt;
    }

    if zt.abs() > 3.10 || zl.abs() > 3.10 || zc.abs() > 3.10 {
        prop.kwx = prop.kwx.max(1);
    }

    let sgt = if zt < 0.0 {
        prop.sgtm
    } else if zt <= prop.zd {
        prop.sgtp
    } else {
        prop.sgtd + prop.tgtd / zt
    };

    let vs =
        prop.vs0 + (sgt * zt).powi(2) / (RT + zc * zc) + (prop.sgl * zl).powi(2) / (RL + zc * zc);

    let (yr, sgc) = if prop.kdv == 0 {
        (0.0, (sgt * sgt + prop.sgl * prop.sgl + vs).sqrt())
    } else if prop.kdv == 1 {
        (sgt * zt, (prop.sgl * prop.sgl + vs).sqrt())
    } else if prop.kdv == 2 {
        ((sgt * sgt + prop.sgl * prop.sgl).sqrt() * zt, vs.sqrt())
    } else {
        (sgt * zt + prop.sgl * zl, vs.sqrt())
    };

    let mut out = prop.aref - prop.vmd - yr - sgc * zc;
    if out < 0.0 {
        out = out * (29.0 - out) / (29.0 - 10.0 * out);
    }
    out
}
