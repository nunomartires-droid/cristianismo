import React from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import { Languages, Home as HomeIcon, Sparkles } from "lucide-react";

export default function Header() {
  const { lang, switchLang, t, settings } = useApp();
  const navigate = useNavigate();
  const location = useLocation();
  const isAdmin = location.pathname.startsWith("/admin");
  const isHome = location.pathname === "/";
  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const logoPath = lang === "en" ? settings.logo_image_path_en : settings.logo_image_path_pt;
  const logoUrl = logoPath ? `${backendUrl}/api/files/${logoPath}` : null;

  if (isAdmin) return null;

  return (
    <header className="relative z-30 px-6 md:px-10 pt-6 flex items-center justify-between" data-testid="site-header">
      <Link to="/" className="flex items-center gap-3 group" data-testid="header-logo">
        {logoUrl ? (
          <img src={logoUrl} alt="" className="h-12 md:h-14" />
        ) : (
          <>
            <span className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FF6B6B] shadow-[0_6px_0_#C92A2A] group-hover:translate-y-0.5 transition-transform">
              <Sparkles className="text-white" strokeWidth={2.5} />
            </span>
            {!isHome && (
              <span className="font-fredoka text-2xl md:text-3xl font-bold text-[#0B1D3A] tracking-tight">
                {t("app_name", lang === "pt" ? "NATALMÁTICO" : "X-MATHS Challenge")}
              </span>
            )}
          </>
        )}
      </Link>
      <div className="flex items-center gap-2 md:gap-3">
        <button
          onClick={() => navigate("/")}
          className="hidden sm:inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white border-2 border-[#0B1D3A]/10 text-[#0B1D3A] font-nunito font-semibold hover:border-[#0B1D3A]/30 transition"
          data-testid="header-home-btn"
        >
          <HomeIcon size={18} />
          {t("back", lang === "pt" ? "Início" : "Home")}
        </button>
        <button
          onClick={switchLang}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#0B1D3A] text-white font-nunito font-semibold hover:bg-[#1a2f5a] transition"
          data-testid="language-switcher"
          aria-label="switch language"
        >
          <Languages size={18} />
          {lang === "pt" ? "EN" : "PT"}
        </button>
      </div>
    </header>
  );
}
