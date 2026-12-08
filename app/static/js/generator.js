/* QR-STUDIO — generator page: live preview, save and download links */
(function () {
  "use strict";

  var form = document.getElementById("qr-form");
  if (!form) return;

  var csrfMeta = document.querySelector('meta[name="csrf-token"]');
  var csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";
  var previewUrl = form.getAttribute("data-preview-url");
  var saveUrl = form.getAttribute("data-save-url");

  var previewImg = document.getElementById("qr-preview");
  var placeholder = document.getElementById("preview-placeholder");
  var loading = document.getElementById("preview-loading");
  var errorBox = document.getElementById("preview-error");
  var typeLabel = document.getElementById("preview-type-label");
  var dimsLabel = document.getElementById("preview-dims");
  var eccLabel = document.getElementById("preview-ecc");
  var savedActions = document.getElementById("saved-actions");
  var previewHelp = document.getElementById("preview-help");
  var saveButton = document.getElementById("save-button");
  var saveStatus = document.getElementById("save-status");
  var dynamicWrap = document.getElementById("dynamic-wrap");
  var dynamicInput = document.getElementById("f-dynamic");
  var dynamicNote = document.getElementById("dynamic-note");

  var previewTimer = null;
  var controller = null;
  var objectUrl = null;

  function typeLabels() {
    var labels = {};
    form.querySelectorAll('input[name="qr_type"]').forEach(function (input) {
      var label = form.querySelector('label[for="' + input.id + '"]');
      labels[input.value] = label ? label.textContent.trim() : input.value;
    });
    return labels;
  }
  var LABELS = typeLabels();

  function selectedType() {
    var checked = form.querySelector('input[name="qr_type"]:checked');
    return checked ? checked.value : "url";
  }

  function updateVisibility() {
    var type = selectedType();
    form.querySelectorAll("[data-type]").forEach(function (group) {
      group.hidden = group.getAttribute("data-type") !== type;
    });
    if (typeLabel) typeLabel.textContent = LABELS[type] || type;
    if (dynamicWrap) dynamicWrap.hidden = type !== "url";
    if (type !== "url" && dynamicInput) dynamicInput.checked = false;
    if (dynamicNote) dynamicNote.hidden = !(dynamicInput && dynamicInput.checked);
    updateMeta();
  }

  function updateMeta() {
    var size = parseInt(document.getElementById("f-size").value, 10) || 640;
    var ecc = document.getElementById("f-ecc").value;
    if (dimsLabel) dimsLabel.textContent = size + " × " + size + " px";
    if (eccLabel) eccLabel.textContent = "ECC " + ecc;
    document.getElementById("size-value").textContent = size + " px";
    document.getElementById("border-value").textContent =
      document.getElementById("f-border").value;
    document.getElementById("logo-size-value").textContent =
      document.getElementById("f-logo-size").value + "%";
  }

  function hasContent() {
    var type = selectedType();
    var group = form.querySelector('[data-type="' + type + '"]');
    if (!group) return false;
    var fields = group.querySelectorAll("input:not([type=checkbox]), textarea, select");
    for (var i = 0; i < fields.length; i += 1) {
      if (fields[i].value && fields[i].value.trim() !== "") return true;
    }
    return false;
  }

  function collect() {
    var data = new FormData(form);
    var transparent = document.getElementById("logo_transparent");
    if (transparent && transparent.checked) {
      data.set("logo_background", "transparent");
    }
    return data;
  }

  function showError(message) {
    if (errorBox) errorBox.textContent = message || "";
  }

  function clearError() {
    if (errorBox) errorBox.textContent = "";
  }

  function setImage(blob) {
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    objectUrl = URL.createObjectURL(blob);
    previewImg.src = objectUrl;
    previewImg.hidden = false;
    placeholder.hidden = true;
  }

  function requestPreview() {
    if (!hasContent()) {
      previewImg.hidden = true;
      if (objectUrl) {
        URL.revokeObjectURL(objectUrl);
        objectUrl = null;
      }
      placeholder.hidden = false;
      clearError();
      return;
    }
    if (controller) controller.abort();
    controller = new AbortController();
    loading.classList.add("show");
    fetch(previewUrl, {
      method: "POST",
      body: collect(),
      headers: { "X-CSRFToken": csrfToken },
      signal: controller.signal,
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().catch(function () { return {}; }).then(function (data) {
            showError(data.error || "Check the content fields and try again.");
            previewImg.hidden = true;
            placeholder.hidden = false;
          });
        }
        return response.blob().then(function (blob) {
          clearError();
          setImage(blob);
        });
      })
      .catch(function (error) {
        if (error.name !== "AbortError") {
          showError("Could not reach the server. Check your connection and try again.");
        }
      })
      .finally(function () {
        loading.classList.remove("show");
      });
  }

  function schedulePreview(delay) {
    window.clearTimeout(previewTimer);
    previewTimer = window.setTimeout(requestPreview, typeof delay === "number" ? delay : 350);
  }

  // Type switching
  form.querySelectorAll('input[name="qr_type"]').forEach(function (input) {
    input.addEventListener("change", function () {
      updateVisibility();
      schedulePreview(60);
    });
  });

  // Generic inputs (debounced)
  form.querySelectorAll("input, textarea, select").forEach(function (field) {
    if (field.name === "qr_type") return;
    var eventName = field.tagName === "SELECT" || field.type === "color" || field.type === "radio" || field.type === "file"
      ? "change"
      : "input";
    field.addEventListener(eventName, function () {
      updateMeta();
      schedulePreview(field.type === "file" ? 60 : 350);
    });
  });

  // Colour pickers and their hex text inputs
  form.querySelectorAll("[data-swatch-text]").forEach(function (textInput) {
    var key = textInput.getAttribute("data-swatch-text");
    var colorInput = form.querySelector('input[type="color"][name="' + key + '"]');
    if (!colorInput) return;
    colorInput.addEventListener("input", function () {
      textInput.value = colorInput.value;
    });
    textInput.addEventListener("input", function () {
      if (/^#?[0-9a-fA-F]{6}$/.test(textInput.value.trim())) {
        colorInput.value = textInput.value.trim().startsWith("#")
          ? textInput.value.trim()
          : "#" + textInput.value.trim();
      }
    });
  });

  // Dynamic toggle note
  if (dynamicInput) {
    dynamicInput.addEventListener("change", function () {
      if (dynamicNote) dynamicNote.hidden = !dynamicInput.checked;
    });
  }

  // Geolocation helper
  var locationButton = document.getElementById("use-location");
  if (locationButton) {
    locationButton.addEventListener("click", function () {
      if (!navigator.geolocation) {
        showError("Geolocation is not available in this browser.");
        return;
      }
      locationButton.disabled = true;
      locationButton.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Locating…';
      navigator.geolocation.getCurrentPosition(
        function (position) {
          document.getElementById("f-latitude").value = position.coords.latitude.toFixed(6);
          document.getElementById("f-longitude").value = position.coords.longitude.toFixed(6);
          locationButton.disabled = false;
          locationButton.innerHTML = '<i class="bi bi-crosshair"></i> Use my current location';
          schedulePreview(60);
        },
        function () {
          locationButton.disabled = false;
          locationButton.innerHTML = '<i class="bi bi-crosshair"></i> Use my current location';
          showError("Location permission was denied. Enter coordinates manually.");
        },
        { enableHighAccuracy: true, timeout: 10000 }
      );
    });
  }

  // Save
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    clearError();
    if (saveStatus) {
      saveStatus.textContent = "";
      saveStatus.className = "small-note mt-2 mb-0";
    }

    var original = saveButton.innerHTML;
    saveButton.disabled = true;
    saveButton.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Saving…';

    fetch(saveUrl, {
      method: "POST",
      body: collect(),
      headers: { "X-CSRFToken": csrfToken },
    })
      .then(function (response) {
        return response.json().then(function (data) {
          return { ok: response.ok && data.ok, data: data };
        });
      })
      .then(function (result) {
        if (!result.ok) {
          showError(result.data.error || "The QR code could not be saved.");
          if (saveStatus) {
            saveStatus.textContent = result.data.error || "Please review the form.";
            saveStatus.className = "small-note mt-2 mb-0 text-danger";
          }
          return;
        }
        var data = result.data;
        savedActions.hidden = false;
        if (previewHelp) previewHelp.hidden = true;
        Object.keys(data.downloads || {}).forEach(function (fmt) {
          var link = savedActions.querySelector('[data-download="' + fmt + '"]');
          if (link) link.setAttribute("href", data.downloads[fmt]);
        });
        var detailLink = document.getElementById("detail-link");
        var editLink = document.getElementById("edit-link");
        if (detailLink) detailLink.setAttribute("href", data.view_url);
        if (editLink) editLink.setAttribute("href", data.edit_url);
        if (saveStatus) {
          saveStatus.textContent = '"' + data.title + '" saved. Download links are on the right.';
          saveStatus.className = "small-note mt-2 mb-0 text-success";
        }
        savedActions.scrollIntoView({ behavior: "smooth", block: "nearest" });
      })
      .catch(function () {
        showError("Saving failed. Check your connection and try again.");
      })
      .finally(function () {
        saveButton.disabled = false;
        saveButton.innerHTML = original;
      });
  });

  // Reset restores defaults and hides download links
  var resetButton = document.getElementById("reset-button");
  if (resetButton) {
    resetButton.addEventListener("click", function () {
      window.setTimeout(function () {
        savedActions.hidden = true;
        if (previewHelp) previewHelp.hidden = false;
        if (saveStatus) saveStatus.textContent = "";
        form.querySelectorAll("[data-swatch-text]").forEach(function (textInput) {
          var key = textInput.getAttribute("data-swatch-text");
          var colorInput = form.querySelector('input[type="color"][name="' + key + '"]');
          if (colorInput) textInput.value = colorInput.value;
        });
        updateVisibility();
        updateMeta();
        previewImg.hidden = true;
        placeholder.hidden = false;
        clearError();
      }, 0);
    });
  }

  updateVisibility();
  updateMeta();
  if (hasContent()) {
    requestPreview();
  }
})();
