import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../lib/api";
import { useApp } from "../contexts/AppContext";
import ClayCard, { BUTTON_COLORS, paletteFromColor } from "./ClayCard";
import { getButtonIcon } from "../lib/buttonIcons";
import PromoCard from "./PromoCard";
import CornerLaptop from "./CornerLaptop";

const sortByOrder = (a, b) => (a.order || 0) - (b.order || 0);

function badgeSizes(ring) {
  const on = ring && ring.enabled;
  const size = on ? Number(ring.size) || 40 : 28;
  const m = ring && ring.margin != null ? Math.max(0, Number(ring.margin)) : 10;
  const module = on ? Math.max(28, size) : 28;
  const iconCircle = on ? Math.max(22, Math.round(size * 0.66)) : 28;
  const glyph = Math.round(iconCircle * 0.55);
  const fontSize = on ? Math.max(14, Math.round(size * 0.34)) : 16;
  const padX = on ? (m + 4) : 16;
  const padY = on ? Math.max(4, m) : 6;
  return { on, module, iconCircle, glyph, fontSize, padX, padY };
}

function IconBadge({ Icon, ring, sz }) {
  if (!Icon) return null;
  const anim = ring && ring.anim ? ring.anim : "none";
  const bs = anim === "spin" ? "dashed" : "solid";
  return (
    <span className="relative inline-flex items-center justify-center shrink-0" style={{ width: `${sz.module}px`, height: `${sz.module}px` }}>
      {ring && ring.enabled && (
        <span className={`absolute rounded-full pointer-events-none ${anim !== "none" ? `ring-anim-${anim}` : ""}`} style={{
          width: `${ring.size}px`, height: `${ring.size}px`,
          left: "50%", top: "50%", transform: "translate(-50%, -50%)",
          border: `${ring.thickness}px ${bs} ${ring.color}`,
          opacity: Math.max(0, Math.min(100, Number(ring.opacity))) / 100,
          "--ring-color": ring.color,
        }} />
      )}
      <span className="btn-icon inline-flex items-center justify-center rounded-full" style={{ width: `${sz.iconCircle}px`, height: `${sz.iconCircle}px` }}>
        <Icon size={sz.glyph} strokeWidth={2.4} />
      </span>
    </span>
  );
}

function GroupBadge({ title, color, iconKey, align, format = "pill", effect = "none", opacity = 100, ring = null, tilt = 0, shadow = true }) {
  const c = paletteFromColor(color);
  const Icon = getButtonIcon(iconKey, null);
  const sz = badgeSizes(ring);
  const style = {
    "--btn-bg": c.bg, "--btn-dark": c.dark, "--btn-text": c.text,
    opacity: Math.max(0, Math.min(100, Number(opacity))) / 100,
    overflow: ring && ring.enabled ? "visible" : undefined,
    transform: tilt ? `rotate(${tilt}deg)` : undefined,
    paddingLeft: `${sz.padX}px`, paddingRight: `${sz.padX}px`,
    paddingTop: `${sz.padY}px`, paddingBottom: `${sz.padY}px`,
    boxShadow: shadow === false ? "none" : undefined,
  };
  return (
    <div className={`absolute -top-4 ${align === "right" ? "right-3" : "left-3"} z-10`} data-testid={`side-badge-${align}`}>
      <span className={`home-btn side-badge fmt-${format} fx-${effect} gap-2 font-fredoka font-bold`} style={style}>
        {align !== "right" && <IconBadge Icon={Icon} ring={ring} sz={sz} />}
        <span className="uppercase tracking-wide" style={{ fontSize: `${sz.fontSize}px` }}>{title}</span>
        {align === "right" && <IconBadge Icon={Icon} ring={ring} sz={sz} />}
      </span>
    </div>
  );
}

export default function SideButtons() {
  const navigate = useNavigate();
  const { lang, settings } = useApp();
  const [buttons, setButtons] = useState([]);

  useEffect(() => {
    api.get("/side-buttons").then((r) => setButtons(r.data || [])).catch(() => {});
  }, []);

  const go = (b) => {
    const url = (b.link_url || "").trim();
    if (!url) return;
    if (b.link_type === "external") window.open(url, "_blank", "noopener");
    else navigate(url.startsWith("/") ? url : `/${url}`);
  };

  const alunos = buttons.filter((b) => b.group === "alunos").sort(sortByOrder);
  const docentes = buttons.filter((b) => b.group === "docentes").sort(sortByOrder);
  if (buttons.length === 0) return null;

  const boxEnabled = settings.side_box_enabled !== false;
  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const promo = settings.promo_card;
  const promoInline = promo && promo.enabled !== false && (promo.anchor || "below_alunos") === "below_alunos";
  const InlinePromo = promoInline ? <PromoCard promo={promo} lang={lang} backendUrl={backendUrl} inline /> : null;
  const laptop = settings.corner_laptop;
  const laptopOn = laptop && laptop.enabled !== false;
  const InlineLaptop = laptopOn ? <CornerLaptop config={laptop} lang={lang} backendUrl={backendUrl} inline /> : null;
  const widthPct = settings.side_block_width_pct ?? 20;
  const alunosTop = settings.side_alunos_top_pct ?? 5;
  const alunosLeft = settings.side_alunos_left_pct ?? 3;
  const docTop = settings.side_docentes_top_pct ?? 5;
  const docRight = settings.side_docentes_right_pct ?? 3;
  const boxStyle = {
    backgroundColor: hexWithOpacity(settings.side_box_color || "#FFFFFF", settings.side_box_opacity ?? 85),
  };

  const renderBtn = (b) => (
    <ClayCard
      key={b.id}
      color={b.color}
      format={b.format}
      effect={b.effect}
      size={b.size || "sm"}
      titleSize={b.title_size}
      subtitleSize={b.subtitle_size}
      icon={getButtonIcon(b.icon, null)}
      title={lang === "pt" ? b.label_pt : b.label_en}
      subtitle={lang === "pt" ? b.subtitle_pt : b.subtitle_en}
      onClick={() => go(b)}
      className="w-full"
      testId={`side-btn-${b.id}`}
    />
  );

  const Block = ({ items, group, align }) => {
    if (items.length === 0) return null;
    const title = group === "alunos"
      ? (lang === "pt" ? settings.side_alunos_title_pt : settings.side_alunos_title_en) || "Alunos"
      : (lang === "pt" ? settings.side_docentes_title_pt : settings.side_docentes_title_en) || "Docentes";
    const badgeColor = group === "alunos" ? (settings.side_alunos_badge_color || "mix_green") : (settings.side_docentes_badge_color || "mix_purple");
    const badgeIcon = group === "alunos" ? (settings.side_alunos_badge_icon || "graduation") : (settings.side_docentes_badge_icon || "graduation");
    const badgeFormat = group === "alunos" ? (settings.side_alunos_badge_format || "pill") : (settings.side_docentes_badge_format || "pill");
    const badgeEffect = group === "alunos" ? (settings.side_alunos_badge_effect || "none") : (settings.side_docentes_badge_effect || "none");
    const badgeOpacity = group === "alunos" ? (settings.side_alunos_badge_opacity ?? 100) : (settings.side_docentes_badge_opacity ?? 100);
    const ring = group === "alunos" ? {
      enabled: settings.side_alunos_badge_ring_enabled === true,
      color: settings.side_alunos_badge_ring_color || "#FFFFFF",
      thickness: settings.side_alunos_badge_ring_thickness ?? 2,
      size: settings.side_alunos_badge_ring_size ?? 40,
      opacity: settings.side_alunos_badge_ring_opacity ?? 70,
      anim: settings.side_alunos_badge_ring_anim || "none",
      margin: settings.side_alunos_badge_ring_margin ?? 10,
    } : {
      enabled: settings.side_docentes_badge_ring_enabled === true,
      color: settings.side_docentes_badge_ring_color || "#FFFFFF",
      thickness: settings.side_docentes_badge_ring_thickness ?? 2,
      size: settings.side_docentes_badge_ring_size ?? 40,
      opacity: settings.side_docentes_badge_ring_opacity ?? 70,
      anim: settings.side_docentes_badge_ring_anim || "none",
      margin: settings.side_docentes_badge_ring_margin ?? 10,
    };
    const tilt = group === "alunos" ? (settings.side_alunos_badge_tilt ?? 0) : (settings.side_docentes_badge_tilt ?? 0);
    const badgeShadow = group === "alunos" ? (settings.side_alunos_badge_shadow !== false) : (settings.side_docentes_badge_shadow !== false);
    const boxShadowOn = settings.side_box_shadow !== false;
    const sz = badgeSizes(ring);
    const badgeH = sz.module + 2 * sz.padY;
    const boxPadTop = Math.max(28, badgeH - 16 + 12);
    return (
      <div className="relative" data-testid={`side-block-${group}`}>
        {boxEnabled && <GroupBadge title={title} color={badgeColor} iconKey={badgeIcon} align={align} format={badgeFormat} effect={badgeEffect} opacity={badgeOpacity} ring={ring} tilt={tilt} shadow={badgeShadow} />}
        <div
          className={boxEnabled ? `rounded-3xl ${boxShadowOn ? "shadow-xl" : ""} backdrop-blur-sm border border-white/40 px-3 pb-3 flex flex-col gap-3` : "flex flex-col gap-3"}
          style={boxEnabled ? { ...boxStyle, paddingTop: `${boxPadTop}px` } : undefined}
        >
          {items.map(renderBtn)}
        </div>
      </div>
    );
  };

  return (
    <>
      {/* Desktop: floating boxes positioned over the background panels (% of full-width area) */}
      <div className="hidden lg:block absolute z-20" style={{ top: `${alunosTop}%`, left: `${alunosLeft}%`, width: `${widthPct}%` }} data-testid="side-col-alunos">
        <Block items={alunos} group="alunos" align="left" />
        {InlinePromo}
      </div>
      <div className="hidden lg:block absolute z-20" style={{ top: `${docTop}%`, right: `${docRight}%`, width: `${widthPct}%` }}>
        <Block items={docentes} group="docentes" align="right" />
        {InlineLaptop}
      </div>

      {/* Mobile/tablet: stacked below content */}
      <div className="lg:hidden mt-12 space-y-10" data-testid="side-buttons-mobile">
        <Block items={alunos} group="alunos" align="left" />
        {InlinePromo}
        <Block items={docentes} group="docentes" align="left" />
        {laptopOn && laptop.hide_mobile === false && InlineLaptop}
      </div>
    </>
  );
}

function hexWithOpacity(hex, opacityPct) {
  const o = Math.max(0, Math.min(100, Number(opacityPct))) / 100;
  let h = (hex || "#FFFFFF").replace("#", "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const r = parseInt(h.slice(0, 2), 16) || 255;
  const g = parseInt(h.slice(2, 4), 16) || 255;
  const b = parseInt(h.slice(4, 6), 16) || 255;
  return `rgba(${r}, ${g}, ${b}, ${o})`;
}
