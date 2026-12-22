// Landing page motion and live data. Everything here is progressive: without JavaScript the page reads in full, and
// under prefers-reduced-motion it shows the final state with no boot screen, scrambling or animation loops.
(() => {
  const REPO = "Joaquincuevas/ridgehop";
  const home = document.querySelector(".rh-home");
  if (!home) return;
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fine = window.matchMedia("(pointer: fine)").matches;
  const small = window.matchMedia("(max-width: 960px)").matches;
  const GLYPHS = "▒░▓<>/\\[]_|#=+*";

  // ---------- text scramble ----------
  const scrambling = new WeakMap();
  const scramble = (el, text, ms = 700) => {
    if (calm) { el.textContent = text; return; }
    cancelAnimationFrame(scrambling.get(el));
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / ms);
      let out = "";
      for (let i = 0; i < text.length; i++) {
        const c = text[i];
        if (c === " " || c === "\n" || i / text.length < k * 1.25 - 0.25) out += c;
        else out += GLYPHS[(Math.random() * GLYPHS.length) | 0];
      }
      el.textContent = out;
      if (k < 1) scrambling.set(el, requestAnimationFrame(step));
      else el.textContent = text;
    };
    scrambling.set(el, requestAnimationFrame(step));
  };

  document.querySelectorAll("[data-scramble]").forEach((el) => {
    const text = el.textContent;
    el.addEventListener("mouseenter", () => scramble(el, text, 450));
  });

  // Hero notes: several lines each, glitching back in now and then.
  const notes = [...document.querySelectorAll("[data-rotate]")].map((el) => {
    const text = el.dataset.rotate.split("|").join("\n");
    el.textContent = text;
    return { el, text };
  });

  // ---------- clock ----------
  const clock = document.querySelector("[data-rh-clock]");
  const pad = (n, w = 2) => String(n).padStart(w, "0");
  const tick = () => {
    const d = new Date();
    if (clock) clock.textContent = `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}.${pad(d.getUTCMilliseconds(), 3)}`;
  };
  tick();
  if (!calm) setInterval(tick, 47); else setInterval(tick, 1000);

  // ---------- split headings into words ----------
  document.querySelectorAll(".rh-split").forEach((el) => {
    const words = el.textContent.trim().split(/\s+/);
    el.textContent = "";
    words.forEach((w, i) => {
      const outer = document.createElement("span");
      outer.className = "w";
      const inner = document.createElement("span");
      inner.textContent = w;
      outer.style.setProperty("--d", String(i));
      outer.appendChild(inner);
      el.appendChild(outer);
      if (i < words.length - 1) el.appendChild(document.createTextNode(" "));
    });
    el.querySelectorAll(".w > span").forEach((s, i) => s.style.setProperty("--d", String(i)));
  });
  document.querySelectorAll(".rh-rows").forEach((ul) => ul.querySelectorAll("li").forEach((li, i) => li.style.setProperty("--d", String(i))));

  // ---------- count up ----------
  const minus = (s) => s.replace("-", "−");
  const countUp = (el, end, dec = 0, ms = 1300) => {
    const fmt = (n) => minus(Number(n).toLocaleString("en", { minimumFractionDigits: dec, maximumFractionDigits: dec }));
    if (calm || !Number.isFinite(end)) { el.textContent = fmt(end); return; }
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / ms);
      el.textContent = fmt(end * (1 - Math.pow(1 - k, 4)));
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  };

  // ---------- typewriter ----------
  const typeIn = (box) => {
    const code = box.querySelector("[data-type-src]");
    if (!code || calm) return;
    const text = code.textContent;
    code.textContent = "";
    const caret = document.createElement("span");
    caret.className = "rh-caret";
    code.after(caret);
    let i = 0;
    const step = () => {
      i = Math.min(text.length, i + (i < 120 ? 2 : 5));
      code.textContent = text.slice(0, i);
      if (i < text.length) setTimeout(step, i < 120 ? 28 : 12);
    };
    step();
  };

  // ---------- reveal on scroll ----------
  const onIn = (el) => {
    el.classList.add("is-in");
    if (el.matches("[data-scramble-in]")) scramble(el, el.dataset.text || el.textContent, 800);
    if (el.matches("[data-type]")) typeIn(el);
    el.querySelectorAll("[data-count]").forEach((c) => countUp(c, Number(c.dataset.count), Number(c.dataset.dec || 0)));
  };
  const targets = document.querySelectorAll(".rh-split, .rh-rows, .rh-avatars, .rh-terrain, .rh-verdicts, [data-type], [data-scramble-in]");
  if (!calm && "IntersectionObserver" in window) {
    home.classList.add("rh-js");
    document.querySelectorAll("[data-scramble-in]").forEach((el) => { el.dataset.text = el.textContent; });
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { onIn(e.target); io.unobserve(e.target); }
    }), { threshold: 0.15, rootMargin: "0px 0px -6% 0px" });
    targets.forEach((el) => io.observe(el));
    // A clip-path hides an element from IntersectionObserver, so watch the parent of each clipped reveal instead.
    const reveals = new Map();
    document.querySelectorAll(".rh-reveal").forEach((el) => reveals.set(el.parentElement, el));
    const io2 = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { reveals.get(e.target).classList.add("is-in"); io2.unobserve(e.target); }
    }), { threshold: 0.15 });
    reveals.forEach((_, parent) => io2.observe(parent));
  } else {
    targets.forEach((el) => el.classList.add("is-in"));
    document.querySelectorAll(".rh-reveal").forEach((el) => el.classList.add("is-in"));
  }

  // ---------- boot screen ----------
  let ready = false;
  let t0 = performance.now();
  const startHero = () => {
    if (ready) return;
    ready = true;
    t0 = performance.now();
    home.classList.add("is-ready");
    notes.forEach((n, i) => setTimeout(() => scramble(n.el, n.text, 900), 250 + i * 160));
  };
  const seen = (() => { try { return sessionStorage.getItem("rh-booted") === "1"; } catch { return false; } })();
  if (calm || seen) {
    startHero();
  } else {
    try { sessionStorage.setItem("rh-booted", "1"); } catch { /* storage blocked */ }
    const boot = document.createElement("div");
    boot.className = "rh-boot";
    boot.setAttribute("aria-hidden", "true");
    boot.innerHTML = `
      <p class="rh-boot__corner rh-boot__corner--l rh-mono">ridgehop<br><span class="rh-dim">${new Date().toISOString().slice(0, 10).replace(/-/g, ".")}</span></p>
      <p class="rh-boot__corner rh-boot__corner--r rh-mono">terrain<br><span class="rh-dim">glo-30 · 30 m</span></p>
      <div class="rh-boot__center"><img class="rh-boot__mark" src="${home.dataset.mark}" alt=""><p class="rh-boot__word">ridgehop</p></div>
      <p class="rh-boot__log rh-mono"></p>
      <p class="rh-boot__skip rh-mono">click to skip</p>`;
    home.appendChild(boot);
    const word = boot.querySelector(".rh-boot__word");
    const log = boot.querySelector(".rh-boot__log");
    const lines = [
      "<b>user@ridgehop:~$ uvx ridgehop --boot</b>",
      "[ ok ] copernicus glo-30 terrain, 30 m",
      "[ ok ] longley-rice / itm model",
      "[ ok ] meshtastic presets, every region",
      "[ ok ] mcp server, 6 tools",
    ];
    const bar = (k) => { const n = Math.round(k * 24); return `[${"▓".repeat(n)}${"░".repeat(24 - n)}] ${String(Math.round(k * 100)).padStart(3, "0")}%`; };
    const bt0 = performance.now();
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      boot.classList.add("is-out");
      startHero();
      setTimeout(() => boot.remove(), 1000);
    };
    boot.addEventListener("click", finish);
    window.addEventListener("keydown", finish, { once: true });
    scramble(word, "ridgehop", 1300);
    const run = (t) => {
      if (done) return;
      const k = Math.min(1, (t - bt0) / 1700);
      const shown = lines.slice(0, 1 + Math.floor(k * (lines.length - 1) + 0.0001));
      log.innerHTML = [...shown, bar(k), k >= 1 ? "<b>[ ok ] ready</b>" : ""].join("\n");
      if (k < 1) requestAnimationFrame(run);
      else setTimeout(finish, 380);
    };
    requestAnimationFrame(run);
  }
  if (!calm) {
    setInterval(() => {
      if (document.hidden || !notes.length) return;
      const n = notes[(Math.random() * notes.length) | 0];
      scramble(n.el, n.text, 700);
    }, 3200);
  }

  // ---------- command tabs and copy ----------
  document.querySelectorAll("[data-rh-tabs]").forEach((box) => {
    const tabs = box.querySelectorAll("[data-rh-tab]");
    tabs.forEach((tab) => tab.addEventListener("click", () => {
      tabs.forEach((t) => t.setAttribute("aria-selected", String(t === tab)));
      box.querySelectorAll("[data-rh-panel]").forEach((p) => { p.hidden = p.dataset.rhPanel !== tab.dataset.rhTab; });
      const code = box.querySelector(`[data-rh-panel="${tab.dataset.rhTab}"] code`);
      if (code) scramble(code, code.dataset.text || (code.dataset.text = code.textContent), 500);
    }));
  });
  document.querySelectorAll(".rh-copy").forEach((btn) => btn.addEventListener("click", async () => {
    const code = btn.parentElement.querySelector("code");
    const text = (code.dataset.text || code.textContent).trim();
    try {
      await navigator.clipboard.writeText(text);
      scramble(btn, "copied", 300);
    } catch {
      btn.textContent = "select it";
    }
    setTimeout(() => scramble(btn, "copy", 300), 1600);
  }));

  // ---------- cursor, magnetic buttons, tilt ----------
  if (fine && !calm) {
    const ring = home.querySelector(".rh-cursor");
    let x = -100, y = -100, rx = x, ry = y;
    window.addEventListener("pointermove", (e) => {
      x = e.clientX; y = e.clientY;
      ring.classList.add("is-on");
      ring.classList.toggle("is-link", !!e.target.closest("a, button"));
    }, { passive: true });
    document.addEventListener("pointerleave", () => ring.classList.remove("is-on"));
    const follow = () => {
      rx += (x - rx) * 0.2; ry += (y - ry) * 0.2;
      ring.style.transform = `translate3d(${rx}px, ${ry}px, 0)`;
      requestAnimationFrame(follow);
    };
    follow();

    document.querySelectorAll("[data-magnetic]").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        el.style.transform = `translate(${(e.clientX - r.left - r.width / 2) * 0.18}px, ${(e.clientY - r.top - r.height / 2) * 0.28}px)`;
      });
      el.addEventListener("pointerleave", () => { el.style.transform = ""; });
    });

    document.querySelectorAll("[data-tilt]").forEach((el) => {
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const px = (e.clientX - r.left) / r.width - 0.5;
        const py = (e.clientY - r.top) / r.height - 0.5;
        el.style.transform = `perspective(900px) rotateY(${px * 6}deg) rotateX(${-py * 6}deg)`;
      });
      el.addEventListener("pointerleave", () => { el.style.transform = ""; });
    });
  }

  // ---------- point cloud terrain ----------
  const cv = home.querySelector(".rh-cloud");
  if (cv && cv.getContext) {
    const ctx = cv.getContext("2d");
    const NX = small ? 70 : 128;
    const NZ = small ? 44 : 78;
    const g = (x, z, cx, cz, sx, sz, a) => a * Math.exp(-(((x - cx) / sx) ** 2) - (((z - cz) / sz) ** 2));
    const H = (x, z) =>
      g(x, z, 0.15, 0.05, 0.32, 0.38, 0.62) + g(x, z, -0.55, 0, 0.14, 0.9, 0.3) +
      g(x, z, 0.85, -0.35, 0.3, 0.3, 0.3) + g(x, z, 0.95, 0.6, 0.35, 0.25, 0.22) + g(x, z, -1.1, 0.55, 0.3, 0.25, 0.14) +
      0.035 * Math.sin(x * 7.3 + z * 3.1) * Math.cos(z * 6.7 - x * 2.3) + 0.018 * Math.sin(x * 17 + z * 13);
    const pts = [];
    for (let i = 0; i < NX; i++) for (let j = 0; j < NZ; j++) {
      const x = -1.6 + (3.2 * i) / (NX - 1);
      const z = -1 + (2 * j) / (NZ - 1);
      pts.push(x, H(x, z), z);
    }
    let best = [0.15, 0.05], bh = -1;
    for (let x = -0.2; x < 0.5; x += 0.01) for (let z = -0.3; z < 0.4; z += 0.01) { const h = H(x, z); if (h > bh) { bh = h; best = [x, z]; } }
    const A = [-1.25, -0.45], B = [1.3, 0.4], R = best;
    const MAST = 0.07;

    let W = 0, Hh = 0, DPR = 1;
    const resize = () => {
      DPR = Math.min(window.devicePixelRatio || 1, small ? 1.5 : 2);
      W = cv.clientWidth; Hh = cv.clientHeight;
      cv.width = Math.round(W * DPR); cv.height = Math.round(Hh * DPR);
    };
    resize();
    window.addEventListener("resize", resize);

    let mx = 0, my = 0, yaw = -0.35, pitch = 0.52, amp = 1, holding = false;
    window.addEventListener("pointermove", (e) => { mx = e.clientX / window.innerWidth - 0.5; my = e.clientY / window.innerHeight - 0.5; }, { passive: true });
    const hero = home.querySelector(".rh-hero");
    hero.addEventListener("pointerdown", (e) => { if (!e.target.closest("a, button, code, .rh-cmd")) holding = true; });
    window.addEventListener("pointerup", () => { holding = false; });
    window.addEventListener("pointercancel", () => { holding = false; });

    const project = (x, y, z, cy, sy, f, cx) => {
      const x1 = x * cy - z * sy;
      const z1 = x * sy + z * cy;
      const cp = Math.cos(pitch), sp = Math.sin(pitch);
      const y2 = y * cp - z1 * sp;
      const z2 = y * sp + z1 * cp + 3.4;
      return [cx + (x1 * f) / z2, Hh * 0.6 - (y2 * f) / z2, z2];
    };

    const draw = (now) => {
      const t = (now - t0) / 1000;
      const tt = now / 1000;
      if (!calm) {
        yaw += (-0.35 + Math.sin(tt * 0.09) * 0.32 + mx * 0.5 - yaw) * 0.04;
        pitch += (0.52 + my * 0.16 - pitch) * 0.04;
        amp += ((holding ? 1.75 : 1) - amp) * 0.06;
      }
      const cy = Math.cos(yaw), sy = Math.sin(yaw);
      const f = Math.max(W * 1.02, Hh * 1.2);
      const cx = W * 0.5;
      ctx.setTransform(DPR, 0, 0, DPR, 0, 0);
      ctx.clearRect(0, 0, W, Hh);
      const grow = calm ? 1 : Math.min(1, Math.max(0, t / 1.6));
      const sweep = ((tt * 0.22) % 1) * 3.6 - 1.8;
      ctx.fillStyle = "#e7e3d7";
      for (let k = 0; k < pts.length; k += 3) {
        const x = pts[k], h = pts[k + 1] * amp * grow, z = pts[k + 2];
        const p = project(x, h, z, cy, sy, f, cx);
        if (p[2] <= 0.4) continue;
        const near = Math.max(0, 1 - Math.abs(x - sweep) / 0.09);
        let a = (1.35 - (p[2] - 2.4) * 0.55) * (0.22 + h * 1.25) + near * 0.5;
        a = Math.min(0.95, Math.max(0.05, a));
        const s = (1.25 * 3.4) / p[2];
        ctx.globalAlpha = a;
        ctx.fillRect(p[0], p[1], s, s);
      }
      ctx.globalAlpha = 1;

      const node = (q) => { const h = H(q[0], q[1]) * amp * grow + MAST; return project(q[0], h, q[1], cy, sy, f, cx); };
      const seg = (p1, p2, k, color, width, dash) => {
        if (k <= 0) return;
        ctx.strokeStyle = color; ctx.lineWidth = width; ctx.setLineDash(dash || []);
        ctx.beginPath(); ctx.moveTo(p1[0], p1[1]);
        ctx.lineTo(p1[0] + (p2[0] - p1[0]) * k, p1[1] + (p2[1] - p1[1]) * k); ctx.stroke();
        ctx.setLineDash([]);
      };
      const clamp01 = (v) => Math.min(1, Math.max(0, v));
      const pA = node(A), pB = node(B), pR = node(R);
      const T = calm ? 99 : t;
      // Direct link: red up to the ridge, then dashed.
      const hA = H(A[0], A[1]) + MAST, hB = H(B[0], B[1]) + MAST;
      let cut = 1;
      for (let s = 0.02; s < 1; s += 0.01) {
        const x = A[0] + (B[0] - A[0]) * s, z = A[1] + (B[1] - A[1]) * s;
        if (H(x, z) > hA + (hB - hA) * s) { cut = s; break; }
      }
      const pCut = [pA[0] + (pB[0] - pA[0]) * cut, pA[1] + (pB[1] - pA[1]) * cut];
      seg(pA, pCut, clamp01((T - 1.6) / 0.8), "rgba(255,107,94,0.95)", 1.6);
      if (T > 2.4) seg(pCut, pB, clamp01((T - 2.4) / 0.6), "rgba(255,107,94,0.35)", 1, [3, 6]);
      if (T > 2.4) {
        ctx.strokeStyle = "#ff6b5e"; ctx.lineWidth = 2;
        const r = 6 * clamp01((T - 2.4) / 0.3);
        ctx.beginPath(); ctx.moveTo(pCut[0] - r, pCut[1] - r); ctx.lineTo(pCut[0] + r, pCut[1] + r);
        ctx.moveTo(pCut[0] + r, pCut[1] - r); ctx.lineTo(pCut[0] - r, pCut[1] + r); ctx.stroke();
      }
      seg(pA, pR, clamp01((T - 3.1) / 0.8), "rgba(94,224,160,0.95)", 1.8);
      seg(pR, pB, clamp01((T - 3.8) / 0.8), "rgba(94,224,160,0.95)", 1.8);
      const dot = (p, fill, stroke, k) => {
        if (k <= 0) return;
        ctx.globalAlpha = k;
        ctx.beginPath(); ctx.arc(p[0], p[1], 4.5, 0, Math.PI * 2);
        ctx.fillStyle = fill; ctx.fill(); ctx.strokeStyle = stroke; ctx.lineWidth = 1.5; ctx.stroke();
        ctx.globalAlpha = 1;
      };
      dot(pA, "#080808", "#e7e3d7", clamp01((T - 1.2) / 0.4));
      dot(pB, "#080808", "#e7e3d7", clamp01((T - 1.2) / 0.4));
      dot(pR, "#5ee0a0", "#5ee0a0", clamp01((T - 2.9) / 0.4));
      if (T > 4.6) {
        const ph = ((tt * 0.6) % 1);
        ctx.globalAlpha = 1 - ph; ctx.strokeStyle = "#5ee0a0"; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.arc(pR[0], pR[1], 5 + ph * 34, 0, Math.PI * 2); ctx.stroke(); ctx.globalAlpha = 1;
      }
      ctx.font = "10px 'Roboto Mono', monospace";
      ctx.fillStyle = "#9a968c";
      if (T > 1.4) { ctx.fillText("A", pA[0] - 3, pA[1] - 12); ctx.fillText("B", pB[0] - 3, pB[1] - 12); }
      if (T > 3.2) ctx.fillText("REPEATER", pR[0] + 10, pR[1] - 8);
    };

    let visible = true;
    if ("IntersectionObserver" in window) new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(cv);
    const loop = (now) => {
      if (visible && !document.hidden) draw(now);
      requestAnimationFrame(loop);
    };
    if (calm) { draw(performance.now()); window.addEventListener("resize", () => draw(performance.now())); }
    else requestAnimationFrame(loop);
  }

  // ---------- live repo numbers ----------
  const setStat = (name, value) => document.querySelectorAll(`[data-rh-stat="${name}"]`).forEach((el) => countUp(el, Number(value), 0, 1500));
  const cached = async (key, url) => {
    try { const hit = sessionStorage.getItem(key); if (hit) return JSON.parse(hit); } catch { /* storage blocked */ }
    const res = await fetch(url);
    if (!res.ok) throw new Error(String(res.status));
    const data = await res.json();
    try { sessionStorage.setItem(key, JSON.stringify(data)); } catch { /* storage blocked */ }
    return data;
  };
  cached("rh-repo", `https://api.github.com/repos/${REPO}`)
    .then((r) => { setStat("stars", r.stargazers_count); setStat("forks", r.forks_count); })
    .catch(() => {});
  cached("rh-contributors", `https://raw.githubusercontent.com/${REPO}/main/.all-contributorsrc`)
    .then(({ contributors = [] }) => {
      setStat("contributors", contributors.length);
      document.querySelectorAll("[data-rh-avatars]").forEach((box) => {
        contributors.forEach((c, i) => {
          if (!/^[A-Za-z0-9-]+$/.test(c.login || "")) return;
          const a = document.createElement("a");
          a.href = /^https:\/\//.test(c.profile || "") ? c.profile : `https://github.com/${c.login}`;
          a.title = c.name || c.login;
          const img = document.createElement("img");
          img.src = `https://github.com/${c.login}.png?size=96`;
          img.alt = c.login;
          img.loading = "lazy";
          img.style.setProperty("--d", String(i));
          img.onerror = () => a.remove();
          a.appendChild(img);
          box.appendChild(a);
        });
      });
    })
    .catch(() => {});
})();
