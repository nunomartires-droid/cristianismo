import React from "react";
import { useApp } from "../contexts/AppContext";

export default function Footer() {
  const { lang, settings } = useApp();
  const text = lang === "en" ? settings.footer_text_en : settings.footer_text_pt;
  const bg = settings.footer_bg_color || "#0B1D3A";
  const color = settings.footer_text_color || "#FFFFFF";
  if (!text) return null;
  return (
    <footer className="relative z-30 mt-16" data-testid="site-footer">
      <div className="w-full py-4 px-6 text-center" style={{ background: bg, color }}>
        <p className="font-nunito text-sm md:text-[15px] font-medium tracking-wide">{text}</p>
      </div>
    </footer>
  );
}
