/* Client-side helpers (plain JavaScript, no libraries).
   Server-side Django validation is always the final authority. */
(function () {
  "use strict";

  var ALLOWED = ["jpg", "jpeg", "png", "webp"];
  var MAX_BYTES = 2 * 1024 * 1024;

  // Dismissible messages
  document.querySelectorAll(".alert-close").forEach(function (btn) {
    btn.addEventListener("click", function () { btn.parentElement.remove(); });
  });

  // Image file input: check extension + size before upload and show a preview
  document.querySelectorAll("input[data-image-input]").forEach(function (input) {
    input.addEventListener("change", function () {
      var preview = document.getElementById("image-preview");
      input.setCustomValidity("");
      if (preview) { preview.hidden = true; }
      var file = input.files && input.files[0];
      if (!file) { return; }
      var ext = file.name.split(".").pop().toLowerCase();
      if (ALLOWED.indexOf(ext) === -1) {
        input.setCustomValidity("Please choose a JPG, PNG or WEBP image.");
      } else if (file.size > MAX_BYTES) {
        input.setCustomValidity("Image must be 2 MB or smaller.");
      }
      if (input.validationMessage) {
        input.reportValidity();
        input.value = "";
        return;
      }
      if (preview) { preview.src = URL.createObjectURL(file); preview.hidden = false; }
    });
  });

  // Date/time fields must be in the future (matches the Django server-side rule)
  document.querySelectorAll('input[type="datetime-local"]').forEach(function (input) {
    function check() {
      input.setCustomValidity("");
      if (input.value && new Date(input.value) <= new Date() && !input.dataset.allowPast) {
        input.setCustomValidity("Please choose a date and time in the future.");
      }
    }
    // Editing an existing (possibly past) workshop: only enforce when the value is changed.
    var original = input.value;
    input.addEventListener("input", function () {
      input.dataset.allowPast = input.value === original ? "1" : "";
      check();
    });
    input.dataset.allowPast = "1";
  });

  // Highlight invalid fields as soon as the user leaves them
  document.querySelectorAll("form[data-validate]").forEach(function (form) {
    form.querySelectorAll("input, select, textarea").forEach(function (field) {
      field.addEventListener("blur", function () {
        field.classList.toggle("is-invalid", !field.checkValidity());
      });
      field.addEventListener("input", function () {
        if (field.checkValidity()) { field.classList.remove("is-invalid"); }
      });
    });
    form.addEventListener("submit", function (event) {
      if (!form.checkValidity()) {
        event.preventDefault();
        var first = form.querySelector(":invalid");
        form.querySelectorAll(":invalid").forEach(function (f) { f.classList.add("is-invalid"); });
        if (first) { first.focus(); first.reportValidity(); }
      }
    });
  });
})();
