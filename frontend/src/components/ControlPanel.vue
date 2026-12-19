<script setup>
import { ref, watch, onBeforeUnmount } from "vue";
import Chart from "chart.js/auto";
import { formatINR } from "../services/api";

const props = defineProps({
  presets: { type: Object, required: true },
  selectedPreset: { type: String, required: true },
  budgetInr: { type: Number, required: true },
  designSpeed: { type: Number, required: true },
  frictionMu: { type: Number, required: true },
  loading: { type: Boolean, default: false },
  audit: { type: Object, default: null },
  pinMode: { type: Boolean, default: false },
  customPinsCount: { type: Number, default: 0 },
});

const emit = defineEmits([
  "update:selectedPreset",
  "update:budgetInr",
  "update:designSpeed",
  "update:frictionMu",
  "preset-change",
  "budget-input",
  "run-audit",
  "toggle-pin",
  "clear-pins",
]);

const chartCanvas = ref(null);
let chartInstance = null;

function renderChart(auditData) {
  if (!chartCanvas.value || !auditData) return;
  const breakdown = auditData.optimization?.category_breakdown || {};
  const keys = ["sharp_curve", "village_entry", "uncontrolled_junction", "narrow_bridge", "custom_irad"];
  const labels = ["Curves", "Villages", "Junctions", "Bridges", "iRAD"];
  const funded = keys.map((k) => (breakdown[k] ? breakdown[k].funded : 0));
  const unfunded = keys.map((k) => (breakdown[k] ? breakdown[k].unfunded : 0));

  if (chartInstance) chartInstance.destroy();
  chartInstance = new Chart(chartCanvas.value, {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "Funded", data: funded, backgroundColor: "#10b981", borderRadius: 4 },
        { label: "Unfunded", data: unfunded, backgroundColor: "#475569", borderRadius: 4 },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { labels: { color: "#cbd5e1", font: { size: 10 } } },
      },
      scales: {
        x: { stacked: true, ticks: { color: "#94a3b8", font: { size: 10 } }, grid: { display: false } },
        y: { stacked: true, ticks: { color: "#94a3b8", stepSize: 5, font: { size: 10 } }, grid: { color: "#1e293b" } },
      },
    },
  });
}

watch(
  () => props.audit,
  (val) => {
    if (val) renderChart(val);
  },
  { flush: "post" }
);

onBeforeUnmount(() => {
  if (chartInstance) chartInstance.destroy();
});
</script>

<template>
  <aside class="w-[340px] bg-slate-900 border-r border-slate-800 flex flex-col overflow-y-auto shrink-0 p-4 space-y-4">
    <section class="space-y-3">
      <div>
        <label class="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
          Rural Highway Corridor
        </label>
        <select
          :value="selectedPreset"
          @change="
            emit('update:selectedPreset', $event.target.value);
            emit('preset-change');
          "
          class="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-2 text-xs text-slate-100 focus:outline-none focus:border-sky-500"
        >
          <option v-for="(preset, id) in presets" :key="id" :value="id">
            {{ preset.name }}
          </option>
        </select>
      </div>

      <div class="bg-slate-950/70 border border-slate-800 rounded-xl p-3 space-y-2">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold uppercase tracking-wider text-slate-400">District Budget</span>
          <span class="text-sm font-bold text-emerald-400">{{ formatINR(budgetInr) }}</span>
        </div>
        <input
          type="range"
          min="200000"
          max="3000000"
          step="50000"
          :value="budgetInr"
          @input="
            emit('update:budgetInr', Number($event.target.value));
            emit('budget-input');
          "
          class="w-full cursor-pointer"
        />
        <div class="flex justify-between text-[10px] text-slate-500">
          <span>₹2 Lakh</span>
          <span>₹10 Lakh (Default)</span>
          <span>₹30 Lakh</span>
        </div>
      </div>

      <div class="grid grid-cols-2 gap-2.5">
        <div>
          <label class="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
            Design Speed
          </label>
          <select
            :value="designSpeed"
            @change="
              emit('update:designSpeed', Number($event.target.value));
              emit('run-audit');
            "
            class="w-full rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option :value="65">65 km/h (MDR)</option>
            <option :value="80">80 km/h (Rural SH)</option>
            <option :value="100">100 km/h (NH)</option>
          </select>
        </div>

        <div>
          <label class="block text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
            Friction μ (IRC:73)
          </label>
          <select
            :value="frictionMu"
            @change="
              emit('update:frictionMu', Number($event.target.value));
              emit('run-audit');
            "
            class="w-full rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1.5 text-xs text-slate-100"
          >
            <option :value="0.15">Dry (μ = 0.15)</option>
            <option :value="0.10">Wet / Fog (μ = 0.10)</option>
          </select>
        </div>
      </div>

      <div class="flex gap-2 pt-1">
        <button
          @click="emit('run-audit')"
          :disabled="loading"
          class="flex-1 py-2 rounded-lg text-xs font-semibold bg-sky-600 hover:bg-sky-500 text-white transition disabled:opacity-50"
        >
          {{ loading ? "Auditing Corridor..." : "Re-Run IRC Audit" }}
        </button>
        <button
          @click="emit('toggle-pin')"
          :class="pinMode ? 'bg-amber-600 text-white border-amber-400' : 'bg-slate-800 text-slate-200 border-slate-700 hover:bg-slate-700'"
          class="px-3 py-2 rounded-lg text-xs font-semibold border transition"
        >
          {{ pinMode ? "Click Map..." : "+ iRAD Pin" }}
        </button>
      </div>

      <p v-if="customPinsCount > 0" class="text-[11px] text-amber-300 flex items-center justify-between">
        <span>{{ customPinsCount }} custom field/iRAD pin(s) overlaid</span>
        <button @click="emit('clear-pins')" class="underline text-slate-400 hover:text-white">Clear</button>
      </p>
    </section>

    <div
      v-if="audit"
      :class="audit.data_quality.low_data_confidence ? 'bg-amber-950/60 border-amber-700/60 text-amber-200' : 'bg-emerald-950/50 border-emerald-800/60 text-emerald-200'"
      class="rounded-xl border p-3 text-xs leading-relaxed"
    >
      <div class="font-semibold mb-0.5 flex items-center justify-between">
        <span>{{ audit.data_quality.low_data_confidence ? "Low Data Confidence" : "Screening Confidence OK" }}</span>
        <span class="text-[10px] opacity-80">{{ audit.data_quality.nodes_per_km }} nodes/km</span>
      </div>
      <p class="text-[11px] opacity-90">{{ audit.data_quality.note }}</p>
    </div>

    <section class="bg-slate-950/70 border border-slate-800 rounded-xl p-3">
      <div class="flex items-center justify-between mb-2">
        <h2 class="text-xs font-semibold text-slate-200">Funded vs. Unfunded Hazards</h2>
        <span v-if="audit" class="text-[10px] text-slate-400">{{ audit.counts.total }} detected</span>
      </div>
      <div class="h-44 relative">
        <canvas ref="chartCanvas"></canvas>
      </div>
    </section>

    <section class="bg-slate-950/70 border border-slate-800 rounded-xl p-3 space-y-1.5 text-[11px] text-slate-300">
      <div class="font-semibold text-slate-200 mb-1">Map Overlay Legend</div>
      <div class="flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-emerald-400 ring-2 ring-emerald-400/30"></span>
        Funded in Budget (0/1 Knapsack Optimal)
      </div>
      <div class="flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-rose-500"></span>
        Unfunded Sharp Curve (IRC:73 Mismatch)
      </div>
      <div class="flex items-center gap-2">
        <span class="w-2.5 h-2.5 rounded-full bg-amber-400"></span>
        Unfunded Village Shock / Junction / Bridge
      </div>
      <div class="flex items-center gap-2">
        <span class="w-4 h-1 rounded bg-sky-500"></span>
        Audited Highway Geometry (OSM)
      </div>
    </section>
  </aside>
</template>