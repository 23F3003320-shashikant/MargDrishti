<script setup>
defineProps({
  dataSource: { type: String, default: "" },
  darkMap: { type: Boolean, default: true },
  loading: { type: Boolean, default: false },
  hasAudit: { type: Boolean, default: false },
});

defineEmits(["toggle-basemap", "export-file"]);
</script>

<template>
  <header class="h-14 px-4 bg-slate-950 border-b border-slate-800 flex items-center justify-between shrink-0 z-30">
    <div class="flex items-center gap-3">
      <div class="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-500 to-sky-500 flex items-center justify-center shadow-lg shadow-emerald-500/20">
        <svg class="w-5 h-5 text-slate-950" fill="none" stroke="currentColor" stroke-width="2.4" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l5.447 2.724A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
        </svg>
      </div>
      <div>
        <div class="flex items-center gap-2">
          <h1 class="text-base font-bold tracking-tight text-white">MargDrishti</h1>
          <span class="text-[10px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
            IRC:73 / 67 / 35 / 99
          </span>
        </div>
        <p class="text-[11px] text-slate-400">Proactive Rural Highway Pre-Audit &amp; Exact 0/1 Knapsack BoQ Engine</p>
      </div>
    </div>

    <div class="flex items-center gap-2.5">
      <span v-if="dataSource" class="hidden md:inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded-md bg-slate-900 border border-slate-700 text-slate-300">
        <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
        {{ dataSource }}
      </span>

      <button
        @click="$emit('toggle-basemap')"
        class="px-3 py-1.5 rounded-lg text-xs font-medium bg-slate-900 hover:bg-slate-800 border border-slate-700 text-slate-200 transition"
      >
        {{ darkMap ? "Light Map" : "Dark Map" }}
      </button>

      <button
        @click="$emit('export-file', 'csv')"
        :disabled="loading || !hasAudit"
        class="px-3 py-1.5 rounded-lg text-xs font-semibold bg-slate-800 hover:bg-slate-700 border border-slate-600 text-slate-100 disabled:opacity-50 transition"
      >
        Export CSV BoQ
      </button>

      <button
        @click="$emit('export-file', 'pdf')"
        :disabled="loading || !hasAudit"
        class="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm disabled:opacity-50 transition"
      >
        Export Audit PDF
      </button>
    </div>
  </header>
</template>