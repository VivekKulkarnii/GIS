/**
 * charts.js — Chart.js visualisations for the dashboard.
 * ─────────────────────────────────────────────────────────
 * Creates three charts:
 *   1. Priority Score Distribution (histogram via bar chart)
 *   2. Demand vs Supply (top 15 zones, grouped bar)
 *   3. Accessibility Overview (doughnut)
 */

// Chart.js global defaults for dark theme
Chart.defaults.color = '#94a3b8';
Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.font.size = 11;

let chartPriority = null;
let chartDemandSupply = null;
let chartAccessibility = null;

/**
 * Called from map.js after zones GeoJSON is loaded.
 */
function updateCharts(geojson) {
    if (!geojson || !geojson.features) return;

    const features = geojson.features.map(f => f.properties);

    updatePriorityChart(features);
    updateDemandSupplyChart(features);
    updateAccessibilityChart(features);
}

// ── 1. Priority Distribution ────────────────────────
function updatePriorityChart(features) {
    const bins = [0, 0, 0, 0];  // low, medium, high, critical
    features.forEach(p => {
        const s = p.priority_score;
        if (s == null) return;
        if (s > 0.75) bins[3]++;
        else if (s > 0.50) bins[2]++;
        else if (s > 0.25) bins[1]++;
        else bins[0]++;
    });

    const ctx = document.getElementById('chart-priority');
    if (!ctx) return;

    if (chartPriority) chartPriority.destroy();
    chartPriority = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Low', 'Medium', 'High', 'Critical'],
            datasets: [{
                label: 'Zones',
                data: bins,
                backgroundColor: [
                    'rgba(34,197,94,0.7)',
                    'rgba(234,179,8,0.7)',
                    'rgba(249,115,22,0.7)',
                    'rgba(239,68,68,0.7)',
                ],
                borderColor: [
                    '#22c55e', '#eab308', '#f97316', '#ef4444'
                ],
                borderWidth: 1,
                borderRadius: 6,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
            },
            scales: {
                y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.04)' } },
                x: { grid: { display: false } },
            }
        }
    });
}

// ── 2. Demand vs Supply (Top 15) ────────────────────
function updateDemandSupplyChart(features) {
    // Sort by priority descending, take top 15
    const sorted = [...features]
        .filter(p => p.priority_score != null)
        .sort((a, b) => (b.priority_score || 0) - (a.priority_score || 0))
        .slice(0, 15);

    const labels = sorted.map(p => p.zone_name || p.zone_id);
    const demand = sorted.map(p => p.predicted_demand || 0);
    const supply = sorted.map(p => p.num_facilities || 0);

    const ctx = document.getElementById('chart-demand-supply');
    if (!ctx) return;

    if (chartDemandSupply) chartDemandSupply.destroy();
    chartDemandSupply = new Chart(ctx, {
        type: 'bar',
        data: {
            labels,
            datasets: [
                {
                    label: 'Predicted Demand',
                    data: demand,
                    backgroundColor: 'rgba(99,102,241,0.7)',
                    borderColor: '#6366f1',
                    borderWidth: 1,
                    borderRadius: 4,
                },
                {
                    label: 'Existing Facilities',
                    data: supply,
                    backgroundColor: 'rgba(34,197,94,0.7)',
                    borderColor: '#22c55e',
                    borderWidth: 1,
                    borderRadius: 4,
                },
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: { boxWidth: 10, padding: 8 },
                },
            },
            scales: {
                y: { beginAtZero: true, grid: { color: 'rgba(255,255,255,0.04)' } },
                x: {
                    grid: { display: false },
                    ticks: {
                        maxRotation: 45,
                        minRotation: 30,
                        font: { size: 9 },
                    }
                },
            }
        }
    });
}

// ── 3. Accessibility Doughnut ───────────────────────
function updateAccessibilityChart(features) {
    // Bucket accessibility into 4 tiers
    const tiers = { 'Good (>0.75)': 0, 'Fair (0.5–0.75)': 0, 'Poor (0.25–0.5)': 0, 'Very Poor (<0.25)': 0 };
    features.forEach(p => {
        const a = p.accessibility;
        if (a == null) return;
        if (a > 0.75)       tiers['Good (>0.75)']++;
        else if (a > 0.50)  tiers['Fair (0.5–0.75)']++;
        else if (a > 0.25)  tiers['Poor (0.25–0.5)']++;
        else                tiers['Very Poor (<0.25)']++;
    });

    const ctx = document.getElementById('chart-accessibility');
    if (!ctx) return;

    if (chartAccessibility) chartAccessibility.destroy();
    chartAccessibility = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(tiers),
            datasets: [{
                data: Object.values(tiers),
                backgroundColor: [
                    'rgba(34,197,94,0.8)',
                    'rgba(234,179,8,0.8)',
                    'rgba(249,115,22,0.8)',
                    'rgba(239,68,68,0.8)',
                ],
                borderColor: 'rgba(17,24,39,0.9)',
                borderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'right',
                    labels: { boxWidth: 10, padding: 6, font: { size: 10 } },
                },
            },
            cutout: '60%',
        }
    });
}
