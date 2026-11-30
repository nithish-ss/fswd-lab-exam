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

  // ISBN-10 / ISBN-13 check (mirrors the server-side validator)
  function isValidIsbn(value) {
    var s = value.replace(/[\s-]/g, "").toUpperCase(), i, sum = 0;
    if (/^\d{9}[\dX]$/.test(s)) {
      for (i = 0; i < 10; i++) { sum += (10 - i) * (s[i] === "X" ? 10 : parseInt(s[i], 10)); }
      return sum % 11 === 0;
    }
    if (/^\d{13}$/.test(s)) {
      for (i = 0; i < 13; i++) { sum += parseInt(s[i], 10) * (i % 2 === 0 ? 1 : 3); }
      return sum % 10 === 0;
    }
    return false;
  }
  document.querySelectorAll("input[data-isbn]").forEach(function (input) {
    input.addEventListener("input", function () {
      input.setCustomValidity(input.value && !isValidIsbn(input.value) ? "Enter a valid ISBN-10 or ISBN-13 (hyphens allowed)." : "");
    });
    input.dispatchEvent(new Event("input"));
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
