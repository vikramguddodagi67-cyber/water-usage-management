/**
 * Conservation Tips category filtering and monthly water savings estimator.
 */
document.addEventListener("DOMContentLoaded", () => {
  const filterChips = document.querySelectorAll("#tipsFilterBar .filter-chip");
  const tipCards = document.querySelectorAll("#tipsGrid .tip-card");
  const checkboxes = document.querySelectorAll(".tip-savings-checkbox");
  const savingsDisplay = document.getElementById("estimatedMonthlySavings");

  filterChips.forEach((chip) => {
    chip.addEventListener("click", () => {
      const selected = chip.getAttribute("data-category");
      filterChips.forEach((c) => c.classList.remove("active"));
      chip.classList.add("active");

      tipCards.forEach((card) => {
        const cardCat = card.getAttribute("data-category");
        card.style.display = selected === "all" || cardCat === selected ? "flex" : "none";
      });
    });
  });

  const recalculateSavings = () => {
    if (!savingsDisplay) return;
    let dailyTotal = 0;
    checkboxes.forEach((box) => {
      if (box.checked) {
        dailyTotal += parseFloat(box.getAttribute("data-daily-liters") || "0");
      }
    });
    const monthlyTotal = Math.round(dailyTotal * 30);
    savingsDisplay.textContent = `${monthlyTotal.toLocaleString()} L / month`;
  };

  checkboxes.forEach((box) => {
    box.addEventListener("change", recalculateSavings);
  });
});
