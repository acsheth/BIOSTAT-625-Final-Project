(function () {
  const MODEL_LABELS = {
    mean_baseline: "Mean baseline",
    l1_poisson_custom: "L1 Poisson (scratch)",
    poisson_sklearn: "Poisson (sklearn)",
    random_forest: "Random forest",
  };

  const state = { data: null, featureSet: "admission" };

  const themeBtn = document.getElementById("theme-toggle");
  const root = document.documentElement;
  const savedTheme = localStorage.getItem("los-theme");
  if (savedTheme) root.setAttribute("data-theme", savedTheme);

  themeBtn?.addEventListener("click", () => {
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    root.setAttribute("data-theme", next);
    localStorage.setItem("los-theme", next);
    drawLosChart();
  });

  document.querySelectorAll('input[name="feature-set"]').forEach((el) => {
    el.addEventListener("change", (e) => {
      state.featureSet = e.target.value;
      renderMetrics();
    });
  });

  const threshold = document.getElementById("los-threshold");
  const thresholdOut = document.getElementById("los-threshold-out");
  threshold?.addEventListener("input", () => {
    thresholdOut.textContent = threshold.value;
    updateProlongedHint();
    drawLosChart();
  });

  async function loadData() {
    try {
      const res = await fetch("data/results.json");
      if (!res.ok) throw new Error("missing");
      state.data = await res.json();
    } catch {
      state.data = null;
    }
    renderStats();
    renderMetrics();
    renderTable();
    updateProlongedHint();
    drawLosChart();
  }

  function renderStats() {
    const band = document.getElementById("stats-band");
    if (!band) return;
    const s = state.data?.summary;
    if (!s) {
      band.innerHTML =
        '<p class="hint">Run <code>python -m scripts.run_pipeline</code> to populate live metrics.</p>';
      return;
    }
    const items = [
      ["Encounters", s.n_encounters.toLocaleString()],
      ["Patients", s.n_patients.toLocaleString()],
      ["LOS range", `${s.los_min}–${s.los_max} d`],
      ["Mean LOS", `${s.los_mean} d`],
      ["LOS ≥ 7 d", `${s.pct_los_ge_7}%`],
    ];
    band.innerHTML = items
      .map(
        ([label, val]) =>
          `<div class="stat-pill"><strong>${val}</strong><span>${label}</span></div>`
      )
      .join("");
  }

  function renderMetrics() {
    const host = document.getElementById("metric-bars");
    const insight = document.getElementById("leakage-insight");
    if (!host || !state.data) {
      if (host) host.innerHTML = "<p class='hint'>No results file yet.</p>";
      return;
    }
    const models = state.data.feature_sets[state.featureSet]?.models || {};
    const baselineMae = models.mean_baseline?.mae ?? 2.35;
    const rows = Object.entries(MODEL_LABELS)
      .map(([key, label]) => {
        const m = models[key];
        if (!m) return null;
        const pct = Math.min(100, (m.mae / baselineMae) * 100);
        return { label, mae: m.mae, pct, key };
      })
      .filter(Boolean);

    host.innerHTML = rows
      .map(
        (r) => `
      <div class="metric-row">
        <span>${r.label}</span>
        <div class="bar-track"><div class="bar-fill ${r.key === "random_forest" ? "alt" : ""}" style="width:${r.pct}%"></div></div>
        <span>${r.mae.toFixed(2)}</span>
      </div>`
      )
      .join("");

    const gap = state.data.feature_sets.full?.leakage_gap_mae_vs_admission_rf;
    if (insight && gap != null) {
      insight.innerHTML = `Admission vs full <strong>random forest</strong> MAE gap: <strong>${gap.toFixed(2)} days</strong> on the same hold-out patients — a practical read on leakage-driven optimism.`;
    }
  }

  function renderTable() {
    const tbody = document.querySelector("#results-table tbody");
    if (!tbody || !state.data) return;
    const notes = {
      l1_poisson_custom: (m) => `α=${m.alpha}, ${m.n_nonzero_coef} nonzero, ${m.fit_time_s}s`,
      poisson_sklearn: (m) => `α=${m.alpha}, ${m.fit_time_s}s`,
      random_forest: (m) => `${m.fit_time_s}s fit`,
      mean_baseline: () => "Predict training mean",
    };
    tbody.innerHTML = "";
    for (const [fs, block] of Object.entries(state.data.feature_sets)) {
      for (const [key, m] of Object.entries(block.models)) {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${fs === "admission" ? "Admission" : "Full encounter"}</td>
          <td>${MODEL_LABELS[key] || key}</td>
          <td>${m.mae.toFixed(2)}</td>
          <td>${m.poisson_deviance.toFixed(2)}</td>
          <td>${notes[key] ? notes[key](m) : ""}</td>`;
        tbody.appendChild(tr);
      }
    }
  }

  function updateProlongedHint() {
    const el = document.getElementById("prolonged-hint");
    if (!el || !state.data?.los_histogram) return;
    const t = Number(threshold?.value || 7);
    const hist = state.data.los_histogram;
    let total = 0;
    let ge = 0;
    for (const [day, count] of Object.entries(hist)) {
      total += count;
      if (Number(day) >= t) ge += count;
    }
    const pct = ((ge / total) * 100).toFixed(1);
    el.textContent = `${pct}% of encounters have LOS ≥ ${t} days (${ge.toLocaleString()} of ${total.toLocaleString()}).`;
  }

  function drawLosChart() {
    const canvas = document.getElementById("los-chart");
    if (!canvas || !state.data?.los_histogram) return;
    const ctx = canvas.getContext("2d");
    const hist = state.data.los_histogram;
    const days = Object.keys(hist)
      .map(Number)
      .sort((a, b) => a - b);
    const counts = days.map((d) => hist[String(d)]);
    const t = Number(threshold?.value || 7);
    const W = canvas.width;
    const H = canvas.height;
    const pad = { l: 36, r: 12, t: 16, b: 28 };
    const innerW = W - pad.l - pad.r;
    const innerH = H - pad.t - pad.b;
    const maxC = Math.max(...counts);

    const styles = getComputedStyle(document.documentElement);
    const accent = styles.getPropertyValue("--accent").trim() || "#0b6e7a";
    const accent2 = styles.getPropertyValue("--accent-2").trim() || "#e85d4c";
    const muted = styles.getPropertyValue("--muted").trim() || "#666";
    const grid = styles.getPropertyValue("--border").trim() || "#ddd";

    ctx.clearRect(0, 0, W, H);
    ctx.strokeStyle = grid;
    ctx.fillStyle = muted;
    ctx.font = "11px IBM Plex Sans, sans-serif";

    for (let i = 0; i <= 4; i++) {
      const y = pad.t + (innerH * i) / 4;
      ctx.beginPath();
      ctx.moveTo(pad.l, y);
      ctx.lineTo(W - pad.r, y);
      ctx.stroke();
    }

    const bw = innerW / days.length - 4;
    days.forEach((day, i) => {
      const h = (counts[i] / maxC) * innerH;
      const x = pad.l + i * (innerW / days.length) + 2;
      const y = pad.t + innerH - h;
      ctx.fillStyle = day >= t ? accent2 : accent;
      ctx.fillRect(x, y, bw, h);

      ctx.fillStyle = muted;
      ctx.fillText(String(day), x + bw / 2 - 4, H - 8);
    });

    ctx.fillStyle = muted;
    ctx.fillText("Encounters", 4, pad.t + 10);
  }

  loadData();
})();