/* main.js — small helpers used on every page (vanilla JavaScript, no jQuery). */

document.addEventListener("DOMContentLoaded", function () {
  // Turn on Bootstrap tooltips (used by the icon-only sidebar buttons).
  // On phones the sidebar is a bottom bar, so tooltips are skipped there.
  if (window.matchMedia("(min-width: 768px)").matches) {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) {
      new bootstrap.Tooltip(el);
    });
  }

  // Form validation for every <form data-validate> (login, register).
  document.querySelectorAll("form[data-validate]").forEach(setUpValidation);

  // Any element with data-toast="message" shows that message when clicked.
  document.querySelectorAll("[data-toast]").forEach(function (el) {
    el.addEventListener("click", function () { showToast(el.dataset.toast); });
  });

  // "Share" buttons: phone share sheet if available, otherwise copy the link.
  document.querySelectorAll("[data-share]").forEach(function (el) {
    el.addEventListener("click", function () { shareLink(el.dataset.title, el.dataset.url); });
  });
});


/* ---------- Toast: small message at the bottom of the screen ---------- */
var toastTimer;
function showToast(message) {
  var toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.classList.add("is-shown");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(function () { toast.classList.remove("is-shown"); }, 3000);
}


/* ---------- Share ---------- */
function shareLink(title, url) {
  if (navigator.share) {
    navigator.share({ title: title, url: url }).catch(function () {});  // user closed the sheet
  } else if (navigator.clipboard) {
    navigator.clipboard.writeText(url).then(
      function () { showToast("Link copied: " + title); },
      function () { showToast(url); }
    );
  } else {
    showToast(url);
  }
}


/* ---------- Form validation ----------
   Uses the HTML attributes on each field (required, minlength, pattern, type="email")
   and shows our own message under the field instead of the browser's popup. */

function errorMessage(field) {
  var label = field.labels[0] ? field.labels[0].textContent.trim() : "This field";
  var v = field.validity;

  if (v.valueMissing) {
    return field.tagName === "SELECT" ? "Please choose your " + label.toLowerCase() + "."
                                      : label + " is required.";
  }
  if (v.typeMismatch && field.type === "email") return "Enter a valid email, e.g. you@college.edu.np.";
  if (v.tooShort) return label + " must be at least " + field.minLength + " characters.";
  if (v.patternMismatch && field.name === "roll_no") return "Roll no. must be a number.";
  if (v.patternMismatch) return label + " is not in the right format.";
  return "";
}

function checkField(field) {
  // Trim spaces so "   " does not count as filled in
  if (field.tagName === "INPUT" && field.type !== "password") field.value = field.value.trim();

  var message = errorMessage(field);
  var errorBox = document.getElementById(field.id + "-error");

  field.classList.toggle("is-invalid", message !== "");
  field.setAttribute("aria-invalid", message !== "" ? "true" : "false");
  if (errorBox) errorBox.textContent = message;
  return message === "";
}

function setUpValidation(form) {
  var fields = form.querySelectorAll("input, select, textarea");

  // After the first submit attempt, re-check a field as soon as it changes
  fields.forEach(function (field) {
    field.addEventListener("blur", function () {
      if (form.dataset.tried) checkField(field);
    });
    field.addEventListener("input", function () {
      if (field.classList.contains("is-invalid")) checkField(field);
    });
  });

  form.addEventListener("submit", function (event) {
    form.dataset.tried = "yes";
    var firstBad = null;

    fields.forEach(function (field) {
      if (!checkField(field) && !firstBad) firstBad = field;
    });

    if (firstBad) {
      event.preventDefault();   // stop sending the form
      firstBad.focus();         // take the user to the first problem
    }
  });
}
