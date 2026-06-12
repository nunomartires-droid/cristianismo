import React, { useEffect, useMemo, useState } from "react";
import { useApp } from "../contexts/AppContext";

// "Nevão" — a periodic heavy snowstorm. While active, big fast flakes fall and
// snow piles up on top of the home buttons; then it melts and normal snow resumes.
// The cycle repeats every `blizzard_interval` seconds (configured in the admin).
export default function BlizzardEffect() {
  const { settings } = useApp();
  const enabled = !!settings?.blizzard_enabled;
  const intervalMs = Math.max(8, Number(settings?.blizzard_interval ?? 30)) * 1000;
  const durationMs = Math.max(3, Number(settings?.blizzard_duration ?? 8)) * 1000;
  const meltMs = 3000;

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

  // Track home button positions while caps are visible (re-positions on scroll/resize).
  useEffect(() => {
    if (phase === "idle") { setCaps([]); return; }
    const update = () => {
      const arr = [];
      document.querySelectorAll(".home-btn").forEach((el) => {
        const r = el.getBoundingClientRect();
        if (r.width > 0 && r.top < window.innerHeight && r.bottom > 0) {
          arr.push({ left: r.left, top: r.top, width: r.width });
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

  const flakes = useMemo(
    () => Array.from({ length: 95 }).map(() => ({
      left: Math.random() * 100,
      size: 6 + Math.random() * 13,
      duration: 2.4 + Math.random() * 3,
      delay: Math.random() * -5,
      opacity: 0.55 + Math.random() * 0.45,
    })),
    []
  );

  if (!enabled) return null;
  const capH = 16;
  const capClass = phase === "blizzard" ? "accumulate" : phase === "melting" ? "melt" : "";

  return (
    <>
      {phase === "blizzard" && (
        <div className="pointer-events-none fixed inset-0 z-[60] overflow-hidden" data-testid="blizzard-effect">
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
        <div
          key={i}
          className={`snow-cap ${capClass}`}
          style={{
            left: `${c.left - 2}px`,
            top: `${c.top - capH + 1}px`,
            width: `${c.width + 4}px`,
            height: `${capH}px`,
            "--cap-dur": `${durationMs}ms`,
            "--cap-melt": `${meltMs}ms`,
          }}
        />
      ))}
    </>
  );
}
