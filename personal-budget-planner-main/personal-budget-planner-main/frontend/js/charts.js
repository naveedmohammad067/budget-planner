/* Chart.js wrappers using the application's color palette */

const PALETTE = [
  "#774D78", // Deep Purple
  "#AF8EB1", // Soft Mauve
  "#4D8B82", // Deep Sage
  "#B7D0CC", // Muted Sage Green
  "#A96E88", // Plum Rose
  "#C79A6B", // Warm Ochre
  "#5E7A8C", // Slate Teal
  "#8C7294", // Dusty Violet
  "#6B8F71", // Moss
  "#B5836B", // Terracotta
];

const chartRegistry = new Map();

function destroyExisting(canvasId) {
  if (chartRegistry.has(canvasId)) {
    chartRegistry.get(canvasId).destroy();
    chartRegistry.delete(canvasId);
  }
}

export function renderCategoryDoughnut(canvasId, categories, currencySymbol = "₹") {
  destroyExisting(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof Chart === "undefined") return;

  const labels = categories.map((c) => c.category);
  const values = categories.map((c) => Number(c.amount));

  const chart = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels,
      datasets: [
        {
          data: values,
          backgroundColor: labels.map((_, idx) => PALETTE[idx % PALETTE.length]),
          borderColor: "#FFFDF8",
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom", labels: { color: "#2A202B", boxWidth: 14 } },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.label}: ${currencySymbol}${Number(ctx.parsed).toLocaleString("en-IN")}`,
          },
        },
      },
    },
  });
  chartRegistry.set(canvasId, chart);
}

export function renderIncomeExpenseBar(canvasId, series, currencySymbol = "₹") {
  destroyExisting(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof Chart === "undefined") return;

  const chart = new Chart(canvas, {
    type: "bar",
    data: {
      labels: series.map((s) => s.label),
      datasets: [
        {
          label: "Income",
          data: series.map((s) => Number(s.income)),
          backgroundColor: "#B7D0CC",
          borderColor: "#3B6B64",
          borderWidth: 1,
          borderRadius: 4,
        },
        {
          label: "Expenses",
          data: series.map((s) => Number(s.expense)),
          backgroundColor: "#774D78",
          borderColor: "#5D3B5E",
          borderWidth: 1,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          beginAtZero: true,
          ticks: {
            color: "#2A202B",
            callback: (val) => `${currencySymbol}${Number(val).toLocaleString("en-IN")}`,
          },
        },
        x: { ticks: { color: "#2A202B" } },
      },
      plugins: {
        legend: { position: "bottom", labels: { color: "#2A202B" } },
      },
    },
  });
  chartRegistry.set(canvasId, chart);
}

export function renderSpendingTrendLine(canvasId, series, currencySymbol = "₹", includeNet = false) {
  destroyExisting(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas || typeof Chart === "undefined") return;

  const datasets = [
    {
      label: "Monthly Expenses",
      data: series.map((s) => Number(s.expense)),
      borderColor: "#774D78",
      backgroundColor: "rgba(119, 77, 120, 0.14)",
      fill: true,
      tension: 0.25,
      pointRadius: 4,
    },
  ];

  if (includeNet) {
    datasets.push({
      label: "Net Savings",
      data: series.map((s) => Number(s.net_savings)),
      borderColor: "#3B6B64",
      backgroundColor: "rgba(183, 208, 204, 0.25)",
      fill: false,
      tension: 0.25,
      pointRadius: 4,
    });
  }

  const chart = new Chart(canvas, {
    type: "line",
    data: {
      labels: series.map((s) => s.label),
      datasets,
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        y: {
          ticks: {
            color: "#2A202B",
            callback: (val) => `${currencySymbol}${Number(val).toLocaleString("en-IN")}`,
          },
        },
        x: { ticks: { color: "#2A202B" } },
      },
      plugins: {
        legend: { position: "bottom", labels: { color: "#2A202B" } },
      },
    },
  });
  chartRegistry.set(canvasId, chart);
}
