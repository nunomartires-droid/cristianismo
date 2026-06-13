import React from "react";
import { useApp } from "../contexts/AppContext";

export default function Footer() {
  const { lang, settings } = useApp();
  const text = lang === "en" ? settings.footer_text_en : settings.footer_text_pt;
  const bg = settings.footer_bg_color || "#0B1D3A";
  const color = settings.footer_text_color || "#FFFFFF";
  const tr = (pt, en) => (lang === "pt" ? pt : en);
  return (
    <footer className="relative z-30 mt-16" data-testid="site-footer">
      <div className="w-full py-4 px-6 text-center" style={{ background: bg, color }}>
        {text && <p className="font-nunito text-sm md:text-[15px] font-medium tracking-wide">{text}</p>}
        <div className="mt-2 flex items-center justify-center gap-4 text-xs md:text-sm font-nunito" style={{ color }}>
          <a href="/terms" className="underline opacity-80 hover:opacity-100 transition-opacity" data-testid="footer-terms-link">
            {tr("Termos e Condições", "Terms & Conditions")}
          </a>
          <span className="opacity-40">•</span>
          <a href="/privacy" className="underline opacity-80 hover:opacity-100 transition-opacity" data-testid="footer-privacy-link">
            {tr("Política de Privacidade", "Privacy Policy")}
          </a>
        </div>
      </div>
    </footer>
  );
}
