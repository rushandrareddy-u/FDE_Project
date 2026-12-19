const $ = (s) => document.querySelector(s);
const fmt = (n) => (typeof n === "number" ? n.toLocaleString() : n);
const get = (url) => fetch(url).then((r) => r.json());

function esc(v) {
  return String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function renderTable(el, columns, rows, wrapCols = []) {
  const head = "<tr>" + columns.map((c) => `<th>${esc(c.replace(/_/g, " "))}</th>`).join("") + "</tr>";
  const body = rows.map((r) =>
    "<tr>" + r.map((v, i) => `<td class="${wrapCols.includes(columns[i]) ? "wrapcell" : ""}">${esc(fmt(v))}</td>`).join("") + "</tr>"
  ).join("");
  el.innerHTML = head + (body || `<tr><td colspan="${columns.length}">No results</td></tr>`);
}

/* KPIs */
get("/api/summary").then((s) => {
  const items = [
    [s.total, "Total titles"], [s.movies, "Movies"], [s.tv_shows, "TV shows"],
    [s.countries, "Countries"], [s.genres, "Genres"], [s.avg_movie_minutes + " min", "Avg. movie length"],
  ];
  $("#kpis").innerHTML = items.map(([v, l]) => `<div class="kpi"><b>${esc(fmt(v))}</b><span>${l}</span></div>`).join("");
});

/* SQL insight tabs */
async function showQuery(name, btn) {
  document.querySelectorAll("#tabs button").forEach((b) => b.classList.toggle("on", b === btn));
  const q = await get("/api/query/" + name);
  $("#q-title").textContent = q.title;
  $("#q-question").textContent = q.question;
  renderTable($("#q-table"), q.columns, q.rows);
  $("#q-sql").textContent = q.sql + ";";
}
get("/api/queries").then((list) => {
  $("#tabs").innerHTML = "";
  list.forEach((q, i) => {
    const b = document.createElement("button");
    b.textContent = q.title;
    b.onclick = () => showQuery(q.name, b);
    $("#tabs").appendChild(b);
    if (i === 0) showQuery(q.name, b);
  });
});

/* Browse + filters */
let page = 1, lastTotal = 0;
async function loadTitles() {
  const p = new URLSearchParams({
    q: $("#f-q").value, type: $("#f-type").value, genre: $("#f-genre").value,
    country: $("#f-country").value, page,
  });
  const d = await get("/api/titles?" + p);
  lastTotal = d.total;
  renderTable($("#t-table"), d.columns, d.rows, ["title", "listed_in"]);
  const pages = Math.max(Math.ceil(d.total / d.per_page), 1);
  $("#page-info").textContent = `${fmt(d.total)} titles - page ${d.page} of ${pages}`;
  $("#prev").disabled = page <= 1;
  $("#next").disabled = page >= pages;
}
$("#filters").onsubmit = (e) => { e.preventDefault(); page = 1; loadTitles(); };
["#f-type", "#f-genre", "#f-country"].forEach((s) => $(s).addEventListener("change", () => { page = 1; loadTitles(); }));
$("#prev").onclick = () => { page--; loadTitles(); };
$("#next").onclick = () => { page++; loadTitles(); };

get("/api/filters").then((f) => {
  f.genres.forEach((g) => $("#f-genre").add(new Option(g, g)));
  f.countries.forEach((c) => $("#f-country").add(new Option(c, c)));
});
loadTitles();

/* Cleaning report */
get("/api/cleaning-report").then((r) => {
  const rows = [
    ["Rows in raw file", r.rows_raw],
    ["Duplicates removed", r.duplicates_removed],
    ["Rows dropped (no date added)", r.rows_dropped_no_date],
    ["Rows after cleaning", r.rows_clean],
    ["Missing directors filled", r.missing_raw.director],
    ["Missing cast filled", r.missing_raw.cast],
    ["Missing countries filled", r.missing_raw.country],
    ["Missing ratings filled (mode by type)", r.missing_raw.rating],
    ["Movie length outliers flagged (IQR)", r.movie_duration_iqr.outliers_flagged],
    ["Missing values left", r.missing_clean],
  ];
  $("#clean").innerHTML = rows.map(([k, v]) => `<div><span>${k}</span><b>${fmt(v)}</b></div>`).join("");
});
