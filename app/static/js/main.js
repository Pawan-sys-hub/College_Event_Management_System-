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

  // Any element with data-print opens the print dialog ("Save as PDF").
  document.querySelectorAll("[data-print]").forEach(function (el) {
    el.addEventListener("click", function () { window.print(); });
  });

  // Any element with data-toast="message" shows that message when clicked.
  document.querySelectorAll("[data-toast]").forEach(function (el) {
    el.addEventListener("click", function () { showToast(el.dataset.toast); });
  });

  // Delete pop-up (partials/_delete_modal.html): the Delete button that opened it
  // tells us which URL to POST to and which name to show.
  var deleteModal = document.getElementById("delete-modal");
  if (deleteModal) {
    deleteModal.addEventListener("show.bs.modal", function (event) {
      var btn = event.relatedTarget;
      document.getElementById("delete-form").action = btn.dataset.deleteUrl;
      document.getElementById("delete-name").textContent = btn.dataset.deleteName;
    });
  }

  // <form data-confirm="Are you sure?">: ask before sending (e.g. cancel a registration)
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  // <select data-autosubmit>: changing it sends its form (filters on Manage events)
  document.querySelectorAll("select[data-autosubmit]").forEach(function (sel) {
    sel.addEventListener("change", function () { sel.form.submit(); });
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
   Uses the HTML attributes on each field (required, minlength, min, pattern, type="email")
   plus three of our own:
     data-after="start"   this date-time must be after the field with id "start"
     data-before="start"  this date-time must be before the field with id "start"
     data-max-mb="2"      chosen file must be an image smaller than 2 MB
     data-msg="..."       message to show when data-after / data-before fails
   and shows our own message under the field instead of the browser's popup. */

function labelOf(field) {
  return field.labels[0] ? field.labels[0].textContent.trim() : "This field";
}

// Our own rules. Returns a message, or "" when the field is fine.
function customError(field) {
  var other;
  if (field.dataset.after && field.value) {
    other = document.getElementById(field.dataset.after);
    if (other.value && field.value <= other.value) {
      return field.dataset.msg || labelOf(field) + " must be after " + labelOf(other).toLowerCase() + ".";
    }
  }
  if (field.dataset.before && field.value) {
    other = document.getElementById(field.dataset.before);
    if (other.value && field.value >= other.value) {
      return field.dataset.msg || labelOf(field) + " must be before " + labelOf(other).toLowerCase() + ".";
    }
  }
  if (field.dataset.maxMb && field.files && field.files[0]) {
    var file = field.files[0];
    if (file.type.indexOf("image/") !== 0) return "Please choose a JPG or PNG image.";
    if (file.size > field.dataset.maxMb * 1024 * 1024) return "Image must be smaller than " + field.dataset.maxMb + " MB.";
  }
  return "";
}

function errorMessage(field) {
  var label = labelOf(field);
  var v = field.validity;

  if (v.valueMissing) {
    return field.tagName === "SELECT" ? "Please choose the " + label.toLowerCase() + "."
                                      : label + " is required.";
  }
  if (v.badInput) return "Enter a valid " + label.toLowerCase() + ".";
  if (v.typeMismatch && field.type === "email") return "Enter a valid email, e.g. you@college.edu.np.";
  // (checked by hand too: browsers only apply minlength to text the user typed)
  if (v.tooShort || (field.minLength > 0 && field.value && field.value.length < field.minLength)) {
    return label + " must be at least " + field.minLength + " characters.";
  }
  if (v.rangeUnderflow) return label + " must be " + field.min + " or more.";
  if (v.rangeOverflow) return label + " must be " + field.max + " or less.";
  if (v.stepMismatch) return label + " must be a whole number.";
  if (v.patternMismatch && field.name === "roll_no") return "Roll no. must be a number.";
  if (v.patternMismatch) return label + " is not in the right format.";
  return customError(field);
}

function checkField(field) {
  // Trim spaces so "   " does not count as filled in
  if ((field.tagName === "INPUT" || field.tagName === "TEXTAREA") &&
      ["password", "file", "number", "datetime-local"].indexOf(field.type) === -1) {
    field.value = field.value.trim();
  }

  var message = errorMessage(field);
  var errorBox = document.getElementById(field.id + "-error");

  field.classList.toggle("is-invalid", message !== "");
  field.setAttribute("aria-invalid", message !== "" ? "true" : "false");
  if (errorBox) errorBox.textContent = message;
  return message === "";
}

function setUpValidation(form) {
  var fields = form.querySelectorAll("input:not([type=hidden]), select, textarea");

  // After the first submit attempt, re-check a field as soon as it changes
  fields.forEach(function (field) {
    field.addEventListener("blur", function () {
      if (form.dataset.tried) checkField(field);
    });
    field.addEventListener("input", function () {
      if (field.classList.contains("is-invalid")) checkField(field);
    });
    field.addEventListener("change", function () {
      if (form.dataset.tried || field.type === "file") checkField(field);
      // Changing "start" can fix or break "end" and "deadline", so re-check those too
      form.querySelectorAll('[data-after="' + field.id + '"], [data-before="' + field.id + '"]')
        .forEach(function (other) { if (other.value) checkField(other); });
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
