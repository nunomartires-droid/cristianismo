import React, { useEffect, useState } from "react";
import { useApp } from "../contexts/AppContext";

function pad(n) { return String(n).padStart(2, "0"); }
function calc(targetIso) {
  if (!targetIso) return null;
  const target = new Date(targetIso).getTime();
  if (Number.isNaN(target)) return null;
  const diff = Math.max(0, target - Date.now());
  return {
    days: Math.floor(diff / 86400000),
    hours: Math.floor((diff % 86400000) / 3600000),
    minutes: Math.floor((diff % 3600000) / 60000),
    seconds: Math.floor((diff % 60000) / 1000),
    finished: diff === 0,
  };
}

const SIZE_MAP = {
  xxs: { cell: "w-6 h-7 md:w-7 md:h-8", num: "text-[10px] md:text-xs", label: "text-[8px] md:text-[9px]" },
  xxxs: { cell: "w-5 h-6 md:w-6 md:h-7", num: "text-[9px] md:text-[10px]", label: "text-[7px] md:text-[8px]" },
  xs: { cell: "w-9 h-11 md:w-10 md:h-12", num: "text-base md:text-lg", label: "text-[10px] md:text-xs" },
  sm: { cell: "w-12 h-14 md:w-14 md:h-16", num: "text-xl md:text-2xl", label: "text-base" },
  md: { cell: "w-16 h-20 md:w-20 md:h-24", num: "text-3xl md:text-4xl", label: "text-lg" },
  lg: { cell: "w-20 h-24 md:w-24 md:h-28", num: "text-4xl md:text-5xl", label: "text-xl" },
  xl: { cell: "w-24 h-28 md:w-32 md:h-36", num: "text-5xl md:text-6xl", label: "text-2xl" },
};
const FONT_CLASS = { fredoka: "font-fredoka", outfit: "font-outfit", nunito: "font-nunito", manrope: "font-manrope" };

export default function Countdown() {
  const { settings, lang } = useApp();
  const [now, setNow] = useState(calc(settings.countdown_target_iso));

  useEffect(() => {
    setNow(calc(settings.countdown_target_iso));
    const id = setInterval(() => setNow(calc(settings.countdown_target_iso)), 1000);
    return () => clearInterval(id);
  }, [settings.countdown_target_iso]);

  if (!settings.countdown_enabled || !now) return null;
  const label = lang === "en"
    ? (settings.countdown_label_en || "Countdown to the contest")
    : (settings.countdown_label_pt || "Contagem decrescente para o concurso");

  const sz = SIZE_MAP[settings.countdown_size || "md"];
  const font = FONT_CLASS[settings.countdown_font || "fredoka"];
  const numColor = settings.countdown_number_color || "#FFD93D";
  const numBg = settings.countdown_number_bg || "#0B1D3A";
  const labelColor = settings.countdown_label_color || "#FF6B6B";

  if (now.finished) {
    return (
      <div className="my-6 inline-flex items-center gap-3 px-6 py-3 rounded-full bg-[#FF6B6B] text-white font-fredoka font-bold text-lg shadow-[0_6px_0_#C92A2A]">
        {lang === "en" ? "It's contest day! 🎄" : "Hoje é dia de concurso! 🎄"}
      </div>
    );
  }

  const Cell = ({ value, unit }) => (
    <div className="flex flex-col items-center" data-testid={`countdown-${unit}`}>
      <div className={`${sz.cell} rounded-2xl flex items-center justify-center ${font} font-bold ${sz.num} shadow-[0_8px_0_rgba(0,0,0,0.35)]`}
           style={{ background: numBg, color: numColor }}>
        {pad(value)}
      </div>
      <span className={`mt-2 ${sz.label} ${font} font-bold text-[#0B1D3A]/70 uppercase tracking-wider`}>
        {unit === "days" ? (lang === "en" ? "Days" : "Dias")
          : unit === "hours" ? (lang === "en" ? "Hours" : "Horas")
          : unit === "minutes" ? (lang === "en" ? "Min" : "Min")
          : (lang === "en" ? "Sec" : "Seg")}
      </span>
    </div>
  );

  return (
    <div className="my-6 md:my-8 inline-flex flex-col items-center px-6 md:px-8 py-5 rounded-3xl bg-white/85 backdrop-blur-md border-2 shadow-[0_10px_30px_-10px_rgba(11,29,58,0.25)]"
         style={{ borderColor: labelColor }}
         data-testid="countdown-widget">
      <p className={`${font} ${sz.label} font-bold mb-3 text-center`} style={{ color: labelColor }}>★ {label} ★</p>
      <div className="flex items-end gap-2 md:gap-4">
        <Cell value={now.days} unit="days" />
        <span className={`${font} ${sz.num} text-[#0B1D3A]/40 pb-7`}>:</span>
        <Cell value={now.hours} unit="hours" />
        <span className={`${font} ${sz.num} text-[#0B1D3A]/40 pb-7`}>:</span>
        <Cell value={now.minutes} unit="minutes" />
        <span className={`${font} ${sz.num} text-[#0B1D3A]/40 pb-7`}>:</span>
        <Cell value={now.seconds} unit="seconds" />
      </div>
    </div>
  );
}
