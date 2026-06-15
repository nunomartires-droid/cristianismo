import React, { useEffect, useState } from "react";
import { useApp } from "../contexts/AppContext";

// Entry "splash": a darkened overlay with an uploaded image that zooms in, then
// disappears with an explosion. A pulsing "Entrar" button makes it clear the user
// can click to enter. Optionally it waits for that click. Fully configurable in the BO.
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
  const requireClick = !!settings?.intro_require_click;
  const showBtn = settings?.intro_button_enabled !== false;
  const btnText = lang === "en"
    ? (settings?.intro_button_text_en || "Enter")
    : (settings?.intro_button_text_pt || "Entrar");

  const [show, setShow] = useState(false);
  const [exiting, setExiting] = useState(false);
  const firstRef = React.useRef(true);
  const langRef = React.useRef(lang);

  // Decide when to show: on first load (respecting frequency) and ALWAYS whenever
  // the language is switched.
  useEffect(() => {
    if (!enabled || !src) return;
    const langChanged = langRef.current !== lang;
    langRef.current = lang;

    if (firstRef.current) {
      firstRef.current = false;
      if (frequency === "session" && sessionStorage.getItem("introShown") === "1") return;
      sessionStorage.setItem("introShown", "1");
      setExiting(false);
      setShow(true);
      return;
    }
    if (langChanged) {
      setExiting(false);
      setShow(true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, src, lang]);

  // Auto-dismiss after the configured duration (unless it must wait for a click).
  useEffect(() => {
    if (!show || exiting || requireClick) return;
    const t = setTimeout(() => setExiting(true), durationMs);
    return () => clearTimeout(t);
  }, [show, exiting, requireClick, durationMs]);

  // Once the exit starts, unmount after the animation finishes.
  useEffect(() => {
    if (!exiting) return;
    const t = setTimeout(() => setShow(false), 950);
    return () => clearTimeout(t);
  }, [exiting]);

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
      {showBtn && !exiting && (
        <button
          type="button"
          className="intro-enter-btn"
          onClick={(e) => { e.stopPropagation(); dismiss(); }}
          data-testid="intro-enter-btn"
        >
          {btnText}
        </button>
      )}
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
