/* QR-STUDIO — small shared interactions */
(function () {
  "use strict";

  // Confirm destructive actions declared with data-confirm.
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var message = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(message)) {
        event.preventDefault();
      }
    });
  });

  // Auto-dismiss flash notifications after 2 seconds.
  document.querySelectorAll(".flash-stack .alert").forEach(function (alert) {
    setTimeout(function () {
      if (window.bootstrap && window.bootstrap.Alert) {
        var instance = window.bootstrap.Alert.getOrCreateInstance(alert);
        instance.close();
      } else {
        alert.classList.remove("show");
        setTimeout(function () { alert.remove(); }, 200);
      }
    }, 2000);
  });

  // Copy-to-clipboard buttons.
  document.querySelectorAll("[data-copy]").forEach(function (button) {
    button.addEventListener("click", function () {
      var value = button.getAttribute("data-copy");
      if (!value) return;
      var restore = button.innerHTML;
      var done = function () {
        button.innerHTML = '<i class="bi bi-check2"></i> Copied';
        setTimeout(function () { button.innerHTML = restore; }, 1600);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(value).then(done).catch(function () {
          window.prompt("Copy this link:", value);
        });
      } else {
        window.prompt("Copy this link:", value);
      }
    });
  });
})();
