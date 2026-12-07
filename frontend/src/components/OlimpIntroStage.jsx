import React, { useMemo } from "react";

/* Ecrã de entrada "Olimpíada": fundo creme→azul-céu, raios de luz a rodar
   devagar, halo a pulsar, emblema que entra suavemente e depois brilha
   (pulsação dourada + reflexo de luz que atravessa o emblema) e partículas
   de luz a subir. Usado pelo IntroSplash e pela pré-visualização no admin
   quando o efeito de entrada é "olimpiada". */
export function OlimpIntroBackdrop({ exiting = false }) {
  const motes = useMemo(
    () =>
      Array.from({ length: 26 }).map(() => ({
        left: Math.random() * 100,
        size: 6 + Math.random() * 14,
        duration: 7 + Math.random() * 8,
        delay: Math.random() * -12,
      })),
    []
  );
  return (
    <div className={`olimp-intro-bg ${exiting ? "olimp-intro-bg-out" : ""}`} aria-hidden data-testid="olimp-intro-bg">
      <div className="olimp-intro-rays" />
      <div className="olimp-intro-halo" />
      <div className="olimp-intro-motes">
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
    </div>
  );
}

export function OlimpIntroEmblem({ src, exiting = false, sizeVmin = 46 }) {
  if (!src) return null;
  const mask = {
    WebkitMaskImage: `url("${src}")`,
    maskImage: `url("${src}")`,
    WebkitMaskSize: "contain",
    maskSize: "contain",
    WebkitMaskRepeat: "no-repeat",
    maskRepeat: "no-repeat",
    WebkitMaskPosition: "center",
    maskPosition: "center",
  };
  return (
    <div
      className={`olimp-intro-emblem ${exiting ? "olimp-intro-emblem-out" : ""}`}
      style={{ width: `${sizeVmin}vmin`, height: `${sizeVmin}vmin` }}
      data-testid="intro-splash-image"
    >
      <img src={src} alt="" className="olimp-intro-emblem-img" draggable={false} />
      {/* reflexo de luz recortado à forma do emblema */}
      <span className="olimp-intro-shine" style={mask} aria-hidden />
    </div>
  );
}
