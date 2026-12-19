<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from "vue";
import L from "leaflet";
import { formatINR } from "../services/api";

const props = defineProps({
  audit: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  darkMap: { type: Boolean, default: true },
  pinMode: { type: Boolean, default: false },
  focusTarget: { type: Object, default: null },
});

const emit = defineEmits(["add-pin"]);

const mapEl = ref(null);
let map = null;
let tileLayer = null;
let corridorGroup = null;
let markerRegistry = {};
let lastPresetId = null;

const BASEMAPS = {
  dark: "https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
  light: "https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png",
};

function renderOverlay(data) {
  if (!map || !corridorGroup || !data) return;
  corridorGroup.clearLayers();
  markerRegistry = {};

  data.polylines.forEach((line) => {
    L.polyline(line, { color: "#38bdf8", weight: 3.5, opacity: 0.78 }).addTo(corridorGroup);
  });

  data.optimization.sites.forEach((site) => {
    const fillColor = site.selected
      ? "#10b981"
      : site.type === "sharp_curve"
      ? "#f43f5e"
      : "#f59e0b";

    const marker = L.circleMarker([site.lat, site.lon], {
      radius: site.selected ? 8 : 6,
      fillColor,
      color: site.selected ? "#ecfdf5" : "#0f172a",
      weight: site.selected ? 2 : 1.5,
      fillOpacity: 0.92,
    });

    marker.bindPopup(`
      <div style="min-width:230px;">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;">
          <b style="color:#38bdf8;">${site.id} · ${site.label}</b>
          <span style="font-size:10px;padding:2px 6px;border-radius:4px;background:${
            site.selected ? "#065f46" : "#334155"
          };color:#fff;">${site.selected ? "FUNDED" : "UNFUNDED"}</span>
        </div>
        <div style="color:#cbd5e1;margin-bottom:6px;">${site.metric}</div>
        <div style="border-top:1px solid #334155;padding-top:6px;">
          <div><b style="color:#34d399;">${site.irc_code}:</b> ${site.treatment}</div>
          <div style="margin-top:4px;color:#94a3b8;">
            Indicative Cost: <b style="color:#f8fafc;">${formatINR(site.cost_inr)}</b> ·
            Risk Δ: <b style="color:#f8fafc;">${site.risk_reduction}</b>
          </div>
        </div>
      </div>
    `);

    marker.addTo(corridorGroup);
    markerRegistry[site.id] = marker;
  });

  if (data.preset_id !== lastPresetId && data.bbox) {
    lastPresetId = data.preset_id;
    const bounds = L.latLngBounds(
      [data.bbox[0], data.bbox[1]],
      [data.bbox[2], data.bbox[3]]
    );
    map.fitBounds(bounds, { padding: [55, 75] });
  }
}

onMounted(() => {
  map = L.map(mapEl.value, { zoomControl: false }).setView([20.57, 85.68], 11);
  L.control.zoom({ position: "bottomright" }).addTo(map);

  tileLayer = L.tileLayer(props.darkMap ? BASEMAPS.dark : BASEMAPS.light, {
    attribution: "&copy; OpenStreetMap &copy; CARTO",
    maxZoom: 19,
  }).addTo(map);

  corridorGroup = L.layerGroup().addTo(map);

  map.on("click", (e) => {
    if (!props.pinMode) return;
    const note = window.prompt(
      "Enter local iRAD blackspot or weekly haat observation:",
      "Weekly rural haat / iRAD fatal spot"
    );
    if (note) {
      emit("add-pin", {
        lat: Number(e.latlng.lat.toFixed(6)),
        lon: Number(e.latlng.lng.toFixed(6)),
        note,
      });
    }
  });

  if (props.audit) renderOverlay(props.audit);
});

watch(() => props.audit, (val) => renderOverlay(val));

watch(
  () => props.darkMap,
  (isDark) => {
    if (tileLayer) tileLayer.setUrl(isDark ? BASEMAPS.dark : BASEMAPS.light);
  }
);

watch(
  () => props.focusTarget,
  (target) => {
    if (!target || !target.site || !map) return;
    const marker = markerRegistry[target.site.id];
    map.flyTo([target.site.lat, target.site.lon], 14, { duration: 0.7 });
    if (marker) marker.openPopup();
  }
);

onBeforeUnmount(() => {
  if (map) map.remove();
});
</script>

<template>
  <main class="flex-1 relative min-w-0">
    <div ref="mapEl" class="w-full h-full z-10"></div>

    <!-- Floating Top KPI HUD -->
    <div v-if="audit" class="absolute top-3 left-3 right-3 z-20 pointer-events-none flex justify-center">
      <div class="glass-hud pointer-events-auto rounded-xl px-4 py-2.5 shadow-2xl grid grid-cols-2 lg:grid-cols-5 gap-4 max-w-4xl w-full">
        <div>
          <div class="text-[10px] uppercase tracking-wider text-slate-400">Corridor Audited</div>
          <div class="text-base font-bold text-white">{{ audit.total_km }} km</div>
          <div class="text-[10px] text-sky-400">in {{ audit.runtime_seconds }} s ({{ audit.utm_epsg }})</div>
        </div>
        <div>
          <div class="text-[10px] uppercase tracking-wider text-slate-400">Hazards Flagged</div>
          <div class="text-base font-bold text-white">{{ audit.counts.total }} sites</div>
          <div class="text-[10px] text-slate-300">
            {{ audit.counts.sharp_curves }} curves · {{ audit.counts.village_entries }} villages · {{ audit.counts.junctions }} jncs
          </div>
        </div>
        <div>
          <div class="text-[10px] uppercase tracking-wider text-slate-400">Knapsack Funded</div>
          <div class="text-base font-bold text-emerald-400">
            {{ audit.optimization.selected_count }} / {{ audit.optimization.total_sites }}
          </div>
          <div class="text-[10px] text-slate-300">optimal sites selected</div>
        </div>
        <div>
          <div class="text-[10px] uppercase tracking-wider text-slate-400">Risk Eliminated</div>
          <div class="text-base font-bold text-emerald-400">{{ audit.optimization.risk_covered_pct }}%</div>
          <div class="text-[10px] text-slate-300">of corridor reducible risk</div>
        </div>
        <div class="col-span-2 lg:col-span-1">
          <div class="text-[10px] uppercase tracking-wider text-slate-400">Budget Utilised</div>
          <div class="text-base font-bold text-sky-300">{{ formatINR(audit.optimization.spent_inr) }}</div>
          <div class="text-[10px] text-slate-300">
            {{ audit.optimization.utilization_pct }}% of {{ formatINR(audit.optimization.budget_inr) }}
          </div>
        </div>
      </div>
    </div>

    <!-- Loading Overlay -->
    <div v-if="loading" class="absolute inset-0 bg-slate-950/60 backdrop-blur-[2px] z-30 flex items-center justify-center">
      <div class="glass-hud rounded-xl px-5 py-4 text-center">
        <div class="w-7 h-7 border-2 border-emerald-400 border-t-transparent rounded-full animate-spin mx-auto mb-2"></div>
        <div class="text-xs font-semibold text-white">Computing UTM Curves &amp; Solving 0/1 Knapsack...</div>
      </div>
    </div>
  </main>
</template>