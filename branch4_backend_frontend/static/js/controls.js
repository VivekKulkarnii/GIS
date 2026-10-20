/**
 * controls.js — UI interaction handlers.
 * ─────────────────────────────────────────────────────────
 * Wires sidebar controls (layer toggles, weight sliders,
 * re-analyse button, charts toggle) to the map and API.
 */

document.addEventListener('DOMContentLoaded', () => {
    // ── Layer toggles ───────────────────────────────
    document.getElementById('toggle-zones')?.addEventListener('change', e => {
        toggleLayer(zonesLayer, e.target.checked);
    });
    document.getElementById('toggle-facilities')?.addEventListener('change', e => {
        toggleLayer(facilitiesLayer, e.target.checked);
    });
    document.getElementById('toggle-recommendations')?.addEventListener('change', e => {
        toggleLayer(recommendationsLayer, e.target.checked);
    });

    // ── Weight sliders ──────────────────────────────
    const sliderDemand = document.getElementById('weight-demand');
    const sliderGap    = document.getElementById('weight-gap');
    const sliderAccess = document.getElementById('weight-access');

    const valDemand = document.getElementById('val-demand');
    const valGap    = document.getElementById('val-gap');
    const valAccess = document.getElementById('val-access');

    function updateSliderLabels() {
        const d = parseInt(sliderDemand.value);
        const g = parseInt(sliderGap.value);
        const a = parseInt(sliderAccess.value);
        const total = d + g + a || 1;

        valDemand.textContent = (d / total).toFixed(2);
        valGap.textContent    = (g / total).toFixed(2);
        valAccess.textContent = (a / total).toFixed(2);
    }

    sliderDemand?.addEventListener('input', updateSliderLabels);
    sliderGap?.addEventListener('input', updateSliderLabels);
    sliderAccess?.addEventListener('input', updateSliderLabels);

    // ── Re-Analyse button ───────────────────────────
    document.getElementById('btn-analyze')?.addEventListener('click', () => {
        const d = parseInt(sliderDemand.value);
        const g = parseInt(sliderGap.value);
        const a = parseInt(sliderAccess.value);
        const total = d + g + a || 1;

        const weights = {
            demand:        d / total,
            gap:           g / total,
            accessibility: a / total,
        };

        // Show loading
        const overlay = document.getElementById('loading-overlay');
        overlay?.classList.remove('hidden');

        fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(weights),
        })
        .then(r => r.json())
        .then(data => {
            overlay?.classList.add('hidden');

            if (data.error) {
                alert(data.error);
                return;
            }

            // Reload zones layer with new priority scores
            if (zonesLayer) map.removeLayer(zonesLayer);
            zonesLayer = L.geoJSON(data, {
                style: feature => {
                    const ps = feature.properties.priority_score;
                    return {
                        fillColor: getPriorityColor(ps),
                        weight: 1,
                        opacity: 0.7,
                        color: 'rgba(255,255,255,0.15)',
                        fillOpacity: 0.55,
                    };
                },
                onEachFeature: (feature, layer) => {
                    const p = feature.properties;
                    const label = getPriorityLabel(p.priority_score);
                    layer.bindPopup(`
                        <div class="popup-title">${p.zone_name || p.zone_id}</div>
                        <div class="popup-row">
                            <span class="popup-label">Population</span>
                            <span class="popup-value">${formatNumber(p.population)}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Accessibility</span>
                            <span class="popup-value">${p.accessibility != null ? p.accessibility.toFixed(3) : '—'}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Priority</span>
                            <span class="popup-value">
                                <span class="priority-badge ${label}">
                                    ${p.priority_score != null ? p.priority_score.toFixed(3) : '—'}
                                </span>
                            </span>
                        </div>
                    `, { maxWidth: 280 });

                    layer.on('mouseover', () => {
                        layer.setStyle({ weight: 2, color: '#6366f1', fillOpacity: 0.75 });
                        layer.bringToFront();
                    });
                    layer.on('mouseout', () => {
                        zonesLayer.resetStyle(layer);
                    });
                }
            });

            // Re-add only if checkbox is checked
            if (document.getElementById('toggle-zones')?.checked) {
                zonesLayer.addTo(map);
            }

            // Update charts
            if (typeof updateCharts === 'function') updateCharts(data);

            // Refresh stats
            loadStats();
        })
        .catch(err => {
            overlay?.classList.add('hidden');
            console.error('Re-analyse failed:', err);
        });
    });

    // ── Charts toggle ───────────────────────────────
    const chartsToggle = document.getElementById('charts-toggle');
    const chartsContainer = document.getElementById('charts-container');
    const chevron = chartsToggle?.querySelector('.chevron');

    chartsToggle?.addEventListener('click', () => {
        chartsContainer.classList.toggle('charts-hidden');
        chevron?.classList.toggle('open');
    });
});
