import React from "react";
import { useApp } from "../contexts/AppContext";

export default function Footer() {
  const { t, lang } = useApp();
  return (
    <footer className="relative z-30 mt-16 py-6 text-center text-sm font-nunito text-[#0B1D3A]/60" data-testid="site-footer">
      <span className="inline-flex items-center gap-2">
        {t("footer_credits", lang === "pt" ? "Feito com magia natalícia" : "Made with Christmas magic")}
        <span>✶</span>
      </span>
    </footer>
  );
}
