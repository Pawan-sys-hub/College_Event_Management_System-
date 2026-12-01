/* scan.js — ticket scanning for organizers (/organizer/scan).

   FRONTEND PHASE: tickets are checked against the mock data the page gives us
   in <script id="scan-data">. In the backend phase checkCode() will send the
   code to the server instead (fetch POST), and the server will save the check-in.

   Uses the html5-qrcode library (loaded from a CDN in scan.html). */

document.addEventListener("DOMContentLoaded", function () {
  var data = JSON.parse(document.getElementById("scan-data").textContent);
  var checkedIn = Object.keys(data.tickets).filter(function (c) { return data.tickets[c].checked_in; }).length;

  var el = {
    result: document.getElementById("scan-result"),
    icon: document.getElementById("result-icon"),
    title: document.getElementById("result-title"),
    text: document.getElementById("result-text"),
    idle: document.getElementById("scanner-idle"),
    start: document.getElementById("cam-start"),
    stop: document.getElementById("cam-stop"),
    countIn: document.getElementById("count-in"),
    countPct: document.getElementById("count-pct"),
    bar: document.getElementById("count-bar"),
  };

  var scanner = null;        // the Html5Qrcode object while the camera is on
  var busy = false;          // ignore new reads while a result is showing


  /* ---------- 1. Decide what a code means ---------- */
  function checkCode(raw) {
    var code = raw.trim().toUpperCase();
    if (!code) return;

    var ticket = data.tickets[code];

    if (ticket && !ticket.checked_in) {
      ticket.checked_in = true;
      ticket.time = timeNow();
      checkedIn++;
      updateProgress();
      showResult("ok", "bi-check-lg", ticket.name,
                 "Roll " + ticket.roll_no + " · checked in at " + ticket.time);
    } else if (ticket) {
      showResult("warn", "bi-exclamation-lg", "Already checked in",
                 ticket.name + " came in at " + ticket.time);
    } else if (data.other[code]) {
      showResult("bad", "bi-x-lg", "Wrong event",
                 "This ticket is for " + data.other[code] + ".");
    } else {
      showResult("bad", "bi-question-lg", "Ticket not found",
                 code + " is not a valid registration ID.");
    }
  }


  /* ---------- 2. Show the result card ---------- */
  function showResult(kind, icon, title, text) {
    el.result.className = "scan-result scan-result--" + kind;
    el.icon.innerHTML = '<i class="bi ' + icon + '"></i>';
    el.title.textContent = title;
    el.text.textContent = text;

    // Short vibration on phones that support it (long buzz for problems)
    if (navigator.vibrate) navigator.vibrate(kind === "ok" ? 80 : [60, 60, 60]);
  }

  function updateProgress() {
    var pct = Math.round(checkedIn * 100 / data.total);
    el.countIn.textContent = checkedIn;
    el.countPct.textContent = pct + "%";
    el.bar.style.width = pct + "%";
    el.bar.parentElement.setAttribute("aria-valuenow", checkedIn);
  }

  function timeNow() {
    return new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  }


  /* ---------- 3. Camera ---------- */
  el.start.addEventListener("click", function () {
    if (!window.Html5Qrcode) {
      showResult("bad", "bi-camera-video-off", "Scanner did not load",
                 "Check the internet connection, or enter the ID below.");
      return;
    }
    scanner = new Html5Qrcode("reader");
    scanner.start(
      { facingMode: "environment" },                     // back camera on phones
      { fps: 10, qrbox: { width: 220, height: 220 } },
      onScan
    ).then(function () {
      el.idle.classList.add("d-none");
      el.stop.classList.remove("d-none");
    }).catch(function () {
      scanner = null;
      showResult("bad", "bi-camera-video-off", "Camera not available",
                 "Allow camera access, or enter the ID below.");
    });
  });

  el.stop.addEventListener("click", function () {
    if (!scanner) return;
    scanner.stop().then(function () {
      scanner.clear();
      scanner = null;
      el.idle.classList.remove("d-none");
      el.stop.classList.add("d-none");
    });
  });

  function onScan(text) {
    if (busy) return;
    busy = true;
    checkCode(text);
    // Wait 2 seconds before reading the next ticket, so one QR is not read twice
    setTimeout(function () { busy = false; }, 2000);
  }


  /* ---------- 4. Manual entry + demo codes ---------- */
  var manualInput = document.getElementById("manual-code");
  document.getElementById("manual-form").addEventListener("submit", function (event) {
    event.preventDefault();
    if (!manualInput.value.trim()) {
      manualInput.focus();
      return;
    }
    checkCode(manualInput.value);
    manualInput.value = "";
  });

  document.querySelectorAll("[data-demo-code]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      checkCode(btn.dataset.demoCode);
    });
  });
});
