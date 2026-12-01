/* main.js — small helpers used on every page (vanilla JavaScript, no jQuery). */

document.addEventListener("DOMContentLoaded", function () {
  // Turn on Bootstrap tooltips (used by the icon-only sidebar buttons).
  // On phones the sidebar is a bottom bar, so tooltips are skipped there.
  if (window.matchMedia("(min-width: 768px)").matches) {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) {
      new bootstrap.Tooltip(el);
    });
  }
});
