/**
 * Shared UI interactions: mobile sidebar drawer, dismissible alerts, delete confirmation.
 */
document.addEventListener("DOMContentLoaded", () => {
  // Dismissible flash alerts
  document.querySelectorAll(".alert-close").forEach((btn) => {
    btn.addEventListener("click", () => {
      const banner = btn.closest(".alert-banner");
      if (banner) {
        banner.remove();
      }
    });
  });

  // Mobile sidebar drawer
  const menuBtn = document.getElementById("mobileMenuBtn");
  const sidebar = document.getElementById("dashboardSidebar");
  const backdrop = document.getElementById("sidebarBackdrop");

  const closeSidebar = () => {
    if (sidebar) sidebar.classList.remove("open");
    if (backdrop) backdrop.classList.remove("open");
  };

  if (menuBtn && sidebar && backdrop) {
    menuBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      backdrop.classList.toggle("open");
    });
    backdrop.addEventListener("click", closeSidebar);
  }

  // Confirm destructive reading deletion
  document.querySelectorAll(".confirm-delete-form").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm("Remove this meter reading from your history?")) {
        event.preventDefault();
      }
    });
  });
});
