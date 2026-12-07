import React from "react";
import { Sparkles } from "lucide-react";
import { useApp } from "../contexts/AppContext";

/* Small square logo used in the Back Office (sidebar, login).
   Uses the site header logo (Admin → Definições → logótipo do cabeçalho);
   falls back to the old star tile when no logo is configured. */
export default function SiteLogoMark({ size = 40, className = "" }) {
  const { settings } = useApp();
  const path = settings?.header_logo_path_pt || settings?.header_logo_path_en;
  if (path) {
    return (
      <img
        src={`${process.env.REACT_APP_BACKEND_URL}/api/files/${path}`}
        alt=""
        style={{ width: size, height: size }}
        className={`object-contain shrink-0 ${className}`}
        data-testid="site-logo-mark"
      />
    );
  }
  return (
    <span style={{ width: size, height: size }} className={`inline-flex items-center justify-center rounded-xl bg-[#F08A1C] text-white shrink-0 ${className}`}>
      <Sparkles size={Math.round(size * 0.48)} strokeWidth={2.5} />
    </span>
  );
}
