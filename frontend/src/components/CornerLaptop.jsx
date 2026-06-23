import React from "react";
import { useNavigate } from "react-router-dom";

export const CORNER_LAPTOP_DEFAULTS = {
  enabled: false,
  hide_mobile: true,
  z_index: 30,
  offset_x: 20,
  offset_y: 20,
  width: 320,
  link: "",
  float_anim: true,
  // frame
  lid_color: "#C2C6CE",
  base_color: "#AFB3BC",
  bezel_color: "#14171F",
  bezel_width: 9,
  screen_radius: 6,
  shadow: "strong",
  glow: false,
  glow_color: "#FFD93D",
  // screen content
  screen_image: "",
  screen_image_en: "",
  screen_fit: "cover",
  screen_bg1: "#1E3A8A",
  screen_bg2: "#3B82F6",
  // tag / speech bubble
  tag_enabled: true,
  tag_pt: "EXPERIMENTA O JOGO!",
  tag_en: "TRY THE GAME!",
  tag_bg: "#1B8A3A",
  tag_color: "#FFFFFF",
  tag_border_color: "#FFFFFF",
  tag_border_width: 0,
  tag_font: "luckiest",
  tag_size: 22,
  tag_radius: 18,
  tag_tilt: -3,
  tag_pos: "top_right",
  tag_effect: "none",
  tag_offset_x: 0,
  tag_offset_y: 0,
  card_view: "flat",
};

const VIEWS = {
  flat: undefined,
  persp_left: "perspective(800px) rotateY(14deg)",
  persp_right: "perspective(800px) rotateY(-14deg)",
  persp_left_strong: "perspective(700px) rotateY(26deg)",
  persp_right_strong: "perspective(700px) rotateY(-26deg)",
  tilt_up: "perspective(800px) rotateX(12deg)",
  tilt_down: "perspective(800px) rotateX(-12deg)",
  iso: "perspective(900px) rotateX(8deg) rotateY(-12deg)",
  iso_right: "perspective(900px) rotateX(8deg) rotateY(12deg)",
  corner_tl: "perspective(900px) rotateX(10deg) rotateY(14deg)",
  corner_tr: "perspective(900px) rotateX(10deg) rotateY(-14deg)",
  corner_bl: "perspective(900px) rotateX(-10deg) rotateY(14deg)",
  corner_br: "perspective(900px) rotateX(-10deg) rotateY(-14deg)",
  book_left: "perspective(600px) rotateY(38deg)",
  book_right: "perspective(600px) rotateY(-38deg)",
  float: "perspective(1200px) rotateX(5deg)",
};

const SHADOWS = {
  none: "none",
  soft: "0 12px 24px rgba(0,0,0,0.22)",
  medium: "0 22px 44px rgba(0,0,0,0.38)",
  strong: "0 34px 70px rgba(0,0,0,0.55)",
};

export default function CornerLaptop({ config, lang = "pt", backendUrl, preview = false }) {
  const navigate = useNavigate();
  const c = { ...CORNER_LAPTOP_DEFAULTS, ...(config || {}) };
  if (!preview && c.enabled === false) return null;

  const W = Math.max(140, Number(c.width) || 320);
  const screenH = Math.round(W * 0.625);
  const baseW = Math.round(W * 1.16);
  const baseH = Math.max(10, Math.round(W * 0.05));
  const hingeH = Math.max(5, Math.round(W * 0.016));
  const bezel = Math.max(0, Number(c.bezel_width) || 0);
  const rad = Math.max(0, Number(c.screen_radius) || 0);

  const imgPath = lang === "en" && c.screen_image_en ? c.screen_image_en : c.screen_image;
  const imgUrl = imgPath ? `${backendUrl}/api/files/${imgPath}` : null;
  const screenBg = `linear-gradient(150deg, ${c.screen_bg1 || "#1E3A8A"} 0%, ${c.screen_bg2 || "#3B82F6"} 100%)`;

  const tagText = lang === "en" ? (c.tag_en || c.tag_pt) : c.tag_pt;
  const tagSize = Number(c.tag_size) || 22;
  const tail = Math.max(12, Math.round(tagSize * 0.7));

  const handleClick = () => {
    if (preview || !c.link) return;
    if (/^https?:\/\//.test(c.link)) window.open(c.link, "_blank", "noopener");
    else navigate(c.link);
  };

  const TAG_POS = {
    top_right: { right: "-4px", bottom: "86%" },
    top_left: { left: "-4px", bottom: "86%" },
    top_center: { left: "50%", bottom: "100%" },
  };
  const posStyle = TAG_POS[c.tag_pos] || TAG_POS.top_right;
  const tagTransforms = [];
  if (c.tag_pos === "top_center") tagTransforms.push("translateX(-50%)");
  tagTransforms.push(`translate(${Number(c.tag_offset_x) || 0}px, ${-(Number(c.tag_offset_y) || 0)}px)`);
  if (c.tag_tilt) tagTransforms.push(`rotate(${c.tag_tilt}deg)`);

  const tailLeft = c.tag_pos === "top_left" ? "22%" : c.tag_pos === "top_center" ? "50%" : "72%";
  const tagBorder = (Number(c.tag_border_width) || 0) > 0 ? `${c.tag_border_width}px solid ${c.tag_border_color || "#FFFFFF"}` : "none";
  const tagFxClass = c.tag_effect && c.tag_effect !== "none" ? `promo-card-fx-${c.tag_effect}` : "";

  const tag = c.tag_enabled !== false && tagText ? (
    <div className={`absolute z-10 ${tagFxClass}`} data-testid="corner-laptop-tag"
      style={{ ...posStyle, transform: tagTransforms.join(" "), transformOrigin: "center bottom" }}>
      <div className="relative">
        <div className={`relative font-${c.tag_font || "luckiest"} font-extrabold leading-tight text-center whitespace-pre-line`}
          style={{
            background: c.tag_bg || "#1B8A3A", color: c.tag_color || "#FFFFFF",
            border: tagBorder, borderRadius: `${c.tag_radius ?? 18}px`,
            padding: "8px 16px", fontSize: `${tagSize}px`,
            boxShadow: "0 10px 24px rgba(0,0,0,0.30)", textShadow: "1px 1px 0 rgba(0,0,0,0.18)",
          }}>
          {tagText}
        </div>
        <div className="absolute" aria-hidden
          style={{
            width: tail, height: tail, left: tailLeft, bottom: -(tail / 2),
            transform: "translateX(-50%) rotate(45deg)",
            background: c.tag_bg || "#1B8A3A",
            borderRight: tagBorder, borderBottom: tagBorder,
            borderBottomRightRadius: "3px",
          }} />
      </div>
    </div>
  ) : null;

  const assembly = (
    <div className="relative" style={{ width: baseW }} data-testid="corner-laptop">
      {tag}
      <div onClick={handleClick} style={{ cursor: !preview && c.link ? "pointer" : "default", transform: VIEWS[c.card_view || "flat"], transformStyle: VIEWS[c.card_view || "flat"] ? "preserve-3d" : undefined }}>
        {/* Lid / screen */}
        <div style={{
          width: W, margin: "0 auto", background: c.lid_color || "#C2C6CE",
          borderRadius: `${rad + 8}px`, padding: "5px",
          boxShadow: SHADOWS[c.shadow] || SHADOWS.strong,
          filter: c.glow ? `drop-shadow(0 0 14px ${c.glow_color || "#FFD93D"})` : undefined,
        }}>
          <div style={{ background: c.bezel_color || "#14171F", borderRadius: `${rad + 4}px`, padding: bezel, position: "relative" }}>
            <div style={{ position: "absolute", top: Math.max(2, bezel * 0.45), left: "50%", transform: "translateX(-50%)", width: 5, height: 5, borderRadius: "50%", background: "#3a3f48" }} />
            <div style={{ width: "100%", height: screenH, borderRadius: `${rad}px`, overflow: "hidden", background: screenBg, position: "relative" }}>
              {imgUrl && (
                <img src={imgUrl} alt="" style={{ position: "absolute", inset: 0, width: "100%", height: "100%", objectFit: c.screen_fit || "cover" }} />
              )}
            </div>
          </div>
        </div>
        {/* Hinge */}
        <div style={{ width: W * 0.5, height: hingeH, margin: "0 auto", background: `linear-gradient(180deg, ${c.base_color || "#AFB3BC"}, rgba(0,0,0,0.25))`, borderRadius: "0 0 4px 4px" }} />
        {/* Base / keyboard deck */}
        <div style={{
          width: baseW, height: baseH, margin: "0 auto", position: "relative",
          background: `linear-gradient(180deg, #FFFFFF 0%, ${c.base_color || "#AFB3BC"} 38%, rgba(0,0,0,0.32) 100%)`,
          clipPath: "polygon(5% 0, 95% 0, 100% 100%, 0 100%)",
          boxShadow: "0 14px 22px rgba(0,0,0,0.30)",
        }}>
          <div style={{ position: "absolute", top: "16%", left: "50%", transform: "translateX(-50%)", width: "26%", height: "34%", borderRadius: "2px", background: "rgba(0,0,0,0.18)" }} />
        </div>
      </div>
    </div>
  );

  if (preview) return assembly;

  const wrapperFx = c.float_anim ? "promo-card-fx-float" : "";
  return (
    <div className={`fixed ${c.hide_mobile ? "hidden md:block" : "block"}`}
      style={{ right: `${c.offset_x ?? 20}px`, bottom: `${c.offset_y ?? 20}px`, zIndex: c.z_index ?? 30 }}
      data-testid="corner-laptop-wrap">
      <div className={wrapperFx}>{assembly}</div>
    </div>
  );
}
