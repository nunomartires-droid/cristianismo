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
      <div className="w-full py-4 px-6" style={{ background: bg, color }}>
        <div className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 text-center font-nunito text-sm md:text-[15px]">
          {text && <span className="font-medium tracking-wide">{text}</span>}
          {text && <span className="opacity-40">•</span>}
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
