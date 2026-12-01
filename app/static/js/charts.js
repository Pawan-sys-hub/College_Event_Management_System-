/* charts.js — shared Chart.js setup, so every chart in CEMS looks the same.
   Colours are read from the CSS variables in cems.css (no hex codes here).

   Each chart's <canvas> has data-src = a JSON endpoint in the api blueprint.
   loadJSON() fetches it, then the chart is drawn with the real numbers:
     admin dashboard -> #trend-chart  (line: registrations per month, /api/admin/trend)
     admin reports   -> #report-chart (bar: attendance % per event,   /api/admin/attendance)
   The student dashboard uses lineChart() + loadJSON() from dashboard.js. */

/* GET the JSON at canvas.dataset.src. If it fails, say so in the chart's place. */
function loadJSON(canvas) {
  return fetch(canvas.dataset.src, { headers: { Accept: "application/json" } })
    .then(function (response) {
      if (!response.ok) throw new Error(response.status);
      return response.json();
    })
    .catch(function (err) {
      canvas.setAttribute("aria-label", "Chart could not be loaded");
      var note = document.createElement("p");
      note.className = "label";
      note.textContent = "Chart could not be loaded. Refresh the page to try again.";
      canvas.parentElement.replaceWith(note);
      throw err;
    });
}

/* "Aug 2, Sep 5, ..." for screen readers */
function describeChart(canvas, title, data, unit) {
  canvas.setAttribute("aria-label", title + ": " +
    data.labels.map(function (l, i) { return l + " " + data.values[i] + (unit || ""); }).join(", "));
}

function cssVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

/* Options shared by all charts: no legend (one series, the title names it),
   light grid, ink tooltip. */
function baseOptions(tooltipLabel) {
  var muted = cssVar("--muted");
  return {
    responsive: true,
    maintainAspectRatio: false,
    interaction: { mode: "index", intersect: false },   // hover anywhere in the column
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: cssVar("--ink"), padding: 10, cornerRadius: 10, displayColors: false,
        callbacks: { label: tooltipLabel },
      },
    },
    scales: {
      x: { grid: { display: false }, border: { display: false },
           ticks: { color: muted, font: { family: "Outfit" } } },
      y: { beginAtZero: true, border: { display: false }, grid: { color: cssVar("--divider") },
           ticks: { color: muted, precision: 0, font: { family: "Outfit" } } },
    },
  };
}

/* Line chart with one series. tooltipLabel(context) returns the hover text. */
function lineChart(canvas, labels, values, tooltipLabel) {
  var sky = cssVar("--sky");
  return new Chart(canvas, {
    type: "line",
    data: {
      labels: labels,
      datasets: [{
        data: values,
        borderColor: sky, borderWidth: 2,
        backgroundColor: cssVar("--sky-fill"), fill: true,
        tension: 0.35, cubicInterpolationMode: "monotone",   // smooth, never dips below 0
        pointRadius: 4, pointHoverRadius: 6,                  // 8px markers
        pointBackgroundColor: sky, pointBorderColor: cssVar("--white"), pointBorderWidth: 2,
      }],
    },
    options: baseOptions(tooltipLabel),
  });
}

/* Bar chart with one series (values are percentages). */
function barChart(canvas, labels, values, tooltipLabel) {
  var options = baseOptions(tooltipLabel);
  options.scales.y.max = 100;
  options.scales.y.ticks.callback = function (v) { return v + "%"; };
  options.scales.x.ticks.callback = function (i) {        // shorten long event names
    var l = this.getLabelForValue(i);
    return l.length > 16 ? l.slice(0, 15) + "…" : l;
  };
  return new Chart(canvas, {
    type: "bar",
    data: {
      labels: labels,
      datasets: [{
        data: values,
        backgroundColor: cssVar("--sky"),
        hoverBackgroundColor: cssVar("--sky-dark"),
        borderRadius: { topLeft: 4, topRight: 4 },  // rounded data end, flat on the baseline
        borderSkipped: "bottom",
        maxBarThickness: 48,
      }],
    },
    options: options,
  });
}


document.addEventListener("DOMContentLoaded", function () {
  if (!window.Chart) return;

  var trend = document.getElementById("trend-chart");
  if (trend) {
    loadJSON(trend).then(function (t) {
      describeChart(trend, "Registrations per month", t);
      lineChart(trend, t.labels, t.values, function (c) { return c.parsed.y + " registrations"; });
    }).catch(function () {});
  }

  var report = document.getElementById("report-chart");
  if (report) {
    loadJSON(report).then(function (r) {
      describeChart(report, "Attendance per event", r, " percent");
      barChart(report, r.labels, r.values, function (c) { return c.parsed.y + "% attended"; });
    }).catch(function () {});
  }
});
