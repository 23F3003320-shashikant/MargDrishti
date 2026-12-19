<script setup>
import { ref, computed } from "vue";
import { formatINR } from "../services/api";

const props = defineProps({
  audit: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  frictionMu: { type: Number, default: 0.15 },
});

const emit = defineEmits(["select-site"]);

const activeTab = ref("boq");
const onlyFunded = ref(true);
const searchQuery = ref("");

const filteredSites = computed(() => {
  if (!props.audit) return [];
  const q = searchQuery.value.trim().toLowerCase();
  return props.audit.optimization.sites.filter((site) => {
    if (onlyFunded.value && !site.selected) return false;
    if (!q) return true;
    return (
      site.id.toLowerCase().includes(q) ||
      site.label.toLowerCase().includes(q) ||
      site.metric.toLowerCase().includes(q) ||
      site.irc_code.toLowerCase().includes(q)
    );
  });
});
</script>

<template>
  <aside class="w-[380px] bg-slate-900 border-l border-slate-800 flex flex-col shrink-0 min-h-0">
    <div class="flex border-b border-slate-800 text-xs font-semibold shrink-0">
      <button
        @click="activeTab = 'boq'"
        :class="activeTab === 'boq' ? 'text-emerald-400 border-b-2 border-emerald-400 bg-slate-950/50' : 'text-slate-400 hover:text-slate-200'"
        class="flex-1 py-3 transition"
      >
        Priority BoQ ({{ filteredSites.length }})
      </button>
      <button
        @click="activeTab = 'limits'"
        :class="activeTab === 'limits' ? 'text-emerald-400 border-b-2 border-emerald-400 bg-slate-950/50' : 'text-slate-400 hover:text-slate-200'"
        class="flex-1 py-3 transition"
      >
        IRC Math &amp; Limits
      </button>
    </div>

    <!-- Tab 1: Interactive Priority BoQ -->
    <div v-if="activeTab === 'boq'" class="flex-1 flex flex-col min-h-0 p-3">
      <div class="flex items-center gap-2 mb-2.5 shrink-0">
        <button
          @click="onlyFunded = true"
          :class="onlyFunded ? 'bg-emerald-600 text-white' : 'bg-slate-800 text-slate-300'"
          class="px-2.5 py-1 rounded-md text-[11px] font-semibold transition"
        >
          Funded Only
        </button>
        <button
          @click="onlyFunded = false"
          :class="!onlyFunded ? 'bg-sky-600 text-white' : 'bg-slate-800 text-slate-300'"
          class="px-2.5 py-1 rounded-md text-[11px] font-semibold transition"
        >
          All Flagged
        </button>
        <input
          v-model="searchQuery"
          type="text"
          placeholder="Filter ID / IRC / village..."
          class="flex-1 bg-slate-950 border border-slate-700 rounded-md px-2.5 py-1 text-[11px] text-slate-100 focus:outline-none focus:border-sky-500"
        />
      </div>

      <div class="flex-1 overflow-y-auto space-y-2 pr-1">
        <div
          v-for="site in filteredSites"
          :key="site.id"
          @click="emit('select-site', site)"
          class="p-2.5 rounded-lg bg-slate-950/80 border border-slate-800 hover:border-sky-500/60 cursor-pointer transition"
        >
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-1.5">
              <span class="font-mono text-[11px] font-bold text-sky-400">{{ site.id }}</span>
              <span class="text-xs font-semibold text-slate-100">{{ site.label }}</span>
            </div>
            <span
              :class="site.selected ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/40' : 'bg-slate-800 text-slate-400 border-slate-700'"
              class="text-[10px] font-semibold px-1.5 py-0.5 rounded border shrink-0"
            >
              {{ site.selected ? formatINR(site.cost_inr) : "Unfunded" }}
            </span>
          </div>
          <p class="text-[11px] text-slate-400 mt-1 leading-snug">{{ site.metric }}</p>
          <div class="mt-1.5 pt-1.5 border-t border-slate-800/80 flex items-center justify-between text-[10.5px]">
            <span class="text-emerald-300 font-medium">{{ site.irc_code }}</span>
            <span class="text-slate-400">Risk Δ: <b class="text-slate-200">{{ site.risk_reduction }}</b></span>
          </div>
        </div>
        <div v-if="!loading && filteredSites.length === 0" class="text-center text-xs text-slate-500 py-8">
          No sites match the current filter.
        </div>
      </div>
    </div>

    <!-- Tab 2: Engineering Transparency & Honest Limits -->
    <div v-else class="flex-1 overflow-y-auto p-4 space-y-3 text-xs text-slate-300">
      <div class="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-1.5">
        <div class="font-semibold text-sky-400">Deterministic IRC:73 Curve Engine</div>
        <p class="text-[11px] text-slate-400">
          Safe curve speed is evaluated on UTM-projected, 25 m resampled highway polylines via three-point circumradius R:
        </p>
        <div class="font-mono text-[11px] bg-slate-900 px-2.5 py-1.5 rounded text-emerald-300">
          V_safe = sqrt(127 * R * (e + mu))
        </div>
        <p class="text-[11px] text-slate-400">
          Active defaults: superelevation <b>e = 0.05</b>, friction <b>mu = {{ frictionMu }}</b>; flags curves with speed drop ≥ 15 km/h.
        </p>
      </div>

      <div class="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-1.5">
        <div class="font-semibold text-emerald-400">Exact 0/1 Knapsack Optimiser</div>
        <p class="text-[11px] text-slate-400 leading-relaxed">
          Selects the mathematically optimal subset of rural interventions maximising cumulative CMF-weighted risk reduction under the exact district budget cap.
        </p>
      </div>

      <div class="bg-slate-950 border border-slate-800 rounded-xl p-3 space-y-2">
        <div class="font-semibold text-amber-400">Honest Limitations &amp; Field Mitigations</div>
        <ul class="space-y-1.5 text-[11px] text-slate-400 list-disc pl-4">
          <li><b>Sparse rural OSM tags:</b> Automatic Low Data Confidence badge flags stretches needing manual check first.</li>
          <li><b>Unknown existing signs/pavement:</b> Pre-audit screening only; PWD engineers verify sites before tender release.</li>
          <li><b>Night, rain &amp; fog:</b> Switch friction μ to 0.10 to surface marginal curves and prioritise retro-reflective signs and solar studs.</li>
          <li><b>Weekly haats &amp; parked trucks:</b> Use <i>+ iRAD Pin</i> to overlay local police/field hotspots before re-optimising.</li>
        </ul>
      </div>
    </div>
  </aside>
</template>