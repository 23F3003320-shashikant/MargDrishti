<script setup>
import { ref, onMounted } from "vue";
import TopBar from "./components/TopBar.vue";
import ControlPanel from "./components/ControlPanel.vue";
import RiskMap from "./components/RiskMap.vue";
import BoqDrawer from "./components/BoqDrawer.vue";
import { fetchPresets, runCorridorAudit, downloadExportFile } from "./services/api";

const presets = ref({});
const selectedPreset = ref("odisha_sh13");
const budgetInr = ref(1000000);
const designSpeed = ref(80);
const frictionMu = ref(0.15);
const loading = ref(false);
const audit = ref(null);
const darkMap = ref(true);
const pinMode = ref(false);
const customPins = ref([]);
const focusTarget = ref(null);

let debounceTimer = null;

function buildPayload() {
  return {
    preset_id: selectedPreset.value,
    budget_inr: Number(budgetInr.value),
    friction_mu: Number(frictionMu.value),
    design_speed_kmph: Number(designSpeed.value),
    use_cache: true,
    custom_pins: customPins.value,
  };
}

async function runAudit() {
  loading.value = true;
  try {
    audit.value = await runCorridorAudit(buildPayload());
  } catch (err) {
    window.alert("MargDrishti Error: " + err.message);
  } finally {
    loading.value = false;
  }
}

function handlePresetChange() {
  customPins.value = [];
  runAudit();
}

function handleBudgetInput() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(() => runAudit(), 200);
}

function handleAddPin(pin) {
  customPins.value.push(pin);
  pinMode.value = false;
  runAudit();
}

function handleClearPins() {
  customPins.value = [];
  runAudit();
}

function handleSelectSite(site) {
  focusTarget.value = { site, ts: Date.now() };
}

async function handleExport(fmt) {
  try {
    await downloadExportFile(fmt, buildPayload());
  } catch (err) {
    window.alert(err.message);
  }
}

onMounted(async () => {
  try {
    presets.value = await fetchPresets();
    await runAudit();
  } catch (err) {
    window.alert("Could not connect to MargDrishti FastAPI backend on port 8000: " + err.message);
  }
});
</script>

<template>
  <div class="h-screen flex flex-col bg-slate-950 text-slate-100">
    <TopBar
      :data-source="audit?.data_source || ''"
      :dark-map="darkMap"
      :loading="loading"
      :has-audit="Boolean(audit)"
      @toggle-basemap="darkMap = !darkMap"
      @export-file="handleExport"
    />

    <div class="flex-1 flex min-h-0">
      <ControlPanel
        :presets="presets"
        v-model:selectedPreset="selectedPreset"
        v-model:budgetInr="budgetInr"
        v-model:designSpeed="designSpeed"
        v-model:frictionMu="frictionMu"
        :loading="loading"
        :audit="audit"
        :pin-mode="pinMode"
        :custom-pins-count="customPins.length"
        @preset-change="handlePresetChange"
        @budget-input="handleBudgetInput"
        @run-audit="runAudit"
        @toggle-pin="pinMode = !pinMode"
        @clear-pins="handleClearPins"
      />

      <RiskMap
        :audit="audit"
        :loading="loading"
        :dark-map="darkMap"
        :pin-mode="pinMode"
        :focus-target="focusTarget"
        @add-pin="handleAddPin"
      />

      <BoqDrawer
        :audit="audit"
        :loading="loading"
        :friction-mu="frictionMu"
        @select-site="handleSelectSite"
      />
    </div>
  </div>
</template>