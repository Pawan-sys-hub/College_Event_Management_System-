/* dashboard.js — student dashboard: "Events attended" line chart + Week / Month / Semester tabs.
   Data comes from GET /api/student/activity (the canvas's data-src), calculated from the
   student's check-ins in the database (stats.student_activity()).
   lineChart() and loadJSON() come from charts.js, which is loaded first. */

document.addEventListener("DOMContentLoaded", function () {
  var canvas = document.getElementById("activity-chart");
  if (!canvas || !window.Chart) return;

  loadJSON(canvas).then(function (data) { setUp(canvas, data); }).catch(function () {});
});

function setUp(canvas, data) {
  var units = { week: "day", month: "week", semester: "month" };

  var chart = lineChart(canvas, data.semester.labels, data.semester.values, function (c) {
    return c.parsed.y + (c.parsed.y === 1 ? " event" : " events");
  });

  // Screen readers get the numbers as text
  function describe(period) {
    var d = data[period];
    canvas.setAttribute("aria-label", "Events attended per " + units[period] + ": " +
      d.labels.map(function (l, i) { return l + " " + d.values[i]; }).join(", "));
  }
  describe("semester");

  // Tabs: swap the data, keep the same chart
  var tabs = Array.prototype.slice.call(document.querySelectorAll(".tabs__btn"));
  tabs.forEach(function (tab, i) {
    // Keyboard: Left / Right arrow moves to the previous / next tab
    tab.addEventListener("keydown", function (e) {
      var step = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
      if (!step) return;
      e.preventDefault();
      var next = tabs[(i + step + tabs.length) % tabs.length];
      next.focus();
      next.click();
    });

    tab.addEventListener("click", function () {
      var period = tab.dataset.period;
      tabs.forEach(function (t) {
        t.classList.toggle("is-active", t === tab);
        t.setAttribute("aria-selected", t === tab ? "true" : "false");
        t.tabIndex = t === tab ? 0 : -1;   // only the selected tab is in the Tab order
      });
      document.getElementById("chart-card").setAttribute("aria-labelledby", tab.id);
      document.getElementById("chart-unit").textContent = units[period];
      chart.data.labels = data[period].labels;
      chart.data.datasets[0].data = data[period].values;
      chart.update();
      describe(period);
    });
  });
}
