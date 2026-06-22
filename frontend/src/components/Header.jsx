import React, { useEffect, useState } from "react";
import { Link, useNavigate, useLocation } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import { useAccount } from "../contexts/AccountContext";
import { Globe, Home as HomeIcon, Sparkles, Mail, MessageCircle, UserCircle } from "lucide-react";
import Countdown from "./Countdown";
import HeaderLogoRing from "./HeaderLogoRing";

export default function Header() {
  const { lang, switchLang, t, settings } = useApp();
  const { account } = useAccount();
  const navigate = useNavigate();
  const location = useLocation();
  const isAdmin = location.pathname.startsWith("/admin");
  const isHome = location.pathname === "/";
  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const autohide = !!settings.header_autohide;
  const [hidden, setHidden] = useState(false);

  useEffect(() => {
    if (!autohide) { setHidden(false); return; }
    let last = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      if (y > last && y > 120) setHidden(true);
      else if (y < last) setHidden(false);
      last = y;
    };
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, [autohide]);

  const logoPath = lang === "en" ? settings.logo_image_path_en : settings.logo_image_path_pt;
  const logoUrl = logoPath && settings.show_logo_image !== false ? `${backendUrl}/api/files/${logoPath}` : null;
  const headerLogoPath = lang === "en" ? settings.header_logo_path_en : settings.header_logo_path_pt;
  const headerLogoUrl = headerLogoPath && settings.show_logo_image !== false ? `${backendUrl}/api/files/${headerLogoPath}` : null;
  const extraText = lang === "en" ? settings.header_extra_text_en : settings.header_extra_text_pt;
  const brandTitle = lang === "en" ? settings.header_brand_title_en : settings.header_brand_title_pt;
  const brandSubtitle = lang === "en" ? settings.header_brand_subtitle_en : settings.header_brand_subtitle_pt;
  const brandUrl = settings.header_brand_url || "";
  const ticker = lang === "en" ? settings.header_ticker_en : settings.header_ticker_pt;
  const tickerOn = !!settings.header_ticker_enabled && !!ticker;

  if (isAdmin) return null;
  if (settings.header_enabled === false) return null;

  return (
    <div className={`sticky top-0 z-40 transition-transform duration-300 ${hidden ? "-translate-y-full" : "translate-y-0"}`} data-testid="site-header-wrap">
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
      <header className="px-6 md:px-10 pt-6 pb-3 flex items-center justify-between gap-4 backdrop-blur-md bg-white/70" data-testid="site-header">
        <div className="flex items-center gap-3">
          <Link to="/" className="flex items-center group shrink-0" data-testid="header-logo">
            {headerLogoUrl ? (
              <HeaderLogoRing src={headerLogoUrl} variant={settings.header_logo_ring_variant || "rainbow"} />
            ) : (
              <span className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-[#FF6B6B] shadow-[0_6px_0_#C92A2A]">
                <Sparkles className="text-white" strokeWidth={2.5} />
              </span>
            )}
          </Link>
          {(brandTitle || brandSubtitle) && (() => {
            const inner = (
              <>
                {brandTitle && (
                  <span className="font-fredoka text-base md:text-xl font-bold text-[#0B1D3A] tracking-wide group-hover/brand:text-[#C1121F] transition-colors">
                    {brandTitle}
                  </span>
                )}
                {brandSubtitle && (
                  <span className="font-nunito text-[10px] md:text-xs font-semibold text-[#0B1D3A]/60 tracking-[0.22em] mt-0.5">
                    {brandSubtitle}
                  </span>
                )}
              </>
            );
            const cls = "flex flex-col justify-center leading-none";
            return brandUrl ? (
              <a href={brandUrl} target="_blank" rel="noreferrer" className={`group/brand ${cls} hover:opacity-90`} data-testid="header-brand" title={brandTitle || ""}>
                {inner}
              </a>
            ) : (
              <span className={`group/brand ${cls}`} data-testid="header-brand">
                {inner}
              </span>
            );
          })()}
          {!isHome && settings.show_logo_text !== false && (
            <Link to="/" data-testid="header-app-name" className="font-fredoka text-xl md:text-2xl lg:text-3xl font-bold text-[#0B1D3A] tracking-tight whitespace-nowrap pl-3 border-l border-[#0B1D3A]/15">
              {t("app_name", lang === "pt" ? "NATALMÁTICO" : "X-MATHS Challenge")}
            </Link>
          )}
          {extraText && (
            <span className="hidden md:inline-block font-nunito text-sm font-semibold text-[#0B1D3A]/70 ml-2 max-w-xs truncate">
              {extraText}
            </span>
          )}
        </div>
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
          {(account ||
            settings.account_email_enabled !== false ||
            (!!process.env.REACT_APP_GOOGLE_CLIENT_ID && settings.account_google_enabled !== false) ||
            (!!process.env.REACT_APP_FACEBOOK_APP_ID && settings.account_facebook_enabled !== false)) && (
            <button onClick={() => navigate(account ? "/account/dashboard" : "/account")}
              className="inline-flex items-center justify-center w-10 h-10 rounded-full bg-white border-2 border-[#0B1D3A]/10 text-[#0B1D3A] hover:border-[#005F73] hover:text-[#005F73] transition"
              title={lang === "pt" ? "Área de conta" : "Account area"} data-testid="header-account-btn" aria-label="account">
              <UserCircle size={18} />
            </button>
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
    </div>
  );
}
