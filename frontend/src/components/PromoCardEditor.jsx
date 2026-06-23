import React, { useState } from "react";
import PromoCard from "./PromoCard";
import ColorField from "./ColorField";
import { BUTTON_ICONS } from "../lib/buttonIcons";

const FONTS = [
  { v: "nunito", label: "Nunito" }, { v: "fredoka", label: "Fredoka" }, { v: "outfit", label: "Outfit" },
  { v: "manrope", label: "Manrope" }, { v: "baloo", label: "Baloo 2" }, { v: "luckiest", label: "Luckiest Guy" },
  { v: "bangers", label: "Bangers" }, { v: "pacifico", label: "Pacifico" },
];
const SHAPES = [
  ["pill", "Pílula"], ["rounded", "Retângulo arredondado"], ["rect", "Retângulo"], ["ribbon", "Fita"],
  ["burst", "Selo/estrela"], ["tag", "Etiqueta de preço"], ["banner", "Bandeira"], ["chevron", "Seta"],
  ["shield", "Escudo"], ["diamond", "Losango"], ["hexagon", "Hexágono"], ["octagon", "Octógono"],
  ["parallelogram", "Paralelogramo"], ["cut_corners", "Cantos cortados"], ["double_chevron", "Seta dupla"],
  ["bookmark", "Marcador"], ["star4", "Estrela (4 pontas)"],
];
const VIEWS = [
  ["flat", "Normal"], ["persp_left", "Perspetiva esquerda"], ["persp_right", "Perspetiva direita"],
  ["persp_left_strong", "Perspetiva forte esq."], ["persp_right_strong", "Perspetiva forte dir."],
  ["tilt_up", "Inclinado p/ trás"], ["tilt_down", "Inclinado p/ frente"], ["iso", "Isométrica esq."],
  ["iso_right", "Isométrica dir."], ["corner_tl", "3D canto sup. esq."], ["corner_tr", "3D canto sup. dir."],
  ["corner_bl", "3D canto inf. esq."], ["corner_br", "3D canto inf. dir."], ["book_left", "Livro esq."],
  ["book_right", "Livro dir."], ["float", "Flutuante"],
];
const CARD_FX = [
  ["none", "Nenhum"], ["float", "Flutuar"], ["pulse", "Pulsar"], ["swing", "Oscilar"],
  ["glow", "Brilho"], ["shine", "Cintilar"], ["shimmer", "Shimmer"],
];
const BADGE_FX = [
  ["none", "Nenhum"], ["glow", "Brilho"], ["shadow", "Sombra forte"], ["sticker", "Contorno branco"],
  ["pulse", "Pulsar"], ["shine", "Cintilar"],
];
const DIVIDERS = [
  ["none", "Sem linha"], ["line", "Linha simples"], ["glow", "Com brilho"], ["glow_pulse", "Brilho a pulsar"],
  ["gradient", "Gradiente"], ["rainbow", "Arco-íris"], ["shadow", "Com sombra"], ["double", "Dupla"],
  ["dashed", "Tracejada"], ["dotted", "Pontilhada"], ["dots_large", "Pontos grandes"],
];

// White-box defaults for the bottom card.
export const CARD2_DEFAULTS = {
  card_bg1: "#FFFFFF", card_bg2: "#F3F4F8", card_radius: 22, shadow_strength: "medium", width: 320,
  title1_color: "#0B1D3A", title2_color: "#C1121F", subtitle_color: "#0B1D3A", divider_color: "#0B1D3A",
  icon_bg: "#FFD93D", icon_color: "#0B1D3A", badge_bg: "#C1121F", badge_color: "#FFFFFF",
  btn_bg: "#C1121F", btn_color: "#FFFFFF", title_font: "baloo", show_awning: false, dismissible: false,
};

const inp = "w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 text-sm";
const lbl = "text-xs font-semibold";

export default function PromoCardEditor({ pc, setPC, uploadPC, backendUrl }) {
  const [previewLang, setPreviewLang] = useState("pt");
  const v = (k, fb) => (pc[k] !== undefined && pc[k] !== null && pc[k] !== "" ? pc[k] : (CARD2_DEFAULTS[k] ?? fb));
  const merged = { ...CARD2_DEFAULTS, ...pc, enabled: true };

  return (
    <div className="space-y-3" data-testid="promo-card2-editor">
      <div className="rounded-2xl bg-[#e9ebf2] p-6 border border-[#0B1D3A]/10 flex justify-center" data-testid="promo-card2-preview">
        <PromoCard promo={merged} lang={previewLang} backendUrl={backendUrl} preview />
      </div>
      <div className="flex justify-center gap-1">
        {["pt", "en"].map((l) => (
          <button key={l} type="button" onClick={() => setPreviewLang(l)}
            className={`px-3 py-1 rounded-full text-xs font-bold uppercase ${previewLang === l ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/10 text-[#0B1D3A]/60"}`}>{l}</button>
        ))}
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
        <div className="flex flex-wrap items-center gap-5">
          <label className="text-sm flex items-center gap-2 font-semibold"><input type="checkbox" checked={!!pc.enabled} onChange={(e) => setPC("enabled", e.target.checked)} data-testid="promo2-enabled" /> Mostrar caixa ao fundo da imagem</label>
          <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={pc.dismissible === true} onChange={(e) => setPC("dismissible", e.target.checked)} /> Permitir fechar (X)</label>
          <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={pc.show_awning === true} onChange={(e) => setPC("show_awning", e.target.checked)} /> Toldo (riscas) no ícone</label>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <label className={lbl}>Largura (px)<input type="number" min="180" max="600" value={pc.width ?? 320} onChange={(e) => setPC("width", parseInt(e.target.value, 10) || 320)} className={inp} /></label>
          <label className={lbl}>Distância ao fundo (px)<input type="number" min="0" value={pc.offset_y ?? 24} onChange={(e) => setPC("offset_y", parseInt(e.target.value, 10) || 0)} className={inp} data-testid="promo2-offset-y" /></label>
          <label className={lbl}>Cantos (px)<input type="number" min="0" max="48" value={pc.card_radius ?? 22} onChange={(e) => setPC("card_radius", parseInt(e.target.value, 10) || 0)} className={inp} /></label>
          <label className={lbl}>Sombra
            <select value={v("shadow_strength")} onChange={(e) => setPC("shadow_strength", e.target.value)} className={inp}>
              <option value="none">Nenhuma</option><option value="soft">Suave</option><option value="medium">Média</option><option value="strong">Forte</option>
            </select>
          </label>
          <label className={lbl}>Fundo (topo)<ColorField value={v("card_bg1")} onChange={(e) => setPC("card_bg1", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Fundo (base)<ColorField value={v("card_bg2")} onChange={(e) => setPC("card_bg2", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Perspetiva
            <select value={pc.card_view || "flat"} onChange={(e) => setPC("card_view", e.target.value)} className={inp} data-testid="promo2-card-view">
              {VIEWS.map(([val, l]) => <option key={val} value={val}>{l}</option>)}
            </select>
          </label>
          <label className={lbl}>Efeito global
            <select value={pc.card_effect || "none"} onChange={(e) => setPC("card_effect", e.target.value)} className={inp} data-testid="promo2-card-effect">
              {CARD_FX.map(([val, l]) => <option key={val} value={val}>{l}</option>)}
            </select>
          </label>
        </div>

        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-2">
          <label className="text-xs font-bold flex items-center gap-2"><input type="checkbox" checked={!!pc.border_enabled} onChange={(e) => setPC("border_enabled", e.target.checked)} /> Rebordo à volta da caixa</label>
          {pc.border_enabled && (
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              <label className={lbl}>Cor<ColorField value={pc.border_color || "#FFD23F"} onChange={(e) => setPC("border_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
              <label className={lbl}>Tipo
                <select value={pc.border_style || "solid"} onChange={(e) => setPC("border_style", e.target.value)} className={inp}>
                  <option value="solid">Sólido</option><option value="dashed">Tracejado</option><option value="dotted">Pontilhado</option><option value="double">Duplo</option>
                </select>
              </label>
              <label className={lbl}>Espessura: <b>{pc.border_width ?? 3}px</b><input type="range" min="1" max="12" value={pc.border_width ?? 3} onChange={(e) => setPC("border_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            </div>
          )}
        </div>

        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={pc.icon_enabled !== false} onChange={(e) => setPC("icon_enabled", e.target.checked)} data-testid="promo2-icon-enabled" /> Ícone do topo</label>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <label className={lbl}>Tipo
            <select value={pc.icon_type || "lucide"} onChange={(e) => setPC("icon_type", e.target.value)} className={inp}>
              <option value="lucide">Ícone</option><option value="image">Imagem própria</option>
            </select>
          </label>
          {pc.icon_type === "image" ? (
            <div className="text-xs font-semibold md:col-span-2">Imagem
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadPC(e.target.files[0], "icon_image")} className="text-xs" />
                {pc.icon_image && <img src={`${backendUrl}/api/files/${pc.icon_image}`} alt="" className="h-9 w-9 object-contain rounded border" />}
              </div>
            </div>
          ) : (
            <label className={lbl}>Ícone
              <select value={pc.icon_name || "cart"} onChange={(e) => setPC("icon_name", e.target.value)} className={inp}>
                {Object.entries(BUTTON_ICONS).map(([k, val]) => <option key={k} value={k}>{val.label}</option>)}
              </select>
            </label>
          )}
          <label className={lbl}>Fundo do ícone<ColorField value={v("icon_bg")} onChange={(e) => setPC("icon_bg", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Cor do ícone<ColorField value={v("icon_color")} onChange={(e) => setPC("icon_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={`${lbl} md:col-span-3`}>Tamanho do ícone: <b>{pc.icon_size ?? 62}px</b><input type="range" min="36" max="120" value={pc.icon_size ?? 62} onChange={(e) => setPC("icon_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo2-icon-size" /></label>
        </div>

        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={pc.title_enabled !== false} onChange={(e) => setPC("title_enabled", e.target.checked)} data-testid="promo2-title-enabled" /> Título (2 linhas)</label>
        <div className="grid grid-cols-2 gap-3">
          <label className={lbl}>Linha 1 (PT)<input value={pc.title1_pt || ""} onChange={(e) => setPC("title1_pt", e.target.value)} className={inp} data-testid="promo2-title1-pt" /></label>
          <label className={lbl}>Linha 1 (EN)<input value={pc.title1_en || ""} onChange={(e) => setPC("title1_en", e.target.value)} className={inp} /></label>
          <label className={lbl}>Linha 2 (PT)<input value={pc.title2_pt || ""} onChange={(e) => setPC("title2_pt", e.target.value)} className={inp} /></label>
          <label className={lbl}>Linha 2 (EN)<input value={pc.title2_en || ""} onChange={(e) => setPC("title2_en", e.target.value)} className={inp} /></label>
          <label className={lbl}>Cor linha 1<ColorField value={v("title1_color")} onChange={(e) => setPC("title1_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Cor linha 2<ColorField value={v("title2_color")} onChange={(e) => setPC("title2_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={`${lbl} md:col-span-2`}>Fonte do título
            <select value={pc.title_font || "baloo"} onChange={(e) => setPC("title_font", e.target.value)} className={inp}>
              {FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className={`${lbl} md:col-span-2`}>Alinhamento do título
            <select value={pc.title_align || "left"} onChange={(e) => setPC("title_align", e.target.value)} className={inp} data-testid="promo2-title-align">
              <option value="left">Esquerda</option><option value="center">Centrado</option><option value="right">Direita</option>
            </select>
          </label>
          <label className={`${lbl} md:col-span-2`}>Tamanho do título: <b>{pc.title_size ?? 30}px</b><input type="range" min="18" max="56" value={pc.title_size ?? 30} onChange={(e) => setPC("title_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo2-title-size" /></label>
          <label className={`${lbl} md:col-span-2`}>Inclinação do título: <b>{pc.title_tilt ?? 0}°</b><input type="range" min="-15" max="15" value={pc.title_tilt ?? 0} onChange={(e) => setPC("title_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
        </div>

        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={pc.divider_enabled !== false} onChange={(e) => setPC("divider_enabled", e.target.checked)} data-testid="promo2-divider-enabled" /> Linha divisória</label>
        <div className="grid grid-cols-2 gap-3">
          <label className={lbl}>Estilo
            <select value={pc.divider_style || "line"} onChange={(e) => setPC("divider_style", e.target.value)} className={inp} data-testid="promo2-divider-style">
              {DIVIDERS.map(([val, l]) => <option key={val} value={val}>{l}</option>)}
            </select>
          </label>
          <label className={lbl}>Cor<ColorField value={v("divider_color")} onChange={(e) => setPC("divider_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Espessura: <b>{pc.divider_thickness ?? 1}px</b><input type="range" min="1" max="10" value={pc.divider_thickness ?? 1} onChange={(e) => setPC("divider_thickness", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          <label className={lbl}>Inclinação: <b>{pc.divider_tilt ?? 0}°</b><input type="range" min="-15" max="15" value={pc.divider_tilt ?? 0} onChange={(e) => setPC("divider_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
        </div>

        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={pc.badge_enabled !== false} onChange={(e) => setPC("badge_enabled", e.target.checked)} /> Etiqueta destaque</label>
        <div className="grid grid-cols-2 gap-3">
          <label className={lbl}>Texto (PT)<input value={pc.badge_pt || ""} onChange={(e) => setPC("badge_pt", e.target.value)} className={inp} data-testid="promo2-badge-pt" /></label>
          <label className={lbl}>Texto (EN)<input value={pc.badge_en || ""} onChange={(e) => setPC("badge_en", e.target.value)} className={inp} /></label>
          <label className={lbl}>Cor de fundo<ColorField value={v("badge_bg")} onChange={(e) => setPC("badge_bg", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Cor do texto<ColorField value={v("badge_color")} onChange={(e) => setPC("badge_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={`${lbl} md:col-span-2`}>Fonte
            <select value={pc.badge_font || "baloo"} onChange={(e) => setPC("badge_font", e.target.value)} className={inp}>
              {FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className={lbl}>Tamanho: <b>{pc.badge_size ?? 17}px</b><input type="range" min="11" max="30" value={pc.badge_size ?? 17} onChange={(e) => setPC("badge_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          <label className={lbl}>Forma (contorno)
            <select value={pc.badge_shape || "pill"} onChange={(e) => setPC("badge_shape", e.target.value)} className={inp} data-testid="promo2-badge-shape">
              {SHAPES.map(([val, l]) => <option key={val} value={val}>{l}</option>)}
            </select>
          </label>
          <label className={lbl}>Efeito
            <select value={pc.badge_effect || "none"} onChange={(e) => setPC("badge_effect", e.target.value)} className={inp}>
              {BADGE_FX.map(([val, l]) => <option key={val} value={val}>{l}</option>)}
            </select>
          </label>
          <label className={lbl}>Inclinação: <b>{pc.badge_tilt ?? 0}°</b><input type="range" min="-20" max="20" value={pc.badge_tilt ?? 0} onChange={(e) => setPC("badge_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
        </div>

        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={pc.subtitle_enabled !== false} onChange={(e) => setPC("subtitle_enabled", e.target.checked)} data-testid="promo2-subtitle-enabled" /> Subtítulo</label>
        <div className="grid grid-cols-2 gap-3">
          <label className={lbl}>Texto (PT)<input value={pc.subtitle_pt || ""} onChange={(e) => setPC("subtitle_pt", e.target.value)} className={inp} /></label>
          <label className={lbl}>Texto (EN)<input value={pc.subtitle_en || ""} onChange={(e) => setPC("subtitle_en", e.target.value)} className={inp} /></label>
          <label className={lbl}>Cor<ColorField value={v("subtitle_color")} onChange={(e) => setPC("subtitle_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Fonte
            <select value={pc.subtitle_font || "baloo"} onChange={(e) => setPC("subtitle_font", e.target.value)} className={inp}>
              {FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className={lbl}>Tamanho: <b>{pc.subtitle_size || 12}px</b><input type="range" min="9" max="40" value={pc.subtitle_size || 12} onChange={(e) => setPC("subtitle_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo2-subtitle-size" /></label>
        </div>

        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={pc.btn_enabled !== false} onChange={(e) => setPC("btn_enabled", e.target.checked)} data-testid="promo2-btn-enabled" /> Botão (CTA)</label>
        <div className="grid grid-cols-2 gap-3">
          <label className={lbl}>Texto (PT)<input value={pc.btn_pt || ""} onChange={(e) => setPC("btn_pt", e.target.value)} className={inp} data-testid="promo2-btn-pt" /></label>
          <label className={lbl}>Texto (EN)<input value={pc.btn_en || ""} onChange={(e) => setPC("btn_en", e.target.value)} className={inp} /></label>
          <label className={`${lbl} md:col-span-2`}>Link (URL ou /pagina)<input value={pc.btn_link || ""} onChange={(e) => setPC("btn_link", e.target.value)} placeholder="https://... ou /loja" className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>
          <label className={lbl}>Cor de fundo<ColorField value={v("btn_bg")} onChange={(e) => setPC("btn_bg", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={lbl}>Cor do texto<ColorField value={v("btn_color")} onChange={(e) => setPC("btn_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className={`${lbl} md:col-span-2`}>Fonte
            <select value={pc.btn_font || "luckiest"} onChange={(e) => setPC("btn_font", e.target.value)} className={inp}>
              {FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className={`${lbl} md:col-span-2`}>Inclinação do botão: <b>{pc.btn_tilt ?? 0}°</b><input type="range" min="-20" max="20" value={pc.btn_tilt ?? 0} onChange={(e) => setPC("btn_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
        </div>
      </div>
    </div>
  );
}
