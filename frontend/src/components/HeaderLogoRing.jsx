import React, { useMemo } from "react";

/* Renders an animated ring around a circular logo. Variants: rainbow|solid|dotted|pulse|snow|none */
export default function HeaderLogoRing({ src, variant = "rainbow" }) {
  const flakes = useMemo(
    () =>
      Array.from({ length: 8 }).map((_, i) => ({
        angle: (i * 360) / 8,
        delay: (i * 0.4).toFixed(2),
      })),
    []
  );

  return (
    <span className="relative inline-flex items-center justify-center w-14 h-14 md:w-16 md:h-16 rounded-full bg-white p-1 shadow-[0_4px_18px_-4px_rgba(11,29,58,0.35)]">
      {/* Halo glow */}
      <span aria-hidden className="absolute -inset-1 rounded-full opacity-60 blur-md"
        style={{ background: "radial-gradient(circle, #FFD93D 0%, transparent 70%)" }} />

      {/* Variant ring */}
      {variant === "rainbow" && (
        <span aria-hidden className="absolute inset-0 rounded-full"
          style={{
            background: "conic-gradient(from 0deg, #FF6B6B, #FFD93D, #005F73, #2D6A4F, #FF6B6B)",
            WebkitMask: "radial-gradient(circle, transparent 58%, black 60%)",
            mask: "radial-gradient(circle, transparent 58%, black 60%)",
            animation: "ring-spin 6s linear infinite",
          }} />
      )}
      {variant === "solid" && (
        <span aria-hidden className="absolute inset-0 rounded-full border-[3px] border-[#FF6B6B]" />
      )}
      {variant === "dotted" && (
        <span aria-hidden className="absolute inset-0 rounded-full"
          style={{
            border: "3px dotted #FF6B6B",
            animation: "ring-spin 10s linear infinite",
          }} />
      )}
      {variant === "pulse" && (
        <>
          <span aria-hidden className="absolute inset-0 rounded-full border-[3px] border-[#FF6B6B]" />
          <span aria-hidden className="absolute -inset-1 rounded-full border-[3px] border-[#FF6B6B]"
            style={{ animation: "ring-pulse 1.8s ease-out infinite" }} />
        </>
      )}
      {variant === "snow" && (
        <>
          <span aria-hidden className="absolute inset-0 rounded-full border-[3px] border-[#005F73]/30" />
          {flakes.map((f, i) => (
            <span
              key={i}
              aria-hidden
              className="absolute left-1/2 top-1/2"
              style={{
                width: 4, height: 4, borderRadius: "9999px", background: "#FFFFFF",
                boxShadow: "0 0 4px rgba(255,255,255,0.9)",
                transform: `rotate(${f.angle}deg) translateY(-130%)`,
                transformOrigin: "0 0",
                animation: `snow-orbit 3s linear ${f.delay}s infinite`,
              }}
            />
          ))}
        </>
      )}

      <img src={src} alt="" className="relative w-full h-full object-cover rounded-full" />

      <style>{`
        @keyframes ring-spin { to { transform: rotate(360deg); } }
        @keyframes ring-pulse { 0% { transform: scale(0.9); opacity: 0.8; } 100% { transform: scale(1.4); opacity: 0; } }
        @keyframes snow-orbit { 0% { opacity: 0; } 30% { opacity: 1; } 100% { opacity: 0; transform: rotate(var(--a)) translateY(-200%); } }
      `}</style>
    </span>
  );
}
