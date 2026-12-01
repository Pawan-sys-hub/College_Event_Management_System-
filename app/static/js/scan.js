/* scan.js — ticket scanning for organizers (/organizer/scan).

   1. The camera (html5-qrcode library) reads the QR -> the secret token inside it.
      Or the organizer types the short code (CEMS-00042) in the manual box.
   2. sendCode() POSTs it to /api/scan with the event id and the CSRF token.
   3. The server checks the ticket, saves the check-in, and answers with one of:
        success | already_checked_in | wrong_event | invalid
   4. showResult() shows the matching card; the progress bar uses the counts in the answer. */

document.addEventListener("DOMContentLoaded", function () {
  var page = document.getElementById("scan-page");
  if (!page) return;
  var eventId = Number(page.dataset.eventId);
  var apiUrl = page.dataset.api;
  var csrfToken = document.querySelector('meta[name="csrf-token"]').content;

  var el = {
    result: document.getElementById("scan-result"),
    icon: document.getElementById("result-icon"),
    title: document.getElementById("result-title"),
    text: document.getElementById("result-text"),
    idle: document.getElementById("scanner-idle"),
    start: document.getElementById("cam-start"),
    stop: document.getElementById("cam-stop"),
    countIn: document.getElementById("count-in"),
    countTotal: document.getElementById("count-total"),
    countPct: document.getElementById("count-pct"),
    bar: document.getElementById("count-bar"),
  };

  var scanner = null;        // the Html5Qrcode object while the camera is on
  var busy = false;          // ignore new reads while a request / result is showing


  /* ---------- 1. Send a code to the server ---------- */
  function sendCode(code) {
    code = code.trim();
    if (!code || busy) return;
    busy = true;

    fetch(apiUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify({ token: code, event_id: eventId }),
    })
      .then(function (response) { return response.json(); })
      .then(function (data) {
        if (data.result === "error") {
          showResult("bad", "bi-x-lg", "Not allowed", data.message);
        } else {
          showAnswer(data);
          updateProgress(data);
        }
      })
      .catch(function () {
        showResult("bad", "bi-wifi-off", "No connection", "Check the internet and try again.");
      })
      .finally(function () {
        // wait 2 seconds before the next scan, so one QR is not read many times
        setTimeout(function () { busy = false; }, 2000);
      });
  }


  /* ---------- 2. Show what the server said ---------- */
  function showAnswer(data) {
    if (data.result === "success") {
      showResult("ok", "bi-check-lg", data.name, "Roll " + data.roll_no + " · checked in at " + data.time);
    } else if (data.result === "already_checked_in") {
      showResult("warn", "bi-exclamation-lg", "Already checked in", data.name + " came in at " + data.time);
    } else if (data.result === "wrong_event") {
      showResult("bad", "bi-x-lg", "Wrong event", data.message);
    } else {
      showResult("bad", "bi-question-lg", "Invalid ticket", data.message);
    }
  }

  function showResult(kind, icon, title, text) {
    el.result.className = "scan-result scan-result--" + kind;
    el.icon.innerHTML = '<i class="bi ' + icon + '"></i>';
    el.title.textContent = title;
    el.text.textContent = text;
    // Short vibration on phones (long buzz for problems)
    if (navigator.vibrate) navigator.vibrate(kind === "ok" ? 80 : [60, 60, 60]);
  }

  function updateProgress(data) {
    el.countIn.textContent = data.checked_in;
    el.countTotal.textContent = data.total;
    el.countPct.textContent = data.percent + "%";
    el.bar.style.width = data.percent + "%";
    el.bar.parentElement.setAttribute("aria-valuenow", data.checked_in);
    el.bar.parentElement.setAttribute("aria-valuemax", data.total);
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
      sendCode                                           // called with the text inside the QR
    ).then(function () {
      el.idle.classList.add("d-none");
      el.stop.classList.remove("d-none");
    }).catch(function () {
      scanner = null;
      showResult("bad", "bi-camera-video-off", "Camera not available",
                 "Allow camera access (works on localhost or https), or enter the ID below.");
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


  /* ---------- 4. Manual entry + demo codes ---------- */
  var manualInput = document.getElementById("manual-code");
  document.getElementById("manual-form").addEventListener("submit", function (event) {
    event.preventDefault();
    if (!manualInput.value.trim()) {
      manualInput.focus();
      return;
    }
    sendCode(manualInput.value);
    manualInput.value = "";
  });

  document.querySelectorAll("[data-demo-code]").forEach(function (btn) {
    btn.addEventListener("click", function () { sendCode(btn.dataset.demoCode); });
  });
});
