const state = { page: 1, pageSize: 10 };

function debounce(fn, delay = 300) {
  let timer = null;
  return (...args) => {
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => fn(...args), delay);
  };
}

function q() {
  return {
    year: document.getElementById("year").value || "",
    month: document.getElementById("month").value || "",
    state: document.getElementById("state").value || "",
    zipCode: document.getElementById("zipCode").value || "",
    facility: document.getElementById("facility").value || "",
  };
}

function toQuery(obj) {
  const p = new URLSearchParams();
  Object.entries(obj).forEach(([k, v]) => {
    if (v !== "" && v !== null && v !== undefined) p.set(k, v);
  });
  return p.toString();
}

function tableFromRows(rows) {
  if (!rows.length) return "<p class='small'>No data</p>";
  const head = `<tr><th>Facility</th><th>State</th><th>ZIP</th><th>Year</th><th>Month</th><th>Mortality</th></tr>`;
  const body = rows
    .map(
      (r) => `<tr><td>${r.facilityName || "-"}</td><td>${r.state || "-"}</td><td>${r.zipCode || "-"}</td><td>${r.year || "-"}</td><td>${r.month || "-"}</td><td>${r.mortality}</td></tr>`
    )
    .join("");
  return `<table>${head}${body}</table>`;
}

function renderMetrics(summary) {
  const cards = [
    ["Total Facilities", summary.total],
    ["Average Mortality", summary.avgMortality ?? "-"],
    ["Min Mortality", summary.minMortality ?? "-"],
    ["Max Mortality", summary.maxMortality ?? "-"],
  ];
  document.getElementById("metrics").innerHTML = cards
    .map(([k, v]) => `<div class='metric'><div class='k'>${k}</div><div class='v'>${v}</div></div>`)
    .join("");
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
  const base = q();

  const sumResp = await fetch(`/api/summary?${toQuery(base)}`);
  const summary = await sumResp.json();
  renderMetrics(summary);
  document.getElementById("topHigh").innerHTML = tableFromRows(summary.top10Highest || []);
  document.getElementById("topLow").innerHTML = tableFromRows(summary.top10Lowest || []);

  const tableResp = await fetch(`/api/table?${toQuery({ ...base, page: state.page, pageSize: state.pageSize })}`);
  const t = await tableResp.json();
  document.getElementById("table").innerHTML = tableFromRows(t.data || []);

  const totalPages = Math.max(1, Math.ceil((t.total || 0) / state.pageSize));
  document.getElementById("pageInfo").textContent = `Page ${state.page} / ${totalPages} (Total ${t.total || 0})`;
  document.getElementById("prev").disabled = state.page <= 1;
  document.getElementById("next").disabled = state.page >= totalPages;
}

document.getElementById("apply").addEventListener("click", () => {
  state.page = 1;
  refresh();
});

document.getElementById("reset").addEventListener("click", () => {
  ["year", "month", "state", "zipCode", "facility"].forEach((id) => (document.getElementById(id).value = ""));
  state.page = 1;
  refresh();
});

document.getElementById("exportCsv").addEventListener("click", () => {
  const url = `/api/export.csv?${toQuery(q())}`;
  window.location.href = url;
});

document.getElementById("prev").addEventListener("click", () => {
  if (state.page > 1) {
    state.page -= 1;
    refresh();
  }
});

document.getElementById("next").addEventListener("click", () => {
  state.page += 1;
  refresh();
});

const debouncedFilterRefresh = debounce(() => {
  state.page = 1;
  refresh();
}, 300);
document.getElementById("facility").addEventListener("input", debouncedFilterRefresh);
document.getElementById("zipCode").addEventListener("input", debouncedFilterRefresh);

loadFilters().then(refresh);
