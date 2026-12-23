/**
 * Chart.js visualizations for User and Admin dashboards.
 */
document.addEventListener("DOMContentLoaded", () => {
  if (typeof Chart === "undefined") {
    return;
  }

  Chart.defaults.font.family = '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif';
  Chart.defaults.color = "#64748b";

  // -------------------------------------------------------------------------
  // User Dashboard Charts
  // -------------------------------------------------------------------------
  const userDataScript = document.getElementById("userChartData");
  if (userDataScript) {
    const data = JSON.parse(userDataScript.textContent);

    const monthlyCanvas = document.getElementById("monthlyConsumptionChart");
    if (monthlyCanvas) {
      new Chart(monthlyCanvas, {
        type: "bar",
        data: {
          labels: data.monthly_labels,
          datasets: [
            {
              label: "Monthly Usage (L)",
              data: data.monthly_values,
              backgroundColor: "rgba(37, 99, 235, 0.85)",
              borderRadius: 6,
              maxBarThickness: 40,
            },
            {
              label: "Monthly Limit (L)",
              data: data.monthly_limit_line,
              type: "line",
              borderColor: "#0ea5e9",
              borderDash: [6, 4],
              borderWidth: 2,
              pointRadius: 0,
              fill: false,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom" },
          },
          scales: {
            y: {
              beginAtZero: true,
              grid: { color: "#f1f5f9" },
            },
            x: {
              grid: { display: false },
            },
          },
        },
      });
    }

    const trendCanvas = document.getElementById("recentTrendChart");
    if (trendCanvas) {
      new Chart(trendCanvas, {
        type: "line",
        data: {
          labels: data.trend_labels.length ? data.trend_labels : ["No readings yet"],
          datasets: [
            {
              label: "Consumption (L)",
              data: data.trend_values.length ? data.trend_values : [0],
              borderColor: "#2563eb",
              backgroundColor: "rgba(59, 130, 246, 0.14)",
              fill: true,
              tension: 0.35,
              pointRadius: 4,
              pointBackgroundColor: "#1d4ed8",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: { position: "bottom" },
          },
          scales: {
            y: {
              beginAtZero: true,
              grid: { color: "#f1f5f9" },
            },
            x: {
              grid: { display: false },
            },
          },
        },
      });
    }
  }

  // -------------------------------------------------------------------------
  // Admin Dashboard Charts
  // -------------------------------------------------------------------------
  const adminDataScript = document.getElementById("adminChartData");
  if (adminDataScript) {
    const data = JSON.parse(adminDataScript.textContent);

    const adminMonthlyCanvas = document.getElementById("adminMonthlyChart");
    if (adminMonthlyCanvas) {
      new Chart(adminMonthlyCanvas, {
        type: "bar",
        data: {
          labels: data.monthly_labels,
          datasets: [
            {
              label: "System Consumption (L)",
              data: data.monthly_values,
              backgroundColor: "rgba(37, 99, 235, 0.85)",
              borderRadius: 6,
              maxBarThickness: 42,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "bottom" } },
          scales: {
            y: { beginAtZero: true, grid: { color: "#f1f5f9" } },
            x: { grid: { display: false } },
          },
        },
      });
    }

    const topUsersCanvas = document.getElementById("adminTopUsersChart");
    if (topUsersCanvas) {
      new Chart(topUsersCanvas, {
        type: "bar",
        data: {
          labels: data.top_user_labels.length ? data.top_user_labels : ["No users"],
          datasets: [
            {
              label: "Current Month (L)",
              data: data.top_user_values.length ? data.top_user_values : [0],
              backgroundColor: "rgba(14, 165, 233, 0.85)",
              borderRadius: 6,
              maxBarThickness: 32,
            },
          ],
        },
        options: {
          indexAxis: "y",
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "bottom" } },
          scales: {
            x: { beginAtZero: true, grid: { color: "#f1f5f9" } },
            y: { grid: { display: false } },
          },
        },
      });
    }
  }
});
