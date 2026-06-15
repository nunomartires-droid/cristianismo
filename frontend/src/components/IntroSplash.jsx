import React, { useEffect, useState } from "react";
import { useApp } from "../contexts/AppContext";

// Entry "splash": a darkened overlay with an uploaded image that zooms in, then
// after N seconds disappears with an explosion effect. Fully configurable in the BO.
export default function IntroSplash() {
  const { settings, lang } = useApp();
  const enabled = !!settings?.intro_enabled;
  const img = lang === "en"
    ? (settings?.intro_image_path_en || settings?.intro_image_path_pt)
    : (settings?.intro_image_path_pt || settings?.intro_image_path_en);
  const src = img ? `${process.env.REACT_APP_BACKEND_URL}/api/files/${img}` : "";
  const durationMs = Math.max(0.5, Number(settings?.intro_duration ?? 3)) * 1000;
  const enter = settings?.intro_enter_effect || "zoom-in";
  const exit = settings?.intro_exit_effect || "explosion";
  const overlay = Math.min(100, Math.max(0, Number(settings?.intro_overlay ?? 80))) / 100;
  const frequency = settings?.intro_frequency || "session";

  const [show, setShow] = useState(false);
  const [exiting, setExiting] = useState(false);

  useEffect(() => {
    if (!enabled || !src) return;
    if (frequency === "session" && sessionStorage.getItem("introShown") === "1") return;
    setShow(true);
    sessionStorage.setItem("introShown", "1");
    const t1 = setTimeout(() => setExiting(true), durationMs);
    const t2 = setTimeout(() => setShow(false), durationMs + 750);
    return () => { clearTimeout(t1); clearTimeout(t2); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, src]);

  if (!show) return null;

  const dismiss = () => setExiting(true);

  return (
    <div
      className={`intro-splash ${exiting ? "intro-overlay-out" : ""}`}
      style={{ "--ov": overlay }}
      onClick={dismiss}
      data-testid="intro-splash"
    >
      <img
        src={src}
        alt=""
        className={`intro-img intro-enter-${enter} ${exiting ? `intro-exit-${exit}` : ""}`}
        data-testid="intro-splash-image"
      />
      {exiting && exit === "explosion" && (
        <>
          <span className="intro-flash" />
          {Array.from({ length: 16 }).map((_, i) => (
            <span
              key={i}
              className="intro-shard"
              style={{
                "--a": `${(360 / 16) * i}deg`,
                "--d": `${150 + (i % 3) * 60}px`,
                background: i % 3 === 0 ? "#FFD93D" : i % 3 === 1 ? "#FF6B6B" : "#ffffff",
              }}
            />
          ))}
        </>
      )}
    </div>
  );
}
