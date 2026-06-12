import React, { useEffect, useRef, useState } from "react";
import { useApp } from "../contexts/AppContext";
import { Music, VolumeX } from "lucide-react";

// Site-wide background music. Plays a per-language looped track at a low volume.
// Default ON; starts after the first user interaction (browser autoplay policy).
export default function BackgroundMusic() {
  const { settings, lang } = useApp();
  const audioRef = useRef(null);
  const [userOn, setUserOn] = useState(() => {
    const v = localStorage.getItem("bgMusicOn");
    return v === null ? true : v === "true";
  });
  const [started, setStarted] = useState(false);

  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const path = lang === "en" ? settings?.music_path_en : settings?.music_path_pt;
  const src = path ? `${backendUrl}/api/files/${path}` : "";
  const volume = Math.min(1, Math.max(0, (settings?.music_volume ?? 20) / 100));
  const enabled = !!settings?.music_enabled && !!src && userOn;

  // Unlock playback on the first interaction anywhere on the page.
  useEffect(() => {
    const onInteract = () => setStarted(true);
    window.addEventListener("pointerdown", onInteract, { once: true });
    window.addEventListener("keydown", onInteract, { once: true });
    window.addEventListener("touchstart", onInteract, { once: true });
    return () => {
      window.removeEventListener("pointerdown", onInteract);
      window.removeEventListener("keydown", onInteract);
      window.removeEventListener("touchstart", onInteract);
    };
  }, []);

  // Control play/pause/volume whenever the relevant inputs change.
  useEffect(() => {
    const a = audioRef.current;
    if (!a) return;
    a.volume = volume;
    if (enabled && started) {
      a.play().catch(() => {});
    } else {
      a.pause();
    }
  }, [enabled, started, volume, src]);

  if (!settings?.music_enabled || !src) return null;

  const toggle = () => {
    const next = !userOn;
    setUserOn(next);
    localStorage.setItem("bgMusicOn", String(next));
    if (next) setStarted(true);
  };

  return (
    <>
      <audio ref={audioRef} src={src} loop preload="auto" />
      <button
        onClick={toggle}
        data-testid="bg-music-toggle"
        aria-label={userOn ? "Desligar música" : "Ligar música"}
        title={userOn ? "Desligar música de fundo" : "Ligar música de fundo"}
        className={`fixed bottom-4 left-4 z-[9998] h-12 w-12 rounded-full shadow-lg flex items-center justify-center transition-transform hover:scale-110 ${userOn ? "bg-[#C1121F] text-white" : "bg-white text-[#0B1D3A] border border-[#0B1D3A]/15"}`}
      >
        {userOn ? <Music size={20} className="animate-pulse" /> : <VolumeX size={20} />}
      </button>
    </>
  );
}
