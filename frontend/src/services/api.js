export async function fetchPresets() {
  const res = await fetch("/api/presets");
  if (!res.ok) throw new Error("Failed to load corridor presets");
  return res.json();
}

export async function runCorridorAudit(payload) {
  const res = await fetch("/api/audit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.detail || "Audit request failed");
  return data;
}

export async function downloadExportFile(format, payload) {
  const res = await fetch(`/api/export/${format}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Failed to export ${format.toUpperCase()}`);
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `MargDrishti_${payload.preset_id}.${format}`;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function formatINR(value) {
  return "₹" + Number(value || 0).toLocaleString("en-IN");
}