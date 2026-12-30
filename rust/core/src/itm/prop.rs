//! Core Longley-Rice / ITM propagation state and attenuation routines:
//! `qlrpfl`, `lrprop`, `adiff`, `aknfe`, `fht`, `alos`, `ascat`, `ahd`, `h0f`.
//!
//! Ported from `itmlogic` (MIT License) / NTIA ITM (public domain).

use super::complex::Complex;
use super::profile::{dlthx, hzns, zlsq1};

#[derive(Debug, Clone)]
pub(crate) struct Prop {
    pub hg: [f64; 2],
    pub wn: f64,
    pub ens: f64,
    pub gme: f64,
    pub zgnd: Complex,
    pub kwx: i32,
    pub klim: i32,
    pub klimx: i32,
    pub mdvar: i32,
    pub mdvarx: i32,
    pub lvar: i32,
    pub mdp: i32,

    pub dist: f64,
    pub dh: f64,
    pub he: [f64; 2],
    pub dl: [f64; 2],
    pub the: [f64; 2],

    pub dls: [f64; 2],
    pub dlsa: f64,
    pub dla: f64,
    pub tha: f64,
    pub wlos: i32,
    pub wscat: i32,
    pub dmin: f64,
    pub xae: f64,
    pub emd: f64,
    pub aed: f64,
    pub wis: f64,
    pub aref: f64,

    // adiff state
    pub qk: f64,
    pub wd1: f64,
    pub xd1: f64,
    pub afo: f64,
    pub aht: f64,
    pub xht: f64,

    // los state
    pub ak1: f64,
    pub ak2: f64,
    pub ael: f64,

    // scatter state
    pub ad: f64,
    pub rr: f64,
    pub etq: f64,
    pub h0s: f64,
    pub ascat1: f64,
    pub ems: f64,
    pub aes: f64,
    pub dx: f64,

    // avar state
    pub cv1: f64,
    pub cv2: f64,
    pub yv1: f64,
    pub yv2: f64,
    pub yv3: f64,
    pub csm1: f64,
    pub csm2: f64,
    pub ysm1: f64,
    pub ysm2: f64,
    pub ysm3: f64,
    pub csp1: f64,
    pub csp2: f64,
    pub ysp1: f64,
    pub ysp2: f64,
    pub ysp3: f64,
    pub csd1: f64,
    pub zd: f64,
    pub cfm1: f64,
    pub cfm2: f64,
    pub cfm3: f64,
    pub cfp1: f64,
    pub cfp2: f64,
    pub cfp3: f64,
    pub kdv: i32,
    pub ws: bool,
    pub wl: bool,
    pub gm: f64,
    pub gp: f64,
    pub dexa: f64,
    pub vmd: f64,
    pub sgtm: f64,
    pub sgtp: f64,
    pub sgtd: f64,
    pub tgtd: f64,
    pub sgl: f64,
    pub vs0: f64,
}

impl Prop {
    pub(crate) fn new(
        hg: [f64; 2],
        wn: f64,
        ens: f64,
        gme: f64,
        zgnd: Complex,
        climate: i32,
    ) -> Self {
        Self {
            hg,
            wn,
            ens,
            gme,
            zgnd,
            kwx: 0,
            klim: climate,
            klimx: climate,
            mdvar: 12,
            mdvarx: 12,
            lvar: 5,
            mdp: -1,
            dist: 0.0,
            dh: 0.0,
            he: [0.0; 2],
            dl: [0.0; 2],
            the: [0.0; 2],
            dls: [0.0; 2],
            dlsa: 0.0,
            dla: 0.0,
            tha: 0.0,
            wlos: 0,
            wscat: 0,
            dmin: 0.0,
            xae: 0.0,
            emd: 0.0,
            aed: 0.0,
            wis: 0.0,
            aref: 0.0,
            qk: 0.0,
            wd1: 0.0,
            xd1: 0.0,
            afo: 0.0,
            aht: 0.0,
            xht: 0.0,
            ak1: 0.0,
            ak2: 0.0,
            ael: 0.0,
            ad: 0.0,
            rr: 0.0,
            etq: 0.0,
            h0s: 0.0,
            ascat1: 0.0,
            ems: 0.0,
            aes: 0.0,
            dx: f64::INFINITY,
            cv1: 0.0,
            cv2: 0.0,
            yv1: 0.0,
            yv2: 0.0,
            yv3: 0.0,
            csm1: 0.0,
            csm2: 0.0,
            ysm1: 0.0,
            ysm2: 0.0,
            ysm3: 0.0,
            csp1: 0.0,
            csp2: 0.0,
            ysp1: 0.0,
            ysp2: 0.0,
            ysp3: 0.0,
            csd1: 0.0,
            zd: 0.0,
            cfm1: 0.0,
            cfm2: 0.0,
            cfm3: 0.0,
            cfp1: 0.0,
            cfp2: 0.0,
            cfp3: 0.0,
            kdv: 0,
            ws: false,
            wl: false,
            gm: 0.0,
            gp: 0.0,
            dexa: 0.0,
            vmd: 0.0,
            sgtm: 0.0,
            sgtp: 0.0,
            sgtd: 0.0,
            tgtd: 0.0,
            sgl: 0.0,
            vs0: 0.0,
        }
    }
}

#[inline]
fn aknfe(v2: f64) -> f64 {
    if v2 < 5.76 {
        let v = if v2 <= 0.0 { 0.00001 } else { v2 };
        6.02 + 9.11 * v.sqrt() - 1.27 * v
    } else {
        12.953 + 4.343 * v2.ln()
    }
}

fn fht(x: f64, pk: f64) -> f64 {
    if x < 200.0 {
        let w = -pk.ln();
        if pk < 1e-5 || x * w.powi(3) > 5495.0 {
            let mut val = -117.0;
            if x > 1.0 {
                val += 17.372 * x.ln();
            }
            val
        } else {
            2.5e-5 * x * x / pk - 8.686 * w - 15.0
        }
    } else {
        let mut val = 0.05751 * x - 4.343 * x.ln();
        if x < 2000.0 {
            let w = 0.0134 * x * (-0.005 * x).exp();
            val = (1.0 - w) * val + w * (17.372 * x.ln() - 117.0);
        }
        val
    }
}

fn adiff(d: f64, prop: &mut Prop) -> f64 {
    const THIRD: f64 = 1.0 / 3.0;

    if d == 0.0 {
        let mut q = prop.hg[0] * prop.hg[1];
        prop.qk = prop.he[0] * prop.he[1] - q;
        if prop.mdp < 0 {
            q += 10.0;
        }
        prop.wd1 = (1.0 + prop.qk / q).sqrt();
        prop.xd1 = prop.dla + prop.tha / prop.gme;

        let mut q = (1.0 - 0.8 * (-prop.dlsa / 50e3).exp()) * prop.dh;
        q = 0.78 * q * (-(q / 16.0).powf(0.25)).exp();
        prop.afo =
            15.0_f64.min(2.171 * (1.0 + 4.77e-4 * prop.hg[0] * prop.hg[1] * prop.wn * q).ln());

        prop.qk = 1.0 / prop.zgnd.norm();
        prop.aht = 20.0;
        prop.xht = 0.0;

        for j in 0..2 {
            let a = 0.5 * prop.dl[j] * prop.dl[j] / prop.he[j];
            let wa = (a * prop.wn).powf(THIRD);
            let pk = prop.qk / wa;
            let q = (1.607 - pk) * 151.0 * wa * prop.dl[j] / a;
            prop.xht += q;
            prop.aht += fht(q, pk);
        }
        0.0
    } else {
        let th = prop.tha + d * prop.gme;
        let ds = d - prop.dla;
        let q = 0.0795775 * prop.wn * ds * th * th;

        let ke =
            aknfe(q * prop.dl[0] / (ds + prop.dl[0])) + aknfe(q * prop.dl[1] / (ds + prop.dl[1]));

        let a = ds / th;
        let wa = (a * prop.wn).powf(THIRD);
        let pk = prop.qk / wa;
        let q = (1.607 - pk) * 151.0 * wa * th + prop.xht;
        let ar = 0.05751 * q - 4.343 * q.ln() - prop.aht;

        let q = (prop.wd1 + prop.xd1 / d)
            * ((1.0 - 0.8 * (-d / 50e3).exp()) * prop.dh * prop.wn).min(6283.2);
        let wd = 25.1 / (25.1 + q.sqrt());
        ar * wd + (1.0 - wd) * ke + prop.afo
    }
}

#[allow(clippy::approx_constant)]
fn alos(d: f64, prop: &Prop) -> f64 {
    let q = (1.0 - 0.8 * (-d / 50e3).exp()) * prop.dh;
    let s = 0.78 * q * (-(q / 16.0).powf(0.25)).exp();
    let q = prop.he[0] + prop.he[1];
    let sps = q / (d * d + q * q).sqrt();

    let sps_c = Complex::new(sps, 0.0);
    let mut r = sps_c
        .sub(prop.zgnd)
        .div(sps_c.add(prop.zgnd))
        .scale((-(10.0_f64.min(prop.wn * s * sps))).exp());

    let q = r.norm_sqr();
    if q < 0.25 || q < sps {
        r = r.scale((sps / q).sqrt());
    }

    let alos1 = prop.emd * d + prop.aed;
    let mut q = prop.wn * prop.he[0] * prop.he[1] * 2.0 / d;
    if q > 1.57 {
        q = 3.14 - 2.4649 / q;
    }

    let sum = Complex::new(q.cos(), -q.sin()).add(r);
    (-4.343 * sum.norm_sqr().ln() - alos1) * prop.wis + alos1
}

#[inline]
fn ahd(td: f64) -> f64 {
    const A: [f64; 3] = [133.4, 104.6, 71.8];
    const B: [f64; 3] = [0.332e-3, 0.212e-3, 0.157e-3];
    const C: [f64; 3] = [-4.343, -1.086, 2.171];
    let i = if td <= 10e3 {
        0
    } else if td <= 70e3 {
        1
    } else {
        2
    };
    A[i] + B[i] * td + C[i] * td.ln()
}

fn h0f(r: f64, et: f64) -> f64 {
    const A: [f64; 5] = [25.0, 80.0, 177.0, 395.0, 705.0];
    const B: [f64; 5] = [24.0, 45.0, 68.0, 80.0, 105.0];

    let it_raw = et.floor() as isize;
    let (it, q) = if it_raw <= 0 {
        (1usize, 0.0)
    } else if it_raw >= 5 {
        (5usize, 0.0)
    } else {
        (it_raw as usize, et - it_raw as f64)
    };

    let x = (1.0 / r).powi(2);
    let mut val = 4.343 * ((A[it - 1] * x + B[it - 1]) * x + 1.0).ln();
    if q != 0.0 {
        val = (1.0 - q) * val + q * 4.343 * ((A[it] * x + B[it]) * x + 1.0).ln();
    }
    val
}

#[allow(clippy::approx_constant)]
fn ascat(d: f64, prop: &mut Prop) {
    let h0 = if prop.h0s > 15.0 {
        prop.h0s
    } else {
        let th = prop.the[0] + prop.the[1] + d * prop.gme;
        let r2_base = 2.0 * prop.wn * th;
        let r1 = r2_base * prop.he[0];
        let r2 = r2_base * prop.he[1];

        if r1 < 0.2 && r2 < 0.2 {
            prop.ascat1 = 1001.0;
        }

        let ss_raw = (d - prop.ad) / (d + prop.ad);
        let q = (prop.rr / ss_raw).clamp(0.1, 10.0);
        let ss = ss_raw.max(0.1);
        let z0 = (d - prop.ad) * (d + prop.ad) * th * 0.25 / d;
        let et = (prop.etq * (-(1.7_f64.min(z0 / 8.0e3)).powi(6)).exp() + 1.0) * z0 / 1.7556e3;
        let ett = et.max(1.0);

        let mut h0 = (h0f(r1, ett) + h0f(r2, ett)) * 0.5;
        h0 += h0.min((1.38 - ett.ln()) * ss.ln() * q.ln() * 0.49);
        h0 = h0.max(0.0);

        if et < 1.0 {
            h0 = et * h0
                + (1.0 - et)
                    * 4.343
                    * (((1.0 + 1.4142 / r1) * (1.0 + 1.4142 / r2)).powi(2) * (r1 + r2)
                        / (r1 + r2 + 2.8284))
                        .ln();
        }
        if h0 > 15.0 && prop.h0s >= 0.0 {
            h0 = prop.h0s;
        }
        if prop.ascat1 != 1001.0 {
            prop.h0s = h0;
        }
        h0
    };

    let th = prop.tha + d * prop.gme;
    prop.ascat1 = ahd(th * d) + 4.343 * (47.7 * prop.wn * th.powi(4)).ln()
        - 0.1 * (prop.ens - 301.0) * (-th * d / 40e3).exp()
        + h0;
}

fn lrprop(d: f64, prop: &mut Prop) {
    const THIRD: f64 = 1.0 / 3.0;

    if prop.mdp != 0 {
        prop.dls = [
            (2.0 * prop.he[0] / prop.gme).sqrt(),
            (2.0 * prop.he[1] / prop.gme).sqrt(),
        ];
        prop.dlsa = prop.dls[0] + prop.dls[1];
        prop.dla = prop.dl[0] + prop.dl[1];
        prop.tha = (prop.the[0] + prop.the[1]).max(-prop.dla * prop.gme);
        prop.wlos = 0;
        prop.wscat = 0;

        if prop.wn < 0.838 || prop.wn > 210.0 {
            prop.kwx = prop.kwx.max(1);
        }
        if prop.hg[0] < 1.0 || prop.hg[0] > 1000.0 {
            prop.kwx = prop.kwx.max(1);
        }
        if prop.hg[1] < 1.0 || prop.hg[1] > 1000.0 {
            prop.kwx = prop.kwx.max(1);
        }
        // Note: matches itmlogic lrprop.py line 65 (dl[1] > 3 * dls[0]).
        if prop.the[0].abs() > 0.2
            || prop.dl[0] < 0.1 * prop.dls[0]
            || prop.dl[1] > 3.0 * prop.dls[0]
        {
            prop.kwx = prop.kwx.max(3);
        }
        if prop.the[1].abs() > 0.2
            || prop.dl[1] < 0.1 * prop.dls[1]
            || prop.dl[1] > 3.0 * prop.dls[1]
        {
            prop.kwx = prop.kwx.max(3);
        }
        if prop.ens < 250.0
            || prop.ens > 400.0
            || prop.gme < 75e-9
            || prop.gme > 250e-9
            || prop.zgnd.re < prop.zgnd.im.abs()
            || prop.wn < 0.419
            || prop.wn > 420.0
        {
            prop.kwx = 4;
        }
        if prop.hg[0] < 0.5 || prop.hg[0] > 3000.0 || prop.hg[1] < 0.5 || prop.hg[1] > 3000.0 {
            prop.kwx = 4;
        }

        prop.dmin = (prop.he[0] - prop.he[1]).abs() / 0.2;
        adiff(0.0, prop);
        prop.xae = (prop.wn * prop.gme * prop.gme).powf(-THIRD);
        let d3 = prop.dlsa.max(1.3787 * prop.xae + prop.dla);
        let d4 = d3 + 2.7574 * prop.xae;
        let a3 = adiff(d3, prop);
        let a4 = adiff(d4, prop);
        prop.emd = (a4 - a3) / (d4 - d3);
        prop.aed = a3 - prop.emd * d3;
        prop.wis = 0.021 / (0.021 + prop.wn * prop.dh / 10e3_f64.max(prop.dlsa));
        prop.ascat1 = 0.0;
    }

    if prop.mdp >= 0 {
        prop.mdp = 0;
        prop.dist = d;
    }

    if prop.dist > 0.0 {
        if prop.dist > 1000e3 {
            prop.kwx = prop.kwx.max(1);
        }
        if prop.dist < prop.dmin {
            prop.kwx = prop.kwx.max(3);
        }
        if prop.dist < 1e3 || prop.dist > 2000e3 {
            prop.kwx = 4;
        }
    }

    if prop.dist < prop.dlsa && prop.wlos == 0 {
        let d2 = prop.dlsa;
        let a2 = prop.aed + d2 * prop.emd;
        let mut d0 = 1.908 * prop.wn * prop.he[0] * prop.he[1];
        let d1 = if prop.aed >= 0.0 {
            d0 = d0.min(0.5 * prop.dla);
            d0 + 0.25 * (prop.dla - d0)
        } else {
            (-prop.aed / prop.emd).max(0.25 * prop.dla)
        };
        let a1 = alos(d1, prop);
        let mut wq = false;
        if d0 < d1 {
            let a0 = alos(d0, prop);
            let q = (d2 / d0).ln();
            prop.ak2 = (((d2 - d0) * (a1 - a0) - (d1 - d0) * (a2 - a0))
                / ((d2 - d0) * (d1 / d0).ln() - (d1 - d0) * q))
                .max(0.0);
            wq = prop.aed >= 0.0 || prop.ak2 > 0.0;
            if wq {
                prop.ak1 = (a2 - a0 - prop.ak2 * q) / (d2 - d0);
                if prop.ak1 < 0.0 {
                    prop.ak1 = 0.0;
                    prop.ak2 = (a2 - a0).max(0.0) / q;
                    if prop.ak2 == 0.0 {
                        prop.ak1 = prop.emd;
                    }
                }
            }
        }
        if !wq {
            prop.ak1 = (a2 - a1).max(0.0) / (d2 - d1);
            prop.ak2 = 0.0;
            if prop.ak1 == 0.0 {
                prop.ak1 = prop.emd;
            }
        }
        prop.ael = a2 - prop.ak1 * d2 - prop.ak2 * d2.ln();
        prop.wlos = 1;
        if prop.dist > 0.0 {
            prop.aref = prop.ael + prop.ak1 * prop.dist + prop.ak2 * prop.dist.ln();
        }
    }

    if prop.dist <= 0.0 || prop.dist >= prop.dlsa {
        if prop.wscat == 0 {
            prop.ad = prop.dl[0] - prop.dl[1];
            prop.rr = prop.he[1] / prop.he[0];
            if prop.ad < 0.0 {
                prop.ad = -prop.ad;
                prop.rr = 1.0 / prop.rr;
            }
            prop.etq = (5.67e-6 * prop.ens - 2.32e-3) * prop.ens + 0.031;
            prop.h0s = -15.0;

            let d5 = prop.dla + 200e3;
            let d6 = d5 + 200e3;
            ascat(d6, prop);
            let a6 = prop.ascat1;
            ascat(d5, prop);
            let a5 = prop.ascat1;

            if a5 < 1000.0 {
                prop.ems = (a6 - a5) / 200e3;
                prop.dx = prop
                    .dlsa
                    .max(prop.dla + 0.3 * prop.xae * (47.7 * prop.wn).ln())
                    .max((a5 - prop.aed - prop.ems * d5) / (prop.emd - prop.ems));
                prop.aes = (prop.emd - prop.ems) * prop.dx + prop.aed;
            } else {
                prop.ems = prop.emd;
                prop.aes = prop.aed;
                prop.dx = 10e6;
            }
            prop.wscat = 1;
        }

        prop.aref = if prop.dist > prop.dx {
            prop.aes + prop.ems * prop.dist
        } else {
            prop.aed + prop.emd * prop.dist
        };
    }

    prop.aref = prop.aref.max(0.0);
}

/// Point-to-point preparatory routine (`qlrpfl`).
pub(crate) fn qlrpfl(elev: &[f64], step_m: f64, prop: &mut Prop, scratch: &mut Vec<f64>) {
    let n = elev.len() - 1;
    prop.dist = n as f64 * step_m;
    let (the, dl) = hzns(elev, step_m, prop.dist, prop.hg, prop.gme);
    prop.the = the;
    prop.dl = dl;

    let xl0 = (15.0 * prop.hg[0]).min(0.1 * prop.dl[0]);
    let xl1 = prop.dist - (15.0 * prop.hg[1]).min(0.1 * prop.dl[1]);

    prop.dh = dlthx(elev, step_m, xl0, xl1, scratch);

    if prop.dl[0] + prop.dl[1] >= 1.5 * prop.dist {
        let (za, zb) = zlsq1(elev, step_m, xl0, xl1);
        // Note: matches itmlogic qlrpfl.py line 43 (`pfl[np + 1]` == `elev[n - 1]`).
        prop.he = [
            prop.hg[0] + (elev[0] - za).max(0.0),
            prop.hg[1] + (elev[n - 1] - zb).max(0.0),
        ];

        for j in 0..2 {
            prop.dl[j] = (2.0 * prop.he[j] / prop.gme).sqrt()
                * (-0.07 * (prop.dh / prop.he[j].max(5.0)).sqrt()).exp();
        }
        let q = prop.dl[0] + prop.dl[1];
        if q <= prop.dist {
            let scale = (prop.dist / q).powi(2);
            for j in 0..2 {
                prop.he[j] *= scale;
                prop.dl[j] = (2.0 * prop.he[j] / prop.gme).sqrt()
                    * (-0.07 * (prop.dh / prop.he[j].max(5.0)).sqrt()).exp();
            }
        }
        for j in 0..2 {
            let q = (2.0 * prop.he[j] / prop.gme).sqrt();
            prop.the[j] = (0.65 * prop.dh * (q / prop.dl[j] - 1.0) - 2.0 * prop.he[j]) / q;
        }
    } else {
        let (za, _) = zlsq1(elev, step_m, xl0, 0.9 * prop.dl[0]);
        let (_, zb) = zlsq1(elev, step_m, prop.dist - 0.9 * prop.dl[1], xl1);
        prop.he = [
            prop.hg[0] + (elev[0] - za).max(0.0),
            prop.hg[1] + (elev[n] - zb).max(0.0),
        ];
    }

    prop.mdp = -1;
    prop.lvar = prop.lvar.max(3);
    if prop.mdvarx >= 0 {
        prop.mdvar = prop.mdvarx;
        prop.lvar = prop.lvar.max(4);
    }
    if prop.klimx > 0 {
        prop.klim = prop.klimx;
        prop.lvar = 5;
    }

    lrprop(0.0, prop);
}
