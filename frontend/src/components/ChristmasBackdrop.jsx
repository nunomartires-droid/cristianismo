import React from "react";

const PRESETS = {
  warm: "linear-gradient(180deg, #FDFBF7 0%, #FFE8D6 35%, #FFD6BA 60%, #E8D5C4 80%, #DDE5C9 100%)",
  cool: "linear-gradient(180deg, #EAF4F4 0%, #CDE7E0 40%, #BFD8D5 70%, #A8C9C6 100%)",
  midnight: "linear-gradient(180deg, #0B1D3A 0%, #18305C 50%, #2D6A4F 100%)",
  candy: "linear-gradient(180deg, #FFE5EC 0%, #FFC2D1 40%, #FFAFCC 70%, #BDE0FE 100%)",
  forest: "linear-gradient(180deg, #DDE5C9 0%, #B7CE96 45%, #2D6A4F 100%)",
  gold: "linear-gradient(180deg, #FFF8E7 0%, #FFE7A0 50%, #FFD93D 100%)",
  aurora: "linear-gradient(180deg, #FDFBF7 0%, #E0C3FC 50%, #8EC5FC 100%)",
  sunset: "linear-gradient(180deg, #FFE0B5 0%, #FF9AA2 50%, #B5838D 100%)",
};

export const GRADIENT_PRESETS = PRESETS;

export default function ChristmasBackdrop({ bgUrl, gradient, customGradient, overlayOpacity }) {
  const grad = customGradient && customGradient.trim() ? customGradient : (PRESETS[gradient] || PRESETS.warm);
  const ov = overlayOpacity == null ? 40 : Math.max(0, Math.min(100, Number(overlayOpacity)));
  return (
    <div className="absolute inset-0 -z-10 overflow-hidden pointer-events-none" aria-hidden>
      {bgUrl ? (
        <>
          <img src={bgUrl} alt="" className="absolute inset-0 w-full h-full object-cover" />
          {ov > 0 && (
            <div className="absolute inset-0 bg-gradient-to-b from-white via-white to-white" style={{ opacity: ov / 100 }} />
          )}
        </>
      ) : (
        <div className="absolute inset-0" style={{ background: grad }} />
      )}
    </div>
  );
}
