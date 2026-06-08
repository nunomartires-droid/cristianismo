import React from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import { Globe, Home as HomeIcon, Sparkles, Mail, MessageCircle } from "lucide-react";
import Countdown from "./Countdown";

export default function Header() {
  const { lang, switchLang, t, settings } = useApp();
  const navigate = useNavigate();
  const location = useLocation();
  const isAdmin = location.pathname.startsWith("/admin");
  const isHome = location.pathname === "/";
  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const logoPath = lang === "en" ? settings.logo_image_path_en : settings.logo_image_path_pt;
  const logoUrl = logoPath && settings.show_logo_image !== false ? `${backendUrl}/api/files/${logoPath}` : null;
  const headerLogoPath = lang === "en" ? settings.header_logo_path_en : settings.header_logo_path_pt;
  const headerLogoUrl = headerLogoPath && settings.show_logo_image !== false ? `${backendUrl}/api/files/${headerLogoPath}` : null;
  const extraText = lang === "en" ? settings.header_extra_text_en : settings.header_extra_text_pt;
  const ticker = lang === "en" ? settings.header_ticker_en : settings.header_ticker_pt;
  const tickerOn = !!settings.header_ticker_enabled && !!ticker;

  if (isAdmin) return null;

  return (
    <>
      {tickerOn && (
        <div className="relative z-30 overflow-hidden bg-[#0B1D3A] text-[#FFD93D]" data-testid="header-ticker">
          <div className="ticker-track py-2 font-nunito font-semibold text-sm md:text-base whitespace-nowrap">
            <span className="px-12">★ {ticker} ★ {ticker} ★ {ticker} ★ {ticker}</span>
          </div>
          <style>{`
            .ticker-track { display:inline-block; animation: ticker-scroll 40s linear infinite; }
            @keyframes ticker-scroll { 0%{transform:translateX(0)} 100%{transform:translateX(-50%)} }
          `}</style>
        </div>
      )}
      <header className="sticky top-0 z-40 px-6 md:px-10 pt-6 pb-3 flex items-center justify-between gap-4 backdrop-blur-md bg-white/70" data-testid="site-header">
        <Link to="/" className="flex items-center gap-3 group" data-testid="header-logo">
          {headerLogoUrl ? (
            <span className="relative inline-flex items-center justify-center w-14 h-14 md:w-16 md:h-16 rounded-full bg-white p-1 shadow-[0_4px_18px_-4px_rgba(11,29,58,0.35)]">
              {/* Animated ring */}
              <span aria-hidden className="absolute inset-0 rounded-full"
                style={{
                  background: "conic-gradient(from 0deg, #FF6B6B, #FFD93D, #005F73, #2D6A4F, #FF6B6B)",
                  WebkitMask: "radial-gradient(circle, transparent 58%, black 60%)",
                  mask: "radial-gradient(circle, transparent 58%, black 60%)",
                  animation: "logo-ring-spin 6s linear infinite",
                }} />
              {/* Glow halo */}
              <span aria-hidden className="absolute -inset-1 rounded-full opacity-60 blur-md"
                style={{ background: "radial-gradient(circle, #FFD93D 0%, transparent 70%)" }} />
              <img src={headerLogoUrl} alt="" className="relative w-full h-full object-cover rounded-full" />
              <style>{`@keyframes logo-ring-spin { to { transform: rotate(360deg); } }`}</style>
            </span>
          ) : (
            <span className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FF6B6B] shadow-[0_6px_0_#C92A2A]">
              <Sparkles className="text-white" strokeWidth={2.5} />
            </span>
          )}
          {!isHome && settings.show_logo_text !== false && (
            <span className="font-fredoka text-2xl md:text-3xl font-bold text-[#0B1D3A] tracking-tight">
              {t("app_name", lang === "pt" ? "NATALMÁTICO" : "X-MATHS Challenge")}
            </span>
          )}
          {extraText && (
            <span className="hidden md:inline-block font-nunito text-sm font-semibold text-[#0B1D3A]/70 ml-2 max-w-xs truncate">
              {extraText}
            </span>
          )}
        </Link>
        {settings.countdown_position === "right_of_logo" && (
          <div className="hidden md:block flex-shrink-0" data-testid="countdown-right-of-logo">
            <Countdown />
          </div>
        )}
        <div className="flex items-center gap-2 md:gap-3 ml-auto">
          {settings.contact_email_enabled && (lang === "en" ? settings.contact_email_en : settings.contact_email) && (
            <a
              href={`mailto:${lang === "en" ? settings.contact_email_en : settings.contact_email}`}
              className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-white border-2 border-[#0B1D3A]/10 text-[#0B1D3A] hover:border-[#FF6B6B] hover:text-[#FF6B6B] transition"
              title={lang === "pt" ? "Enviar email" : "Send email"}
              data-testid="header-email-btn"
              aria-label="email"
            >
              <Mail size={18} />
            </a>
          )}
          {settings.contact_whatsapp_enabled && (lang === "en" ? settings.contact_whatsapp_en : settings.contact_whatsapp) && (
            <a
              href={`https://wa.me/${(lang === "en" ? settings.contact_whatsapp_en : settings.contact_whatsapp).replace(/[^0-9]/g, "")}?text=${encodeURIComponent((lang === "en" ? settings.whatsapp_default_message_en : settings.whatsapp_default_message_pt) || "")}`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-[#25D366] text-white hover:bg-[#1FAE54] transition"
              title="WhatsApp"
              data-testid="header-whatsapp-btn"
              aria-label="whatsapp"
            >
              <MessageCircle size={18} />
            </a>
          )}
          <button onClick={() => navigate("/")} className="hidden sm:inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white border-2 border-[#0B1D3A]/10 text-[#0B1D3A] font-nunito font-semibold hover:border-[#0B1D3A]/30 transition" data-testid="header-home-btn">
            <HomeIcon size={18} /> {lang === "pt" ? "Início" : "Home"}
          </button>
          <button onClick={switchLang} className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-[#0B1D3A] text-white font-nunito font-semibold hover:bg-[#1a2f5a] transition" data-testid="language-switcher">
            <Globe size={18} /> {lang === "pt" ? "EN" : "PT"}
          </button>
        </div>
      </header>
      {settings.countdown_position === "header_below_buttons" && (
        <div className="relative z-30 px-6 md:px-10 pb-3 flex justify-end" data-testid="countdown-header-below-buttons">
          <Countdown />
        </div>
      )}
    </>
  );
}
