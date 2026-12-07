(function () {
  const slides = [...document.querySelectorAll(".slide")];
  const indicator = document.getElementById("slide-indicator");
  const dotsHost = document.getElementById("slide-dots");
  let index = 0;

  slides.forEach((_, i) => {
    const b = document.createElement("button");
    b.className = "dot" + (i === 0 ? " active" : "");
    b.type = "button";
    b.setAttribute("aria-label", `Slide ${i + 1}`);
    b.addEventListener("click", () => go(i));
    dotsHost.appendChild(b);
  });

  function go(i) {
    index = (i + slides.length) % slides.length;
    slides.forEach((s, j) => s.classList.toggle("active", j === index));
    dotsHost.querySelectorAll(".dot").forEach((d, j) => d.classList.toggle("active", j === index));
    indicator.textContent = `${index + 1} / ${slides.length}`;
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") {
      e.preventDefault();
      go(index + 1);
    }
    if (e.key === "ArrowLeft" || e.key === "PageUp") {
      e.preventDefault();
      go(index - 1);
    }
    if (e.key === "f" || e.key === "F") {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
      else document.exitFullscreen?.();
    }
    if (e.key === "Home") go(0);
    if (e.key === "End") go(slides.length - 1);
  });

  fetch("../website/data/results.json")
    .then((r) => (r.ok ? r.json() : null))
    .then((data) => {
      if (!data) return;
      const tbody = document.getElementById("slide-results-body");
      if (!tbody) return;
      const pick = (fs, key) => data.feature_sets[fs]?.models[key]?.mae?.toFixed(2);
      tbody.innerHTML = `
        <tr><td>Admission</td><td>Mean baseline</td><td>${pick("admission", "mean_baseline")}</td></tr>
        <tr><td>Admission</td><td>L1 Poisson (scratch)</td><td>${pick("admission", "l1_poisson_custom")}</td></tr>
        <tr><td>Admission</td><td>Random forest</td><td>${pick("admission", "random_forest")}</td></tr>
        <tr><td>Full</td><td>Random forest</td><td>${pick("full", "random_forest")}</td></tr>`;
      const gap = data.feature_sets.full?.leakage_gap_mae_vs_admission_rf;
      const emph = document.querySelector(".emph");
      if (emph && gap != null) {
        emph.innerHTML = `RF MAE gap ≈ <strong>${gap.toFixed(2)} days</strong> — full features improve fit; part of this is leakage, not foresight.`;
      }
    })
    .catch(() => {});

  go(0);
})();