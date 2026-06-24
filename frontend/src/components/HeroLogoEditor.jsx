import React, { useState } from "react";
import HeroLogo, { HERO_LOGO_DEFAULTS, MOLD_OPTIONS } from "./HeroLogo";
import ColorField from "./ColorField";
import { EFFECT_OPTIONS } from "../lib/effectPresets";

const FONTS = [
  ["luckiest", "Luckiest Guy"], ["fredoka", "Fredoka"], ["nunito", "Nunito"], ["outfit", "Outfit"], ["manrope", "Manrope"], ["baloo", "Baloo 2"],
];
const ANIMS = [
  ["none", "Sem entrada"], ["heroDown", "Descer"], ["heroUp", "Subir"], ["heroZoom", "Zoom"], ["heroPop", "Pop (saltar)"], ["heroFade", "Aparecer"],
];
const FX = [
  ["none", "Nenhum"], ["float", "Flutuar"], ["pulse", "Pulsar"], ["swing", "Oscilar"], ["glow", "Brilho"], ["shine", "Cintilar"],
];
const inp = "w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 text-sm";
const cf = "w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15";
const lbl = "text-xs font-semibold";

export default function HeroLogoEditor({ hl, setHL, uploadHL, backendUrl }) {
  const [plang, setPlang] = useState("pt");
  const c = { ...HERO_LOGO_DEFAULTS, ...hl };

  return (
    <div className="space-y-3" data-testid="hero-logo-editor">
      <div className="rounded-2xl bg-[#0B1D3A] p-8 border border-[#0B1D3A]/10 flex justify-center overflow-hidden">
        <HeroLogo config={{ ...c, enabled: true }} lang={plang} backendUrl={backendUrl} preview />
      </div>
      <div className="flex justify-center gap-1">
        {["pt", "en"].map((l) => (
          <button key={l} type="button" onClick={() => setPlang(l)} className={`px-3 py-1 rounded-full text-xs font-bold uppercase ${plang === l ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/10 text-[#0B1D3A]/60"}`}>{l}</button>
        ))}
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
        <label className="text-sm flex items-center gap-2 font-semibold"><input type="checkbox" checked={!!hl.enabled} onChange={(e) => setHL("enabled", e.target.checked)} data-testid="hl-enabled" /> Mostrar este conjunto (logótipo + badge + estrela) na zona central</label>

        {/* ===== LOGOTIPO ===== */}
        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-3">
          <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={c.logo_visible !== false} onChange={(e) => setHL("logo_visible", e.target.checked)} data-testid="hl-logo-visible" /> Mostrar logótipo</label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="text-xs font-semibold">Imagem (PT)
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], "logo_image")} className="text-xs" data-testid="hl-logo-pt" />
                {c.logo_image && <img src={`${backendUrl}/api/files/${c.logo_image}`} alt="" className="h-9 rounded border bg-[#0B1D3A]" />}
              </div>
            </div>
            <div className="text-xs font-semibold">Imagem (EN)
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], "logo_image_en")} className="text-xs" data-testid="hl-logo-en" />
                {c.logo_image_en && <img src={`${backendUrl}/api/files/${c.logo_image_en}`} alt="" className="h-9 rounded border bg-[#0B1D3A]" />}
              </div>
            </div>
            <label className={lbl}>Largura (px): <b>{c.logo_width}</b><input type="range" min="160" max="900" value={c.logo_width} onChange={(e) => setHL("logo_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Efeito especial<select value={c.logo_effect} onChange={(e) => setHL("logo_effect", e.target.value)} className={inp}>{FX.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Moldagem<select value={c.logo_mold} onChange={(e) => setHL("logo_mold", e.target.value)} className={inp} data-testid="hl-logo-mold">{MOLD_OPTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Intensidade da moldagem: <b>{c.logo_mold_intensity}%</b><input type="range" min="0" max="100" value={c.logo_mold_intensity} onChange={(e) => setHL("logo_mold_intensity", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-logo-mold-intensity" disabled={c.logo_mold === "none"} /></label>
            <label className={`${lbl} col-span-2`}>Curvatura do arco (← baixo · cima →): <b>{c.logo_arc_curve}</b><input type="range" min="-100" max="100" value={c.logo_arc_curve} onChange={(e) => setHL("logo_arc_curve", parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" data-testid="hl-logo-arc" /><span className="text-[10px] text-[#0B1D3A]/45 font-normal">0 = reto · positivo = arco para cima · negativo = arco para baixo</span></label>
            <label className={lbl}>Animação de entrada<select value={c.logo_anim} onChange={(e) => setHL("logo_anim", e.target.value)} className={inp}>{ANIMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Atraso (s): <b>{c.logo_delay}</b><input type="range" min="0" max="3" step="0.1" value={c.logo_delay} onChange={(e) => setHL("logo_delay", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Duração (s): <b>{c.logo_duration}</b><input type="range" min="0.2" max="3" step="0.1" value={c.logo_duration} onChange={(e) => setHL("logo_duration", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
          </div>
          <div className="grid grid-cols-2 gap-3 pt-1 border-t border-[#0B1D3A]/10 mt-1">
            <label className={lbl}>Posição horizontal: <b>{c.logo_offset_x}px</b><input type="range" min="-400" max="400" value={c.logo_offset_x} onChange={(e) => setHL("logo_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-logo-x" /></label>
            <label className={lbl}>Posição vertical: <b>{c.logo_offset_y}px</b><input type="range" min="-300" max="300" value={c.logo_offset_y} onChange={(e) => setHL("logo_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-logo-y" /></label>
          </div>
          <div className="rounded-lg bg-white border border-[#0B1D3A]/10 p-3 space-y-3 mt-1">
            <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={!!c.logo_glow_enabled} onChange={(e) => setHL("logo_glow_enabled", e.target.checked)} data-testid="hl-glow-enabled" /> Sombra / halo por trás do logótipo</label>
            <div className="grid grid-cols-2 gap-3">
              <label className={lbl}>Cor<ColorField value={c.logo_glow_color} onChange={(e) => setHL("logo_glow_color", e.target.value)} className={cf} /></label>
              <label className={lbl}>Intensidade: <b>{Math.round((c.logo_glow_opacity ?? 0) * 100)}%</b><input type="range" min="0" max="1" step="0.05" value={c.logo_glow_opacity} onChange={(e) => setHL("logo_glow_opacity", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" data-testid="hl-glow-opacity" /></label>
              <label className={lbl}>Desfoque: <b>{c.logo_glow_blur}px</b><input type="range" min="0" max="60" value={c.logo_glow_blur} onChange={(e) => setHL("logo_glow_blur", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-glow-blur" /></label>
            </div>
            <p className="text-[10px] text-[#0B1D3A]/45">Dica: cor escura para destacar em fundos claros, ou cor clara/branca para um efeito de brilho em fundos escuros.</p>
          </div>
          <div className="rounded-lg bg-white border border-[#0B1D3A]/10 p-3 space-y-3 mt-1">
            <p className="text-xs font-bold text-[#0B1D3A]/70">Efeito de cor animado (sobre o logótipo)</p>
            <div className="grid grid-cols-2 gap-3">
              <label className={lbl}>Efeito<select value={c.logo_fx_theme} onChange={(e) => setHL("logo_fx_theme", e.target.value)} className={inp} data-testid="hl-fx-theme">{EFFECT_OPTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
              <label className={lbl}>Intensidade da cor: <b>{c.logo_fx_opacity}%</b><input type="range" min="0" max="100" value={c.logo_fx_opacity} onChange={(e) => setHL("logo_fx_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-fx-opacity" disabled={c.logo_fx_theme === "none"} /></label>
            </div>
            <div className="flex flex-wrap gap-4">
              <label className="text-xs font-semibold flex items-center gap-2"><input type="checkbox" checked={c.logo_fx_paint !== false} onChange={(e) => setHL("logo_fx_paint", e.target.checked)} data-testid="hl-fx-paint" /> Cor nas letras</label>
              <label className="text-xs font-semibold flex items-center gap-2"><input type="checkbox" checked={c.logo_fx_aura !== false} onChange={(e) => setHL("logo_fx_aura", e.target.checked)} data-testid="hl-fx-aura" /> Aura/brilho animado</label>
            </div>
          </div>
        </div>

        {/* ===== ESTRELA ===== */}
        <div className="rounded-lg bg-[#FFF8E6] border border-[#0B1D3A]/10 p-3 space-y-3">
          <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={c.star_enabled === true} onChange={(e) => setHL("star_enabled", e.target.checked)} data-testid="hl-star-enabled" /> Estrela decorativa (independente)</label>
          <div>
            <p className="text-[10px] font-bold text-[#0B1D3A]/55 mb-1">Posição rápida</p>
            <div className="flex flex-wrap gap-1.5">
              {[
                ["Topo", 0, -20], ["Topo esquerdo", -380, -10], ["Topo direito", 380, -10],
                ["Sobre o texto", 0, 90], ["Esquerda", -470, 90], ["Direita", 470, 90],
              ].map(([label, x, y]) => (
                <button key={label} type="button" onClick={() => { setHL("star_offset_x", x); setHL("star_offset_y", y); }}
                  data-testid={`hl-star-preset-${label}`}
                  className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-[#0B1D3A]/8 hover:bg-[#F59E0B] hover:text-white transition-colors">{label}</button>
              ))}
            </div>
          </div>
          <div className="text-xs font-semibold">Imagem da estrela
            <div className="flex items-center gap-2 mt-1">
              <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], "star_image")} className="text-xs" data-testid="hl-star-img" />
              {c.star_image && <img src={`${backendUrl}/api/files/${c.star_image}`} alt="" className="h-9 rounded border bg-[#0B1D3A]" />}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <label className={lbl}>Tamanho: <b>{c.star_width}px</b><input type="range" min="40" max="360" value={c.star_width} onChange={(e) => setHL("star_width", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" data-testid="hl-star-w" /></label>
            <label className={lbl}>Inclinação: <b>{c.star_tilt}°</b><input type="range" min="-45" max="45" value={c.star_tilt} onChange={(e) => setHL("star_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" /></label>
            <label className={lbl}>Posição horizontal: <b>{c.star_offset_x}px</b><input type="range" min="-500" max="500" value={c.star_offset_x} onChange={(e) => setHL("star_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" data-testid="hl-star-x" /></label>
            <label className={lbl}>Posição vertical: <b>{c.star_offset_y}px</b><input type="range" min="-400" max="400" value={c.star_offset_y} onChange={(e) => setHL("star_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" data-testid="hl-star-y" /></label>
            <label className={lbl}>Efeito especial<select value={c.star_effect} onChange={(e) => setHL("star_effect", e.target.value)} className={inp}>{FX.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Animação de entrada<select value={c.star_anim} onChange={(e) => setHL("star_anim", e.target.value)} className={inp}>{ANIMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Atraso (s): <b>{c.star_delay}</b><input type="range" min="0" max="3" step="0.1" value={c.star_delay} onChange={(e) => setHL("star_delay", parseFloat(e.target.value))} className="w-full accent-[#F59E0B]" /></label>
            <label className={lbl}>Duração (s): <b>{c.star_duration}</b><input type="range" min="0.2" max="3" step="0.1" value={c.star_duration} onChange={(e) => setHL("star_duration", parseFloat(e.target.value))} className="w-full accent-[#F59E0B]" /></label>
          </div>
          <p className="text-[10px] text-[#0B1D3A]/45">A posição da estrela é relativa ao centro da zona do logótipo.</p>
        </div>

        {/* ===== BADGE ===== */}
        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-3">
          <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={c.badge_enabled !== false} onChange={(e) => setHL("badge_enabled", e.target.checked)} data-testid="hl-badge-enabled" /> Mostrar badge / etiqueta</label>
          <div className="grid grid-cols-2 gap-3">
            <label className={lbl}>Texto (PT)<input value={c.badge_pt || ""} onChange={(e) => setHL("badge_pt", e.target.value)} className={inp} data-testid="hl-badge-pt" /></label>
            <label className={lbl}>Texto (EN)<input value={c.badge_en || ""} onChange={(e) => setHL("badge_en", e.target.value)} className={inp} /></label>
            <label className={lbl}>Cor de fundo<ColorField value={c.badge_bg} onChange={(e) => setHL("badge_bg", e.target.value)} className={cf} /></label>
            <label className={lbl}>Cor do texto<ColorField value={c.badge_color} onChange={(e) => setHL("badge_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Fonte<select value={c.badge_font} onChange={(e) => setHL("badge_font", e.target.value)} className={inp}>{FONTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Tamanho: <b>{c.badge_size}px</b><input type="range" min="10" max="44" value={c.badge_size} onChange={(e) => setHL("badge_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Cantos: <b>{c.badge_radius}px</b><input type="range" min="0" max="999" value={c.badge_radius} onChange={(e) => setHL("badge_radius", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Inclinação: <b>{c.badge_tilt}°</b><input type="range" min="-15" max="15" value={c.badge_tilt} onChange={(e) => setHL("badge_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Contorno: <b>{c.badge_border_width}px</b><input type="range" min="0" max="6" value={c.badge_border_width} onChange={(e) => setHL("badge_border_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Cor do contorno<ColorField value={c.badge_border_color} onChange={(e) => setHL("badge_border_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Efeito especial<select value={c.badge_effect} onChange={(e) => setHL("badge_effect", e.target.value)} className={inp}>{FX.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Animação de entrada<select value={c.badge_anim} onChange={(e) => setHL("badge_anim", e.target.value)} className={inp}>{ANIMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Atraso (s): <b>{c.badge_delay}</b><input type="range" min="0" max="3" step="0.1" value={c.badge_delay} onChange={(e) => setHL("badge_delay", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Duração (s): <b>{c.badge_duration}</b><input type="range" min="0.2" max="3" step="0.1" value={c.badge_duration} onChange={(e) => setHL("badge_duration", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Posição horizontal: <b>{c.badge_offset_x}px</b><input type="range" min="-400" max="400" value={c.badge_offset_x} onChange={(e) => setHL("badge_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-badge-x" /></label>
            <label className={lbl}>Posição vertical: <b>{c.badge_offset_y}px</b><input type="range" min="-300" max="300" value={c.badge_offset_y} onChange={(e) => setHL("badge_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-badge-y" /></label>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
            <div className="text-xs font-semibold">Em alternativa, imagem de badge (PT)
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], "badge_image")} className="text-xs" />
                {c.badge_image && <img src={`${backendUrl}/api/files/${c.badge_image}`} alt="" className="h-8 rounded border" />}
              </div>
            </div>
            <div className="text-xs font-semibold">Imagem de badge (EN)
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], "badge_image_en")} className="text-xs" />
                {c.badge_image_en && <img src={`${backendUrl}/api/files/${c.badge_image_en}`} alt="" className="h-8 rounded border" />}
              </div>
            </div>
          </div>
          {(c.badge_image || c.badge_image_en) && <p className="text-[10px] text-[#0B1D3A]/45">Se houver imagem de badge, esta substitui o texto.</p>}
        </div>
      </div>
    </div>
  );
}
