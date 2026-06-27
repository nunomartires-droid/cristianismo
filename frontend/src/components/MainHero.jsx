import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { X, ChevronRight, Star } from "lucide-react";
import { getButtonIcon } from "../lib/buttonIcons";

export const MAIN_HERO_DEFAULTS = {
  enabled: false,
  max_width: 1080,
  align: "left", // block alignment: left | center | right
  // main hero image (shown to the right of the text, above the buttons band)
  main_img: "", main_img_show: true, main_img_w: 380, main_img_x: 0, main_img_y: 0,
  // top label
  top_show: true, top_pt: "BEM-VINDO AO", top_en: "WELCOME TO", top_font: "nunito", top_size: 16,
  top_color: "#C8A24B", top_effect: "none", top_align: "left", top_x: 0, top_y: 0, top_lh: 1.2,
  // main title line 1
  l1_show: true, l1_pt: "NATALMÁTICO", l1_en: "X-MATHS", l1_font: "anton", l1_size: 56,
  l1_color: "#1B5E3A", l1_effect: "none", l1_align: "left", l1_x: 0, l1_y: 0, l1_lh: 1.05,
  l1_colors_pt: [], l1_colors_en: [],
  // main title line 2
  l2_show: true, l2_pt: "CONCURSO 2025", l2_en: "CHALLENGE 2025", l2_font: "anton", l2_size: 48,
  l2_color: "#C1121F", l2_effect: "none", l2_align: "left", l2_x: 0, l2_y: 0, l2_lh: 1.05,
  l2_colors_pt: ["#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "", "#C8A24B", "#C8A24B", "#C8A24B", "#C8A24B"],
  l2_colors_en: ["#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "#C1121F", "", "#C8A24B", "#C8A24B", "#C8A24B", "#C8A24B"],
  // paragraph
  txt_show: true,
  txt_pt: "O concurso que transforma a Matemática numa aventura divertida e desafiante! Participa com a tua turma e mostra o que vales.",
  txt_en: "The contest that turns Maths into a fun and challenging adventure! Join with your class and show what you've got.",
  txt_font: "nunito", txt_size: 18, txt_color: "#0B1D3A", txt_effect: "none", txt_align: "left", txt_x: 0, txt_y: 0, txt_lh: 1.5,
  // button 1
  b1_show: true, b1_pt: "VOU PARTICIPAR", b1_en: "I'LL JOIN", b1_sub_pt: "", b1_sub_en: "", b1_font: "outfit", b1_size: 16,
  b1_color: "#FFFFFF", b1_bg: "#1B5E3A", b1_shape: "rounded", b1_icon: "users", b1_effect: "none",
  b1_x: 0, b1_y: 0, b1_action: "route", b1_route: "/compete", b1_link: "", b1_popup_pt: "", b1_popup_en: "", b1_video: "",
  // button 2
  b2_show: true, b2_pt: "SAIBA COMO FUNCIONA", b2_en: "HOW IT WORKS", b2_sub_pt: "", b2_sub_en: "", b2_font: "outfit", b2_size: 16,
  b2_color: "#0B1D3A", b2_bg: "#FFFFFF", b2_shape: "rounded", b2_icon: "play", b2_effect: "none",
  b2_x: 0, b2_y: 0, b2_action: "route", b2_route: "/rules", b2_link: "", b2_popup_pt: "", b2_popup_en: "", b2_video: "",
  // buttons band (below hero): two side images + grid of buttons (configurable columns, unlimited buttons)
  band_show: false,
  btn_columns: 3,
  buttons: [],
  left_img: "", left_img_show: true, left_img_w: 150, left_img_x: 0, left_img_y: 0,
  right_img: "", right_img_show: true, right_img_w: 150, right_img_x: 0, right_img_y: 0,
};

const SHAPES = { pill: "999px", rounded: "16px", rect: "6px" };
const fxClass = (e) => (e && e !== "none" ? `promo-card-fx-${e}` : "");
const translate = (x, y) => `translate(${Number(x) || 0}px, ${Number(y) || 0}px)`;
const flexAlign = (a) => (a === "center" ? "center" : a === "right" ? "flex-end" : "flex-start");

function VideoOrText({ video, content }) {
  if (video) {
    let src = video;
    const yt = video.match(/(?:youtu\.be\/|youtube\.com\/(?:watch\?v=|embed\/))([\w-]+)/);
    if (yt) src = `https://www.youtube.com/embed/${yt[1]}`;
    return (
      <div className="relative w-full" style={{ paddingTop: "56.25%" }}>
        <iframe title="video" src={src} className="absolute inset-0 w-full h-full rounded-xl" allow="autoplay; encrypted-media" allowFullScreen />
      </div>
    );
  }
  return <p className="font-nunito text-[#0B1D3A]/80 whitespace-pre-wrap leading-relaxed">{content}</p>;
}

export default function MainHero({ config, lang = "pt", preview = false, backendUrl = "" }) {
  const navigate = useNavigate();
  const [popup, setPopup] = useState(null);
  const c = { ...MAIN_HERO_DEFAULTS, ...(config || {}) };
  if (!preview && c.enabled === false) return null;

  const tx = (pt, en) => (lang === "en" ? (en || pt) : pt);
  const fileUrl = (p) => (p ? `${backendUrl}/api/files/${p}` : null);

  const runAction = (action, route, link, popupTitle, popupContent, video) => {
    if (preview) return;
    if (action === "route" && route) navigate(route);
    else if (action === "link" && link) window.open(link, /^https?:\/\//.test(link) ? "_blank" : "_self", "noopener");
    else if (action === "popup") setPopup({ title: popupTitle, content: popupContent, video });
  };

  const TextEl = ({ p, tag: Tag = "div", extra = "" }) => {
    if (c[`${p}_show`] === false) return null;
    const text = tx(c[`${p}_pt`], c[`${p}_en`]);
    if (!text) return null;
    const starMatch = text.match(/^\s*[⭐★☆🌟✦✧]\s*/);
    const body = starMatch ? text.slice(starMatch[0].length) : text;
    const letterColors = (p === "l1" || p === "l2") ? (c[`${p}_colors_${lang}`] || []) : null;
    const inner = (letterColors && letterColors.length)
      ? [...body].map((ch, i) => <span key={i} style={{ color: letterColors[i] || c[`${p}_color`] }}>{ch}</span>)
      : body;
    const content = starMatch
      ? (<>
          <Star size={Math.round(Number(c[`${p}_size`]) * 0.82)} fill="currentColor" stroke="none" className="inline-block align-[-0.12em] mr-2" />
          {inner}
        </>)
      : inner;
    return (
      <Tag
        data-testid={`main-hero-${p}`}
        className={`font-${c[`${p}_font`]} ${fxClass(c[`${p}_effect`])} ${extra}`}
        style={{ color: c[`${p}_color`], fontSize: `${c[`${p}_size`]}px`, textAlign: c[`${p}_align`], transform: translate(c[`${p}_x`], c[`${p}_y`]), width: "100%", lineHeight: c[`${p}_lh`] ?? 1.15 }}
      >
        {content}
      </Tag>
    );
  };

  const onBtn = (p) => {
    runAction(c[`${p}_action`], c[`${p}_route`], c[`${p}_link`], tx(c[`${p}_pt`], c[`${p}_en`]), tx(c[`${p}_popup_pt`], c[`${p}_popup_en`]), c[`${p}_video`]);
  };

  const Btn = ({ p }) => {
    if (c[`${p}_show`] === false) return null;
    const label = tx(c[`${p}_pt`], c[`${p}_en`]);
    if (!label) return null;
    const Icon = c[`${p}_icon`] ? getButtonIcon(c[`${p}_icon`], null) : null;
    const sub = tx(c[`${p}_sub_pt`], c[`${p}_sub_en`]);
    return (
      <button
        type="button" onClick={() => onBtn(p)} data-testid={`main-hero-${p}-btn`}
        className={`inline-flex items-center justify-center gap-2.5 font-${c[`${p}_font`]} font-bold transition-transform hover:-translate-y-0.5 ${fxClass(c[`${p}_effect`])}`}
        style={{ background: c[`${p}_bg`], color: c[`${p}_color`], borderRadius: SHAPES[c[`${p}_shape`]] || SHAPES.rounded, fontSize: `${c[`${p}_size`]}px`, padding: "13px 24px", boxShadow: "0 8px 18px rgba(0,0,0,0.18)", border: "1px solid rgba(11,29,58,0.08)", transform: translate(c[`${p}_x`], c[`${p}_y`]) }}
      >
        {Icon && <Icon size={Number(c[`${p}_size`]) + 4} strokeWidth={2.4} />}
        <span className="inline-flex flex-col items-start leading-tight text-left">
          <span>{label}</span>
          {sub && <span className="font-medium opacity-80" style={{ fontSize: `${Math.max(10, Math.round(Number(c[`${p}_size`]) * 0.72))}px` }}>{sub}</span>}
        </span>
      </button>
    );
  };

  const blockMargin = c.align === "center" ? "0 auto" : c.align === "right" ? "0 0 0 auto" : "0 auto 0 0";

  const SideImg = ({ side }) => {
    if (c[`${side}_img_show`] === false || !c[`${side}_img`]) return null;
    return (
      <img src={fileUrl(c[`${side}_img`])} alt="" data-testid={`main-hero-${side}-img`}
        className="shrink-0 object-contain self-center pointer-events-none select-none"
        style={{ width: `${c[`${side}_img_w`]}px`, transform: translate(c[`${side}_img_x`], c[`${side}_img_y`]) }} />
    );
  };

  const BtnCard = (b, i) => {
    if (b.show === false) return null;
    const label = tx(b.label_pt, b.label_en);
    const sub = tx(b.sub_pt, b.sub_en);
    const Icon = b.icon ? getButtonIcon(b.icon, null) : null;
    return (
      <button key={b.id || i} type="button" data-testid={`main-hero-band-btn-${i}`}
        onClick={() => runAction(b.action, b.route, b.link, label, tx(b.popup_pt, b.popup_en), b.video)}
        className="group flex items-center gap-3 rounded-2xl px-5 py-4 text-left shadow-[0_8px_20px_-6px_rgba(11,29,58,0.25)] transition-transform hover:-translate-y-0.5"
        style={{ background: b.bg || "#6366F1", color: b.color || "#FFFFFF" }}>
        {Icon && (
          <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl shrink-0" style={{ background: "rgba(255,255,255,0.18)" }}>
            <Icon size={20} strokeWidth={2.2} />
          </span>
        )}
        <span className="flex-1 min-w-0">
          <span className="block font-outfit font-bold leading-tight uppercase tracking-wide text-[15px]">{label}</span>
          {sub && <span className="block text-xs opacity-80 truncate">{sub}</span>}
        </span>
        <ChevronRight size={18} className="opacity-70 group-hover:translate-x-0.5 transition-transform" />
      </button>
    );
  };

  const cols = Math.min(4, Math.max(1, Number(c.btn_columns) || 3));
  const Band = () => (
    <div className="w-full mt-8 flex items-stretch justify-center gap-4 md:gap-6" data-testid="main-hero-band">
      <SideImg side="left" />
      <div className="flex-1 grid gap-3 md:gap-4 content-center" style={{ gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }}>
        {(c.buttons || []).map((b, i) => BtnCard(b, i))}
      </div>
      <SideImg side="right" />
    </div>
  );

  return (
    <>
      <div className="w-full" data-testid="main-hero" style={{ maxWidth: `${c.max_width}px`, margin: blockMargin }}>
        <div className="flex flex-col lg:flex-row lg:items-center gap-6 lg:gap-10">
          <div className="flex flex-col gap-3 flex-1 min-w-0">
            <TextEl p="top" extra="font-bold uppercase tracking-wider" />
            <div className="flex flex-col gap-0.5">
              <TextEl p="l1" tag="h1" extra="font-extrabold tracking-tight" />
              <TextEl p="l2" tag="h2" extra="font-extrabold tracking-tight" />
            </div>
            <TextEl p="txt" tag="p" extra="max-w-2xl" />
            {(c.b1_show !== false || c.b2_show !== false) && (
              <div className="flex flex-wrap gap-3 mt-2" style={{ justifyContent: flexAlign(c.align) }} data-testid="main-hero-buttons">
                <Btn p="b1" />
                <Btn p="b2" />
              </div>
            )}
          </div>
          {(c.main_img_show !== false && (c.main_img || preview)) && (
            <div className="shrink-0 w-full lg:w-auto flex justify-center" data-testid="main-hero-image-wrap">
              {c.main_img ? (
                <img src={fileUrl(c.main_img)} alt="" data-testid="main-hero-image" className="object-contain max-w-full"
                  style={{ width: `${c.main_img_w}px`, transform: translate(c.main_img_x, c.main_img_y) }} />
              ) : (
                <div className="rounded-2xl border-2 border-dashed border-[#0B1D3A]/20 text-[#0B1D3A]/40 flex items-center justify-center text-xs font-semibold text-center p-4"
                  style={{ width: `${c.main_img_w}px`, height: `${Math.round(c.main_img_w * 0.7)}px` }}>
                  Imagem principal<br />(carregar no editor)
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {(preview || c.band_show) && <Band />}

      {popup && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1D3A]/60 backdrop-blur-sm px-4" data-testid="main-hero-popup" onClick={() => setPopup(null)}>
          <div className="bg-white rounded-3xl p-6 md:p-8 max-w-2xl w-full max-h-[85vh] overflow-y-auto shadow-2xl relative" onClick={(e) => e.stopPropagation()}>
            <button onClick={() => setPopup(null)} data-testid="main-hero-popup-close" className="absolute top-4 right-4 inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#0B1D3A]/5 hover:bg-[#0B1D3A]/10 text-[#0B1D3A]"><X size={18} /></button>
            {popup.title && <h2 className="font-fredoka text-2xl font-bold text-[#0B1D3A] mb-4 pr-10">{popup.title}</h2>}
            <VideoOrText video={popup.video} content={popup.content} />
          </div>
        </div>
      )}
    </>
  );
}
