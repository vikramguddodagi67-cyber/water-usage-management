/**
 * Live automatic consumption calculator & validation for the water meter reading form.
 */
document.addEventListener("DOMContentLoaded", () => {
  const prevInput = document.getElementById("previous_reading");
  const currInput = document.getElementById("current_reading");
  const previewEl = document.getElementById("consumptionPreview");
  const statusEl = document.getElementById("consumptionStatusText");
  const submitBtn = document.getElementById("submitReadingBtn");

  if (!prevInput || !currInput || !previewEl || !statusEl) {
    return;
  }

  const updateCalculation = () => {
    const prev = parseFloat(prevInput.value);
    const curr = parseFloat(currInput.value);

    if (Number.isNaN(prev) || Number.isNaN(curr)) {
      previewEl.textContent = "0.00 L";
      previewEl.style.color = "var(--blue-700)";
      statusEl.textContent = "Enter both meter readings to preview consumption";
      if (submitBtn) submitBtn.disabled = false;
      return;
    }

    const diff = curr - prev;
    if (diff < 0) {
      previewEl.textContent = "Invalid";
      previewEl.style.color = "var(--danger-text)";
      statusEl.textContent = "Current reading must be greater than or equal to previous reading.";
      if (submitBtn) submitBtn.disabled = true;
      return;
    }

    previewEl.textContent = `${diff.toLocaleString(undefined, {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })} L`;
    previewEl.style.color = "var(--blue-700)";
    statusEl.textContent = "Calculated automatically (Current − Previous)";
    if (submitBtn) submitBtn.disabled = false;
  };

  prevInput.addEventListener("input", updateCalculation);
  currInput.addEventListener("input", updateCalculation);
  updateCalculation();
});
