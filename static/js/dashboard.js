/* dashboard.js — "Events attended" line chart + Week / Month / Semester tabs.
   Data comes from the <script id="activity-data"> block (ACTIVITY in app.py). */

document.addEventListener("DOMContentLoaded", function () {
  var canvas = document.getElementById("activity-chart");
  if (!canvas || !window.Chart) return;

  var data = JSON.parse(document.getElementById("activity-data").textContent);
  var css = getComputedStyle(document.documentElement);
  var sky = css.getPropertyValue("--sky").trim();
  var ink = css.getPropertyValue("--ink").trim();
  var muted = css.getPropertyValue("--muted").trim();
  var grid = css.getPropertyValue("--divider").trim();
  var units = { week: "day", month: "week", semester: "month" };

  var chart = new Chart(canvas, {
    type: "line",
    data: {
      labels: data.semester.labels,
      datasets: [{
        label: "Events attended",
        data: data.semester.values,
        borderColor: sky,
        borderWidth: 2,
        backgroundColor: "rgba(26, 143, 214, 0.10)",
        fill: true,
        tension: 0.35,
        cubicInterpolationMode: "monotone",   // smooth, but never dips below 0
        pointRadius: 4,               // 8px markers
        pointHoverRadius: 6,
        pointBackgroundColor: sky,
        pointBorderColor: "#fff",     // 2px ring so points stand off the line
        pointBorderWidth: 2,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },  // hover anywhere in the column
      plugins: {
        legend: { display: false },   // one series: the title names it
        tooltip: {
          backgroundColor: ink, padding: 10, cornerRadius: 10, displayColors: false,
          callbacks: {
            label: function (c) { return c.parsed.y + (c.parsed.y === 1 ? " event" : " events"); },
          },
        },
      },
      scales: {
        x: { grid: { display: false }, border: { display: false },
             ticks: { color: muted, font: { family: "Outfit" } } },
        y: { beginAtZero: true, border: { display: false },
             grid: { color: grid },
             ticks: { color: muted, precision: 0, stepSize: 1, font: { family: "Outfit" } } },
      },
    },
  });

  // Screen readers get the numbers as text
  function describe(period) {
    var d = data[period];
    canvas.setAttribute("aria-label", "Events attended per " + units[period] + ": " +
      d.labels.map(function (l, i) { return l + " " + d.values[i]; }).join(", "));
  }
  describe("semester");

  // Tabs: swap the data, keep the same chart
  var tabs = document.querySelectorAll(".tabs__btn");
  tabs.forEach(function (tab) {
    tab.addEventListener("click", function () {
      var period = tab.dataset.period;
      tabs.forEach(function (t) {
        t.classList.toggle("is-active", t === tab);
        t.setAttribute("aria-selected", t === tab ? "true" : "false");
      });
      document.getElementById("chart-card").setAttribute("aria-labelledby", tab.id);
      document.getElementById("chart-unit").textContent = units[period];
      chart.data.labels = data[period].labels;
      chart.data.datasets[0].data = data[period].values;
      chart.update();
      describe(period);
    });
  });
});
