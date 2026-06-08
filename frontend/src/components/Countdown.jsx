import React, { useEffect, useState } from "react";
import { useApp } from "../contexts/AppContext";

function pad(n) { return String(n).padStart(2, "0"); }

function calc(targetIso) {
  if (!targetIso) return null;
  const target = new Date(targetIso).getTime();
  if (Number.isNaN(target)) return null;
  const diff = Math.max(0, target - Date.now());
  const days = Math.floor(diff / 86400000);
  const hours = Math.floor((diff % 86400000) / 3600000);
  const minutes = Math.floor((diff % 3600000) / 60000);
  const seconds = Math.floor((diff % 60000) / 1000);
  return { days, hours, minutes, seconds, finished: diff === 0 };
}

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

  if (now.finished) {
    return (
      <div className="my-8 inline-flex items-center gap-3 px-6 py-3 rounded-full bg-[#FF6B6B] text-white font-fredoka font-bold text-lg shadow-[0_6px_0_#C92A2A]">
        {lang === "en" ? "It's contest day! 🎄" : "Hoje é dia de concurso! 🎄"}
      </div>
    );
  }

  const Cell = ({ value, unit }) => (
    <div className="flex flex-col items-center" data-testid={`countdown-${unit}`}>
      <div className="relative">
        <div className="w-16 h-20 md:w-20 md:h-24 rounded-2xl bg-[#0B1D3A] text-[#FFD93D] flex items-center justify-center font-fredoka font-bold text-3xl md:text-4xl shadow-[0_8px_0_#020610] border-2 border-[#FFD93D]/30">
          {pad(value)}
        </div>
        {/* Snow cap */}
        <div className="absolute -top-1 left-1 right-1 h-2 bg-white rounded-t-2xl opacity-90" />
      </div>
      <span className="mt-2 text-xs md:text-sm font-nunito font-bold text-[#0B1D3A]/70 uppercase tracking-wider">
        {unit === "days" ? (lang === "en" ? "Days" : "Dias")
          : unit === "hours" ? (lang === "en" ? "Hours" : "Horas")
          : unit === "minutes" ? (lang === "en" ? "Min" : "Min")
          : (lang === "en" ? "Sec" : "Seg")}
      </span>
    </div>
  );

  return (
    <div className="my-8 md:my-10 inline-flex flex-col items-center px-6 md:px-8 py-5 rounded-3xl bg-white/85 backdrop-blur-md border-2 border-[#FFD93D] shadow-[0_10px_30px_-10px_rgba(11,29,58,0.25)]" data-testid="countdown-widget">
      <p className="font-fredoka text-base md:text-lg font-bold text-[#FF6B6B] mb-3 text-center">★ {label} ★</p>
      <div className="flex items-end gap-2 md:gap-4">
        <Cell value={now.days} unit="days" />
        <span className="font-fredoka text-3xl text-[#0B1D3A]/40 pb-7">:</span>
        <Cell value={now.hours} unit="hours" />
        <span className="font-fredoka text-3xl text-[#0B1D3A]/40 pb-7">:</span>
        <Cell value={now.minutes} unit="minutes" />
        <span className="font-fredoka text-3xl text-[#0B1D3A]/40 pb-7">:</span>
        <Cell value={now.seconds} unit="seconds" />
      </div>
    </div>
  );
}
