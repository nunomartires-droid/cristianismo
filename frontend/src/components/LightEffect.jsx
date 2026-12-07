import React, { useMemo } from "react";
import { useApp } from "../contexts/AppContext";

/* Tema Olimpíada: partículas de luz suaves que sobem pelo ecrã
   (substitui a neve). Ativa em Admin → Efeitos → "Partículas de luz". */
export default function LightEffect() {
  const { settings } = useApp();
  const count = Math.max(6, Math.min(80, Number(settings.light_motes_count) || 34));
  const motes = useMemo(
    () =>
      Array.from({ length: count }).map(() => ({
        left: Math.random() * 100,
        size: 6 + Math.random() * 14,
        duration: 14 + Math.random() * 16,
        delay: Math.random() * -30,
      })),
    [count]
  );
  if (!settings.light_motes_enabled) return null;
  return (
    <div className="pointer-events-none fixed inset-0 z-[60] overflow-hidden" data-testid="light-effect">
      {motes.map((m, i) => (
        <span
          key={i}
          className="light-mote"
          style={{
            left: `${m.left}%`,
            width: `${m.size}px`,
            height: `${m.size}px`,
            animationDuration: `${m.duration}s`,
            animationDelay: `${m.delay}s`,
          }}
        />
      ))}
    </div>
  );
}
