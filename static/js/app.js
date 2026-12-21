/* InterviewMate front-end helpers */
(function () {
  const root = document.documentElement;

  // theme
  const saved = localStorage.getItem("im-theme");
  const prefersDark = window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = saved || (prefersDark ? "dark" : "light");
  document.addEventListener("click", (e) => {
    const t = e.target.closest("[data-theme-toggle]");
    if (!t) return;
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    localStorage.setItem("im-theme", root.dataset.theme);
    t.textContent = root.dataset.theme === "dark" ? "☀️" : "🌙";
    document.dispatchEvent(new Event("themechange"));
  });

  document.addEventListener("DOMContentLoaded", () => {
    const tt = document.querySelector("[data-theme-toggle]");
    if (tt) tt.textContent = root.dataset.theme === "dark" ? "☀️" : "🌙";

    // mobile menu
    const nt = document.querySelector(".nav-toggle");
    if (nt) nt.addEventListener("click", () => document.querySelector(".nav .menu").classList.toggle("open"));

    // toasts
    document.querySelectorAll(".toast").forEach((el, i) => {
      setTimeout(() => { el.classList.add("out"); setTimeout(() => el.remove(), 300); }, 4500 + i * 600);
      el.addEventListener("click", () => el.remove());
    });

    // count-up numbers
    document.querySelectorAll("[data-count]").forEach((el) => {
      const target = parseFloat(el.dataset.count) || 0, suffix = el.dataset.suffix || "";
      const start = performance.now(), dur = 900;
      const step = (now) => {
        const p = Math.min((now - start) / dur, 1), eased = 1 - Math.pow(1 - p, 3);
        el.textContent = Math.round(target * eased) + suffix;
        if (p < 1) requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });

    // progress bars animate in
    requestAnimationFrame(() => document.querySelectorAll(".progress>span[data-w]").forEach((s) => (s.style.width = s.dataset.w + "%")));

    // reveal on scroll
    const io = "IntersectionObserver" in window ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } }), { threshold: 0.08 }) : null;
    document.querySelectorAll(".reveal").forEach((el, i) => { el.style.transitionDelay = Math.min(i * 60, 300) + "ms"; io ? io.observe(el) : el.classList.add("in"); });

    // typing effect
    document.querySelectorAll("[data-typing]").forEach((el) => {
      const words = JSON.parse(el.dataset.typing); let w = 0, c = 0, del = false;
      const tick = () => {
        const word = words[w];
        el.textContent = word.slice(0, c);
        if (!del && c === word.length) { del = true; return setTimeout(tick, 1400); }
        if (del && c === 0) { del = false; w = (w + 1) % words.length; }
        c += del ? -1 : 1;
        setTimeout(tick, del ? 45 : 85);
      };
      tick();
    });

    // password show/hide
    document.querySelectorAll("[data-toggle-pass]").forEach((b) => b.addEventListener("click", () => {
      const input = b.parentElement.querySelector("input");
      input.type = input.type === "password" ? "text" : "password";
      b.textContent = input.type === "password" ? "👁" : "🙈";
    }));

    // password strength + match
    const p1 = document.getElementById("id_password1"), p2 = document.getElementById("id_password2");
    if (p1) {
      const bar = document.querySelector(".meter>span"), label = document.querySelector(".meter-label");
      const rules = { len: (v) => v.length >= 8, up: (v) => /[A-Z]/.test(v), num: (v) => /\d/.test(v), sym: (v) => /[^A-Za-z0-9]/.test(v) };
      const levels = [["Too weak", "#ef4444"], ["Weak", "#f97316"], ["Okay", "#eab308"], ["Good", "#22c55e"], ["Strong", "#16a34a"]];
      const update = () => {
        const v = p1.value; let score = 0;
        Object.entries(rules).forEach(([k, f]) => { const ok = f(v); document.querySelector(`.rule[data-r="${k}"]`)?.classList.toggle("ok", ok); score += ok; });
        const lvl = v ? Math.min(score, 4) : -1;
        bar.style.width = v ? (lvl + 1) * 20 + "%" : "0"; bar.style.background = v ? levels[lvl][1] : "";
        label.textContent = v ? levels[lvl][0] : ""; label.style.color = v ? levels[lvl][1] : "";
        if (p2) matchCheck();
      };
      const matchCheck = () => {
        const m = document.getElementById("match-msg"); if (!m) return;
        if (!p2.value) { m.textContent = ""; return; }
        const ok = p1.value === p2.value; m.textContent = ok ? "✓ Passwords match" : "✗ Passwords do not match"; m.style.color = ok ? "#16a34a" : "#ef4444";
      };
      p1.addEventListener("input", update); p2 && p2.addEventListener("input", matchCheck);
    }

    // button loading state on submit
    document.querySelectorAll("form[data-loading]").forEach((f) => f.addEventListener("submit", () => {
      const b = f.querySelector("button[type=submit],button:not([type])"); if (b) setTimeout(() => b.classList.add("loading"), 0);
    }));
  });
})();
