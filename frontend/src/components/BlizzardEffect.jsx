import React, { useEffect, useMemo, useState } from "react";
import { useApp } from "../contexts/AppContext";

// "Nevão" — a periodic heavy snowstorm. While active, big fast flakes fall and
// snow piles up on top of the home buttons; the storm starts gentle and gradually
// thickens, then the accumulated snow melts and drips down before normal snow resumes.
// The cycle repeats every `blizzard_interval` seconds (configured in the admin).
const CAP_H = 16;

export default function BlizzardEffect() {
  const { settings } = useApp();
  const enabled = !!settings?.blizzard_enabled;
  const intervalMs = Math.max(8, Number(settings?.blizzard_interval ?? 30)) * 1000;
  const durationMs = Math.max(3, Number(settings?.blizzard_duration ?? 8)) * 1000;
  const meltMs = 3500;

  const [phase, setPhase] = useState("idle"); // idle | blizzard | melting
  const [caps, setCaps] = useState([]);

  // Cycle: blizzard -> melting -> idle, repeating every interval.
  useEffect(() => {
    if (!enabled) { setPhase("idle"); return; }
    let tA, tB;
    const run = () => {
      setPhase("blizzard");
      tA = setTimeout(() => {
        setPhase("melting");
        tB = setTimeout(() => setPhase("idle"), meltMs);
      }, durationMs);
    };
    run();
    const iv = setInterval(run, intervalMs);
    return () => { clearInterval(iv); clearTimeout(tA); clearTimeout(tB); };
  }, [enabled, intervalMs, durationMs]);

  // Track home button positions + shape while caps are visible (re-positions on scroll/resize).
  useEffect(() => {
    if (phase === "idle") { setCaps([]); return; }
    const update = () => {
      const arr = [];
      document.querySelectorAll(".home-btn").forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.width > 0 && r.top < window.innerHeight && r.bottom > 0) {
          const cs = getComputedStyle(el);
          // Follow each button's top corners so the snow matches the shape (pill, clay, etc.).
          const rl = Math.min(parseFloat(cs.borderTopLeftRadius) || 0, CAP_H + 12);
          const rr = Math.min(parseFloat(cs.borderTopRightRadius) || 0, CAP_H + 12);
          arr.push({ left: r.left, top: r.top, width: r.width, rl, rr });
        }
      });
      setCaps(arr);
    };
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, [phase]);

  // Flakes carry slightly positive, spread-out delays so the storm builds up gradually.
  const flakes = useMemo(
    () => Array.from({ length: 110 }).map((_, i) => ({
      left: Math.random() * 100,
      size: 6 + Math.random() * 13,
      duration: 2.4 + Math.random() * 3,
      delay: -0.6 + (i / 110) * 3.4 + Math.random() * 0.5,
      opacity: 0.55 + Math.random() * 0.45,
    })),
    []
  );

  if (!enabled) return null;
  const capClass = phase === "blizzard" ? "accumulate" : phase === "melting" ? "melt" : "";
  const dripPos = [0.18, 0.42, 0.62, 0.84];

  return (
    <>
      {phase === "blizzard" && (
        <div className="blizzard-layer pointer-events-none fixed inset-0 z-[60] overflow-hidden" data-testid="blizzard-effect">
          {flakes.map((f, i) => (
            <span
              key={i}
              className="blizzard-flake"
              style={{
                left: `${f.left}%`,
                width: `${f.size}px`,
                height: `${f.size}px`,
                opacity: f.opacity,
                animationDuration: `${f.duration}s`,
                animationDelay: `${f.delay}s`,
              }}
            />
          ))}
        </div>
      )}
      {phase !== "idle" && caps.map((c, i) => (
        <React.Fragment key={i}>
          <div
            className={`snow-cap ${capClass}`}
            style={{
              left: `${c.left - 2}px`,
              top: `${c.top - CAP_H + 1}px`,
              width: `${c.width + 4}px`,
              height: `${CAP_H}px`,
              borderRadius: `${c.rl}px ${c.rr}px 5px 5px / ${Math.max(c.rl, 10)}px ${Math.max(c.rr, 10)}px 5px 5px`,
              "--cap-dur": `${durationMs}ms`,
              "--cap-melt": `${meltMs}ms`,
            }}
          />
          {phase === "melting" && dripPos.map((p, j) => (
            <span
              key={j}
              className="snow-drip"
              style={{
                left: `${c.left + p * c.width}px`,
                top: `${c.top - 3}px`,
                width: `${5 + (j % 2) * 2}px`,
                height: `${8 + (j % 3) * 5}px`,
                "--drip-dur": `${meltMs}ms`,
                "--drip-delay": `${(j * 0.18).toFixed(2)}s`,
              }}
            />
          ))}
        </React.Fragment>
      ))}
    </>
  );
}
