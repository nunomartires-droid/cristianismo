import React, { useEffect, useState } from "react";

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

export default function ChristmasBackdrop({
  bgUrl, gradient, customGradient, overlayOpacity,
  fit = "cover", position = "center", blur = 0, kenBurns = false,
  parallax = false, glass = false, blendMode = "normal", fixed = false,
  overlayColor = "#ffffff", topOffset = 0,
}) {
  const grad = customGradient && customGradient.trim() ? customGradient : (PRESETS[gradient] || PRESETS.warm);
  const ov = overlayOpacity == null ? 40 : Math.max(0, Math.min(100, Number(overlayOpacity)));
  const blurPx = Math.max(0, Math.min(40, Number(blur) || 0));

  const [scrollY, setScrollY] = useState(0);
  useEffect(() => {
    if (!parallax || !bgUrl) return;
    const onScroll = () => setScrollY(window.scrollY || 0);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [parallax, bgUrl]);

  const wrapperClass = `${fixed ? "fixed inset-0" : "absolute left-0 right-0"} -z-10 overflow-hidden pointer-events-none`;
  const wrapperStyle = fixed ? undefined : { top: -topOffset, bottom: 0 };

  const imgStyle = {
    objectFit: fit,
    objectPosition: position,
    filter: blurPx > 0 ? `blur(${blurPx}px)` : undefined,
    mixBlendMode: blendMode !== "normal" ? blendMode : undefined,
    transform: parallax ? `translate3d(0, ${scrollY * 0.3}px, 0) scale(1.15)` : undefined,
    willChange: parallax ? "transform" : undefined,
  };

  return (
    <div className={wrapperClass} style={wrapperStyle} aria-hidden data-testid="christmas-backdrop">
      {bgUrl ? (
        <>
          <img
            src={bgUrl}
            alt=""
            className={`absolute inset-0 w-full h-full ${kenBurns ? "bg-ken-burns" : ""}`}
            style={imgStyle}
          />
          {glass && (
            <div className="absolute inset-0 backdrop-blur-md bg-white/10" style={{ WebkitBackdropFilter: "blur(12px)" }} />
          )}
          {ov > 0 && (
            <div className="absolute inset-0" style={{ background: overlayColor || "#ffffff", opacity: ov / 100 }} />
          )}
        </>
      ) : (
        <div className="absolute inset-0" style={{ background: grad }} />
      )}
    </div>
  );
}
