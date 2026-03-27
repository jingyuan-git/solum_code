function q() {
  return {
    year: document.getElementById("year").value || "",
    month: document.getElementById("month").value || "",
    state: document.getElementById("state").value || "",
    compareStates: document.getElementById("compareStates").value || "",
    zipCode: document.getElementById("zipCode").value || "",
    facility: document.getElementById("facility").value || "",
  };
}

function debounce(fn, delay = 300) {
  let timer = null;
  return (...args) => {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

function toQuery(obj) {
  const p = new URLSearchParams();
  Object.entries(obj).forEach(([k, v]) => {
    if (v !== "" && v !== null && v !== undefined) p.set(k, v);
  });
  return p.toString();
}

function renderBars(elId, rows, labelKey, valueKey, limit = 12) {
  const el = document.getElementById(elId);
  const data = (rows || []).slice(0, limit);
  if (!data.length) {
    el.innerHTML = "<p class='small'>No data</p>";
    return;
  }
  const max = Math.max(...data.map((x) => x[valueKey] || 0), 1);
  el.innerHTML = data
    .map((x) => {
      const w = ((x[valueKey] || 0) / max) * 100;
      return `<div class='bar-row'><div>${x[labelKey]}</div><div class='bar' style='width:${w}%'></div><div>${x[valueKey]}</div></div>`;
    })
    .join("");
}

function renderStateComparison(a) {
  const box = document.getElementById("nsSummary");
  const table = document.getElementById("stateDelta");
  const n = a.nationalAvg;
  const sel = a.selectedStateComparison;

  if (n === null || n === undefined) {
    box.textContent = "No data under current filters.";
    table.innerHTML = "";
    return;
  }

  if (sel) {
    const sign = sel.deltaFromNational > 0 ? "+" : "";
    box.textContent = `National avg: ${n}. Selected state ${sel.state}: ${sel.stateAvg} (${sign}${sel.deltaFromNational} vs national).`;
  } else {
    box.textContent = `National avg: ${n}. Select a state to see direct state-vs-national comparison.`;
  }

  const rows = (a.stateComparison || []).slice(0, 15);
  if (!rows.length) {
    table.innerHTML = "<p class='small'>No state comparison rows</p>";
    return;
  }

  const head = "<tr><th>State</th><th>State Avg</th><th>National Avg</th><th>Delta</th><th>Count</th></tr>";
  const body = rows
    .map((r) => {
      const sign = r.deltaFromNational > 0 ? "+" : "";
      return `<tr><td>${r.state}</td><td>${r.stateAvg}</td><td>${r.nationalAvg}</td><td>${sign}${r.deltaFromNational}</td><td>${r.count}</td></tr>`;
    })
    .join("");
  table.innerHTML = `<table>${head}${body}</table>`;

  const sbs = document.getElementById("sideBySide");
  const compareRows = a.sideBySide || [];
  if (!compareRows.length) {
    sbs.innerHTML = "";
    return;
  }
  const head2 = "<tr><th>State</th><th>Avg Mortality</th><th>Count</th></tr>";
  const body2 = compareRows
    .map((r) => `<tr><td>${r.state}</td><td>${r.avgMortality ?? "-"}</td><td>${r.count}</td></tr>`)
    .join("");
  sbs.innerHTML = `<h4>Compare multiple states side-by-side</h4><table>${head2}${body2}</table>`;
}

function renderOutliers(a) {
  const el = document.getElementById("outliers");
  const rows = a.outliers || [];
  if (!rows.length) {
    el.innerHTML = "<p class='small'>No outliers under current filters.</p>";
    return;
  }
  const head =
    "<tr><th>Facility</th><th>State</th><th>ZIP</th><th>Year</th><th>Month</th><th>Mortality</th><th>zScore</th></tr>";
  const body = rows
    .map(
      (r) =>
        `<tr><td>${r.facilityName || "-"}</td><td>${r.state || "-"}</td><td>${r.zipCode || "-"}</td><td>${r.year || "-"}</td><td>${r.month || "-"}</td><td>${r.mortality}</td><td>${r.zScore}</td></tr>`
    )
    .join("");
  el.innerHTML = `<table>${head}${body}</table>`;
}

async function loadFilters() {
  const r = await fetch("/api/filters");
  const f = await r.json();

  const year = document.getElementById("year");
  const month = document.getElementById("month");
  const st = document.getElementById("state");

  year.innerHTML = `<option value=''>All</option>` + f.years.map((x) => `<option>${x}</option>`).join("");
  month.innerHTML = `<option value=''>All</option>` + f.months.map((x) => `<option>${x}</option>`).join("");
  st.innerHTML = `<option value=''>All</option>` + f.states.map((x) => `<option>${x}</option>`).join("");
}

async function refresh() {
  const resp = await fetch(`/api/analysis?${toQuery(q())}`);
  const a = await resp.json();

  const monthly = (a.monthlyTrend || []).map((x) => ({
    ym: `${x.year}-${String(x.month).padStart(2, "0")}`,
    avgMortality: x.avgMortality,
  }));

  renderBars("monthlyTrend", monthly, "ym", "avgMortality", 24);
  renderStateComparison(a);
  renderBars("byState", a.byState || [], "state", "avgMortality", 15);
  renderBars("byZip", a.byZip || [], "zipCode", "avgMortality", 15);
  renderBars("distribution", a.distribution || [], "bucket", "count", 20);
  renderOutliers(a);
}

document.getElementById("apply").addEventListener("click", refresh);
document.getElementById("reset").addEventListener("click", () => {
  ["year", "month", "state", "compareStates", "zipCode", "facility"].forEach(
    (id) => (document.getElementById(id).value = "")
  );
  refresh();
});

const debouncedRefresh = debounce(refresh, 300);
document.getElementById("facility").addEventListener("input", debouncedRefresh);
document.getElementById("zipCode").addEventListener("input", debouncedRefresh);
document.getElementById("compareStates").addEventListener("input", debouncedRefresh);

loadFilters().then(refresh);
