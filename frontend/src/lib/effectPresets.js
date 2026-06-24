// Animated gradient effect presets, shared by background and logo.
export const EFFECT_PRESETS = {
  none: { label: "Nenhum" },
  magico: { label: "Mágico ✨", stops: ["#7C3AED", "#DB2777", "#0EA5E9", "#22D3EE", "#7C3AED"], bg: "linear-gradient(120deg,#7C3AED,#DB2777,#0EA5E9,#22D3EE,#7C3AED)", size: "300% 300%", anim: "fx-shift 14s ease infinite" },
  espectral: { label: "Espectral 🌈", stops: ["#ff0000", "#ff9a00", "#d0de21", "#4fdc4a", "#3fdad8", "#2fc9e2", "#1c7fee", "#5f15f2", "#ba0cf8", "#fb07d9", "#ff0000"], bg: "linear-gradient(90deg,#ff0000,#ff9a00,#d0de21,#4fdc4a,#3fdad8,#2fc9e2,#1c7fee,#5f15f2,#ba0cf8,#fb07d9,#ff0000)", size: "400% 100%", anim: "fx-shift 10s linear infinite" },
  espectral_meio: { label: "Espectral meio-escuro", stops: ["#8b0000", "#8a4b00", "#6e7400", "#1f7a1c", "#0c6b6b", "#0b5a8a", "#0a3a8a", "#33077a", "#5a0680", "#7a046b", "#8b0000"], bg: "linear-gradient(90deg,#8b0000,#8a4b00,#6e7400,#1f7a1c,#0c6b6b,#0b5a8a,#0a3a8a,#33077a,#5a0680,#7a046b,#8b0000)", size: "400% 100%", anim: "fx-shift 10s linear infinite" },
  espectral_escuro: { label: "Espectral escuro", stops: ["#3a0000", "#3a2000", "#2e3000", "#0d330d", "#053030", "#04263a", "#04183a", "#160333", "#260336", "#33032e", "#3a0000"], bg: "linear-gradient(90deg,#3a0000,#3a2000,#2e3000,#0d330d,#053030,#04263a,#04183a,#160333,#260336,#33032e,#3a0000)", size: "400% 100%", anim: "fx-shift 12s linear infinite" },
  aurora: { label: "Aurora boreal", stops: ["#00ffa3", "#00d4ff", "#7c3aed", "#00ffa3"], bg: "linear-gradient(120deg,#00ffa3,#00d4ff,#7c3aed,#00ffa3)", size: "300% 300%", anim: "fx-shift 16s ease infinite" },
  cosmos: { label: "Cosmos", stops: ["#3b0764", "#0ea5e9", "#1e1b4b", "#3b0764"], bg: "linear-gradient(120deg,#3b0764,#0ea5e9,#1e1b4b,#3b0764)", size: "300% 300%", anim: "fx-shift 18s ease infinite" },
  flamejante: { label: "Flamejante 🔥", stops: ["#7a0000", "#ff2d00", "#ff8c00", "#ffd000", "#ff2d00"], bg: "linear-gradient(120deg,#7a0000,#ff2d00,#ff8c00,#ffd000,#ff2d00)", size: "300% 300%", anim: "fx-shift 8s ease infinite" },
  vortice: { label: "Vórtice 🌀", stops: ["#7C3AED", "#0EA5E9", "#22D3EE", "#DB2777", "#7C3AED"], conic: "conic-gradient(from 0deg,#7C3AED,#0EA5E9,#22D3EE,#DB2777,#7C3AED)", anim: "fx-spin 18s linear infinite" },
  neon: { label: "Néon", stops: ["#ff00e5", "#00fff0", "#ff00e5"], bg: "linear-gradient(90deg,#ff00e5,#00fff0,#ff00e5)", size: "300% 100%", anim: "fx-shift 6s linear infinite, fx-hue 8s linear infinite" },
  doces: { label: "Doces 🍭", stops: ["#ffafcc", "#bde0fe", "#ffc8dd", "#a2d2ff", "#ffafcc"], bg: "linear-gradient(120deg,#ffafcc,#bde0fe,#ffc8dd,#a2d2ff,#ffafcc)", size: "300% 300%", anim: "fx-shift 14s ease infinite" },
};

export function effectStops(name) {
  const p = EFFECT_PRESETS[name];
  return (p && p.stops) || null;
}

export const EFFECT_OPTIONS = Object.entries(EFFECT_PRESETS).map(([v, p]) => [v, p.label]);

// Returns inline style for a full-cover animated effect layer (or null).
export function effectLayerStyle(name, opacity = 50, blend = "overlay") {
  const p = EFFECT_PRESETS[name];
  if (!p || name === "none") return null;
  const op = Math.max(0, Math.min(100, Number(opacity))) / 100;
  if (p.conic) {
    return { position: "absolute", inset: 0, pointerEvents: "none", background: p.conic, animation: p.anim, opacity: op, mixBlendMode: blend, transformOrigin: "center" };
  }
  return { position: "absolute", inset: 0, pointerEvents: "none", background: p.bg, backgroundSize: p.size || "300% 300%", animation: p.anim, opacity: op, mixBlendMode: blend };
}

// Returns the raw gradient (for masking onto a logo) or null.
export function effectGradient(name) {
  const p = EFFECT_PRESETS[name];
  if (!p || name === "none") return null;
  return { bg: p.conic || p.bg, size: p.conic ? undefined : (p.size || "300% 300%"), anim: p.anim };
}

// Inject keyframes once.
if (typeof document !== "undefined" && !document.getElementById("fx-keyframes")) {
  const s = document.createElement("style");
  s.id = "fx-keyframes";
  s.textContent = `
@keyframes fx-shift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
@keyframes fx-spin { from{transform:scale(1.9) rotate(0deg)} to{transform:scale(1.9) rotate(360deg)} }
@keyframes fx-hue { from{filter:hue-rotate(0deg)} to{filter:hue-rotate(360deg)} }
`;
  document.head.appendChild(s);
}
