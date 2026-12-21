// Landing page: command tabs, copy buttons, and live repo numbers (stars and forks from the GitHub API, contributors
// from the All Contributors file). Without JavaScript or network the page still reads, with "–" for the numbers.
(() => {
  const REPO = "Joaquincuevas/ridgehop";
  const home = document.querySelector(".rh-home");
  const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Scroll reveal, with a stagger index for the cards in each section.
  if (home && "IntersectionObserver" in window && !calm) {
    home.classList.add("rh-js");
    const io = new IntersectionObserver((entries) => entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
    }), { threshold: 0.12 });
    document.querySelectorAll(".rh-reveal").forEach((el) => {
      el.querySelectorAll(".rh-feat").forEach((f, i) => f.style.setProperty("--i", String(i)));
      io.observe(el);
    });
  }

  document.querySelectorAll("[data-rh-tabs]").forEach((box) => {
    const tabs = box.querySelectorAll("[data-rh-tab]");
    tabs.forEach((tab) => tab.addEventListener("click", () => {
      tabs.forEach((t) => t.setAttribute("aria-selected", String(t === tab)));
      box.querySelectorAll("[data-rh-panel]").forEach((p) => { p.hidden = p.dataset.rhPanel !== tab.dataset.rhTab; });
    }));
  });

  document.querySelectorAll(".rh-copy").forEach((btn) => btn.addEventListener("click", async () => {
    const text = btn.parentElement.querySelector("code").textContent.trim();
    try {
      await navigator.clipboard.writeText(text);
      btn.textContent = "Copied";
    } catch {
      btn.textContent = "Select and copy";
    }
    setTimeout(() => { btn.textContent = "Copy"; }, 1600);
  }));

  // Count up to the live number.
  const setStat = (name, value) => document.querySelectorAll(`[data-rh-stat="${name}"]`).forEach((el) => {
    const end = Number(value);
    const fmt = (n) => Math.round(n).toLocaleString("en");
    if (calm || !Number.isFinite(end) || end < 2) { el.textContent = fmt(end); return; }
    const t0 = performance.now();
    const step = (t) => {
      const k = Math.min(1, (t - t0) / 1200);
      el.textContent = fmt(end * (1 - Math.pow(1 - k, 3)));
      if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });

  const cached = async (key, url) => {
    try {
      const hit = sessionStorage.getItem(key);
      if (hit) return JSON.parse(hit);
    } catch { /* storage blocked */ }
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
        const n = box.dataset.rhAvatars === "all" ? contributors.length : Number(box.dataset.rhAvatars);
        contributors.slice(0, n).forEach((c) => {
          if (!/^[A-Za-z0-9-]+$/.test(c.login || "")) return;
          const img = document.createElement("img");
          img.src = `https://github.com/${c.login}.png?size=96`;
          img.alt = c.login;
          img.title = c.name || c.login;
          img.loading = "lazy";
          img.onerror = () => (img.closest("a:not(.rh-card)") || img).remove();
          if (box.closest("a")) {
            box.appendChild(img);
          } else {
            const a = document.createElement("a");
            a.href = /^https:\/\//.test(c.profile || "") ? c.profile : `https://github.com/${c.login}`;
            a.appendChild(img);
            box.appendChild(a);
          }
        });
      });
    })
    .catch(() => {});
})();
