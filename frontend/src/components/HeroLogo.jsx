import React from "react";

export const HERO_LOGO_DEFAULTS = {
  enabled: false,
  logo_image: "",
  logo_image_en: "",
  logo_width: 440,
  logo_effect: "none",
  logo_anim: "heroDown",
  logo_delay: 0,
  logo_duration: 0.9,
  badge_enabled: true,
  badge_image: "",
  badge_image_en: "",
  badge_pt: "APRENDE · JOGA · SUPERA!",
  badge_en: "LEARN · PLAY · WIN!",
  badge_bg: "#C1121F",
  badge_color: "#FFFFFF",
  badge_border_color: "#FFD93D",
  badge_border_width: 2,
  badge_font: "luckiest",
  badge_size: 20,
  badge_radius: 999,
  badge_tilt: 0,
  badge_effect: "none",
  badge_anim: "heroUp",
  badge_delay: 0.35,
  badge_duration: 0.9,
  badge_width: 0,
  logo_glow_enabled: false,
  logo_glow_color: "#000000",
  logo_glow_blur: 18,
  logo_glow_opacity: 0.45,
};

const hexToRgba = (hex, a) => {
  const h = (hex || "#000000").replace("#", "");
  const f = h.length === 3 ? h.split("").map((x) => x + x).join("") : h;
  const n = parseInt(f, 16);
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${a})`;
};

const ANIMS = {
  none: null, heroDown: "heroDown", heroUp: "heroUp", heroZoom: "heroZoom", heroPop: "heroPop", heroFade: "heroFade",
};

export default function HeroLogo({ config, lang = "pt", backendUrl, preview = false }) {
  const c = { ...HERO_LOGO_DEFAULTS, ...(config || {}) };
  if (!preview && c.enabled === false) return null;

  const logoPath = lang === "en" && c.logo_image_en ? c.logo_image_en : c.logo_image;
  const logoUrl = logoPath ? `${backendUrl}/api/files/${logoPath}` : null;
  const badgeImgPath = lang === "en" && c.badge_image_en ? c.badge_image_en : c.badge_image;
  const badgeImgUrl = badgeImgPath ? `${backendUrl}/api/files/${badgeImgPath}` : null;
  const badgeText = lang === "en" ? (c.badge_en || c.badge_pt) : c.badge_pt;

  const animStyle = (name, dur, delay) => {
    const a = ANIMS[name];
    return a ? { animation: `${a} ${Math.max(0.1, Number(dur) || 0.9)}s ease both`, animationDelay: `${Number(delay) || 0}s` } : undefined;
  };
  const fx = (e) => (e && e !== "none" ? `promo-card-fx-${e}` : "");

  return (
    <div className="flex flex-col items-center gap-4" data-testid="hero-logo">
      {logoUrl && (
        <div className={fx(c.logo_effect)} style={animStyle(c.logo_anim, c.logo_duration, c.logo_delay)} data-testid="hero-logo-img">
          <img src={logoUrl} alt="logo" style={{
            width: `${c.logo_width}px`, maxWidth: "90vw", height: "auto",
            filter: c.logo_glow_enabled ? `drop-shadow(0 0 ${Number(c.logo_glow_blur) || 0}px ${hexToRgba(c.logo_glow_color, Number(c.logo_glow_opacity))})` : undefined,
          }} />
        </div>
      )}
      {c.badge_enabled !== false && (badgeImgUrl || badgeText) && (
        <div className={fx(c.badge_effect)} style={animStyle(c.badge_anim, c.badge_duration, c.badge_delay)} data-testid="hero-badge">
          {badgeImgUrl ? (
            <img src={badgeImgUrl} alt="badge" style={{ width: c.badge_width ? `${c.badge_width}px` : undefined, maxWidth: "90vw", height: "auto" }} />
          ) : (
            <span className={`inline-block font-${c.badge_font || "luckiest"} font-extrabold`}
              style={{
                background: c.badge_bg, color: c.badge_color,
                border: (Number(c.badge_border_width) || 0) > 0 ? `${c.badge_border_width}px solid ${c.badge_border_color}` : "none",
                borderRadius: `${c.badge_radius}px`, padding: "8px 22px", fontSize: `${c.badge_size}px`,
                transform: c.badge_tilt ? `rotate(${c.badge_tilt}deg)` : undefined,
                boxShadow: "0 8px 20px rgba(0,0,0,0.28)", textShadow: "1px 1px 0 rgba(0,0,0,0.18)",
                letterSpacing: "0.5px",
              }}>
              {badgeText}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
