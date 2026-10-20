/**
 * map.js — Leaflet map initialisation and layer management.
 * ─────────────────────────────────────────────────────────
 * Creates the map, loads GeoJSON layers from the Flask API,
 * and provides helper functions for toggling / reloading layers.
 */

// ── Globals ─────────────────────────────────────────
let map;
let zonesLayer = null;
let facilitiesLayer = null;
let recommendationsLayer = null;

// ── Colour ramp for priority scores ─────────────────
function getPriorityColor(score) {
    if (score == null) return '#475569';
    if (score > 0.75) return '#ef4444';   // critical
    if (score > 0.50) return '#f97316';   // high
    if (score > 0.25) return '#eab308';   // medium
    return '#22c55e';                     // low
}

function getPriorityLabel(score) {
    if (score == null) return 'N/A';
    if (score > 0.75) return 'critical';
    if (score > 0.50) return 'high';
    if (score > 0.25) return 'medium';
    return 'low';
}

function formatNumber(n) {
    if (n == null) return '—';
    return n.toLocaleString('en-IN');
}

// ── Initialise map ──────────────────────────────────
function initMap() {
    map = L.map('map', {
        zoomControl: true,
        attributionControl: true,
    }).setView([12.9716, 77.5946], 12);   // Bangalore default

    // Dark tile layer (CartoDB Dark Matter)
    L.tileLayer(
        'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',
        {
            attribution: '&copy; <a href="https://carto.com/">CARTO</a> · OSM',
            subdomains: 'abcd',
            maxZoom: 19,
        }
    ).addTo(map);

    // Load all layers
    loadZones();
    loadFacilities();
    loadRecommendations();
    loadStats();
}

// ── Zones Layer (Choropleth) ────────────────────────
function loadZones() {
    fetch('/api/zones')
        .then(r => r.json())
        .then(data => {
            if (data.error) { console.warn(data.error); return; }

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
                    const html = `
                        <div class="popup-title">${p.zone_name || p.zone_id}</div>
                        <div class="popup-row">
                            <span class="popup-label">Population</span>
                            <span class="popup-value">${formatNumber(p.population)}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Facilities</span>
                            <span class="popup-value">${p.num_facilities ?? '—'}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Accessibility</span>
                            <span class="popup-value">${p.accessibility != null ? p.accessibility.toFixed(3) : '—'}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Predicted Demand</span>
                            <span class="popup-value">${formatNumber(p.predicted_demand)}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Gap</span>
                            <span class="popup-value">${p.infrastructure_gap != null ? Math.round(p.infrastructure_gap) : '—'}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Priority</span>
                            <span class="popup-value">
                                <span class="priority-badge ${label}">
                                    ${p.priority_score != null ? p.priority_score.toFixed(3) : '—'}
                                </span>
                            </span>
                        </div>
                    `;
                    layer.bindPopup(html, { maxWidth: 280 });

                    // Hover highlight
                    layer.on('mouseover', () => {
                        layer.setStyle({ weight: 2, color: '#6366f1', fillOpacity: 0.75 });
                        layer.bringToFront();
                    });
                    layer.on('mouseout', () => {
                        zonesLayer.resetStyle(layer);
                    });
                }
            }).addTo(map);

            // Fit bounds to zones
            if (zonesLayer.getBounds().isValid()) {
                map.fitBounds(zonesLayer.getBounds(), { padding: [20, 20] });
            }

            // Trigger chart updates (defined in charts.js)
            if (typeof updateCharts === 'function') updateCharts(data);
        })
        .catch(err => console.error('Failed to load zones:', err));
}

// ── Facilities Layer (Circle Markers) ───────────────
function loadFacilities() {
    fetch('/api/facilities')
        .then(r => r.json())
        .then(data => {
            if (data.error) { console.warn(data.error); return; }

            if (facilitiesLayer) map.removeLayer(facilitiesLayer);

            facilitiesLayer = L.geoJSON(data, {
                pointToLayer: (feature, latlng) => {
                    return L.circleMarker(latlng, {
                        radius: 5,
                        fillColor: '#6366f1',
                        color: 'rgba(99,102,241,0.4)',
                        weight: 1,
                        fillOpacity: 0.85,
                    });
                },
                onEachFeature: (feature, layer) => {
                    const p = feature.properties;
                    layer.bindPopup(`
                        <div class="popup-title">${p.name || 'Facility'}</div>
                        <div class="popup-row">
                            <span class="popup-label">Type</span>
                            <span class="popup-value">${p.facility_type || '—'}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">ID</span>
                            <span class="popup-value">${p.facility_id || '—'}</span>
                        </div>
                    `, { maxWidth: 240 });
                }
            }).addTo(map);
        })
        .catch(err => console.error('Failed to load facilities:', err));
}

// ── Recommendations Layer (Pulsing Markers) ─────────
function loadRecommendations() {
    fetch('/api/recommendations')
        .then(r => r.json())
        .then(data => {
            if (data.error) { console.warn(data.error); return; }

            if (recommendationsLayer) map.removeLayer(recommendationsLayer);

            recommendationsLayer = L.geoJSON(data, {
                pointToLayer: (feature, latlng) => {
                    return L.circleMarker(latlng, {
                        radius: 8,
                        fillColor: '#f59e0b',
                        color: '#f59e0b',
                        weight: 2,
                        fillOpacity: 0.7,
                        className: 'recommendation-marker',
                    });
                },
                onEachFeature: (feature, layer) => {
                    const p = feature.properties;
                    layer.bindPopup(`
                        <div class="popup-title">⭐ Recommended Site</div>
                        <div class="popup-row">
                            <span class="popup-label">Zone</span>
                            <span class="popup-value">${p.zone_id || '—'}</span>
                        </div>
                        <div class="popup-row">
                            <span class="popup-label">Priority Score</span>
                            <span class="popup-value">${p.priority_score != null ? p.priority_score.toFixed(3) : '—'}</span>
                        </div>
                    `, { maxWidth: 240 });
                }
            }).addTo(map);
        })
        .catch(err => console.error('Failed to load recommendations:', err));
}

// ── Stats Bar ───────────────────────────────────────
function loadStats() {
    fetch('/api/stats')
        .then(r => r.json())
        .then(stats => {
            const set = (id, val) => {
                const el = document.querySelector(`#${id} .stat-value`);
                if (el) el.textContent = val;
            };

            set('stat-pop', stats.total_population != null ? formatNumber(stats.total_population) : '—');
            set('stat-zones', stats.total_zones ?? '—');
            set('stat-facilities', stats.total_facilities ?? '—');
            set('stat-access', stats.avg_accessibility ?? '—');
            set('stat-recommendations', stats.total_recommendations ?? '—');
        })
        .catch(err => console.error('Failed to load stats:', err));
}

// ── Layer toggle helpers (called from controls.js) ──
function toggleLayer(layer, visible) {
    if (!layer) return;
    if (visible) {
        if (!map.hasLayer(layer)) map.addLayer(layer);
    } else {
        if (map.hasLayer(layer)) map.removeLayer(layer);
    }
}

// ── Init on DOM ready ───────────────────────────────
document.addEventListener('DOMContentLoaded', initMap);
