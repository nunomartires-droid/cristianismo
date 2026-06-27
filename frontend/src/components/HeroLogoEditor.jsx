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
  const EN = plang === "en";
  const base = { ...HERO_LOGO_DEFAULTS, ...hl };
  // Effective values for the language being edited (EN overrides live in hl.en).
  const c = EN ? { ...base, ...(hl.en || {}) } : base;

  // Per-language read/write (geometry / style / effects / animation / visibility).
  const val = (k) => c[k];
  const put = (k, v) => {
    if (EN) setHL("en", { ...(hl.en || {}), [k]: v });
    else setHL(k, v);
  };
  const putMany = (obj) => {
    if (EN) setHL("en", { ...(hl.en || {}), ...obj });
    else Object.entries(obj).forEach(([k, v]) => setHL(k, v));
  };

  // Dedicated per-language asset/text keys (these already existed per language).
  const logoImgKey = EN ? "logo_image_en" : "logo_image";
  const badgeTxtKey = EN ? "badge_en" : "badge_pt";
  const badgeImgKey = EN ? "badge_image_en" : "badge_image";
  const starImgKey = EN ? "star_image_en" : "star_image";

  return (
    <div className="space-y-3" data-testid="hero-logo-editor">
      <div className="rounded-2xl bg-[#0B1D3A] p-8 border border-[#0B1D3A]/10 flex justify-center overflow-hidden">
        <HeroLogo config={{ ...HERO_LOGO_DEFAULTS, ...hl, enabled: true }} lang={plang} backendUrl={backendUrl} preview />
      </div>
      <div className="flex flex-col items-center gap-1.5">
        <div className="flex justify-center gap-1">
          {["pt", "en"].map((l) => (
            <button key={l} type="button" onClick={() => setPlang(l)} data-testid={`hl-lang-${l}`}
              className={`px-4 py-1.5 rounded-full text-xs font-bold uppercase ${plang === l ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/10 text-[#0B1D3A]/60"}`}>{l === "pt" ? "🇵🇹 Português" : "🇬🇧 English"}</button>
          ))}
        </div>
        <p className="text-[11px] text-[#0B1D3A]/55 text-center max-w-md">
          Estás a editar <b>{EN ? "ENGLISH" : "PORTUGUÊS"}</b>. As definições de PT e EN são <b>independentes</b> — o que alterares aqui aplica-se apenas a este idioma.
        </p>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
        <label className="text-sm flex items-center gap-2 font-semibold"><input type="checkbox" checked={!!hl.enabled} onChange={(e) => setHL("enabled", e.target.checked)} data-testid="hl-enabled" /> Mostrar este conjunto (logótipo + badge + estrela) na zona central <span className="text-[10px] font-normal text-[#0B1D3A]/45">(aplica-se aos dois idiomas)</span></label>

        {/* ===== LOGOTIPO ===== */}
        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-3">
          <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={val("logo_visible") !== false} onChange={(e) => put("logo_visible", e.target.checked)} data-testid="hl-logo-visible" /> Mostrar logótipo ({EN ? "EN" : "PT"})</label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="text-xs font-semibold md:col-span-2">Imagem do logótipo ({EN ? "EN" : "PT"})
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], logoImgKey)} className="text-xs" data-testid={EN ? "hl-logo-en" : "hl-logo-pt"} />
                {base[logoImgKey] && <img src={`${backendUrl}/api/files/${base[logoImgKey]}`} alt="" className="h-9 rounded border bg-[#0B1D3A]" />}
                {base[logoImgKey] && <button type="button" onClick={() => setHL(logoImgKey, "")} className="text-[10px] px-2 py-1 rounded bg-red-50 text-red-600">Remover</button>}
              </div>
            </div>
            <label className={lbl}>Largura (px): <b>{val("logo_width")}</b><input type="range" min="160" max="900" value={val("logo_width")} onChange={(e) => put("logo_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-logo-width" /></label>
            <label className={lbl}>Efeito especial<select value={val("logo_effect")} onChange={(e) => put("logo_effect", e.target.value)} className={inp}>{FX.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Moldagem<select value={val("logo_mold")} onChange={(e) => put("logo_mold", e.target.value)} className={inp} data-testid="hl-logo-mold">{MOLD_OPTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Intensidade da moldagem: <b>{val("logo_mold_intensity")}%</b><input type="range" min="0" max="100" value={val("logo_mold_intensity")} onChange={(e) => put("logo_mold_intensity", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-logo-mold-intensity" disabled={val("logo_mold") === "none"} /></label>
            <label className={`${lbl} col-span-2`}>Curvatura do arco (← baixo · cima →): <b>{val("logo_arc_curve")}</b><input type="range" min="-100" max="100" value={val("logo_arc_curve")} onChange={(e) => put("logo_arc_curve", parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" data-testid="hl-logo-arc" /><span className="text-[10px] text-[#0B1D3A]/45 font-normal">0 = reto · positivo = arco para cima · negativo = arco para baixo</span></label>
            <label className={lbl}>Animação de entrada<select value={val("logo_anim")} onChange={(e) => put("logo_anim", e.target.value)} className={inp}>{ANIMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Atraso (s): <b>{val("logo_delay")}</b><input type="range" min="0" max="3" step="0.1" value={val("logo_delay")} onChange={(e) => put("logo_delay", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Duração (s): <b>{val("logo_duration")}</b><input type="range" min="0.2" max="3" step="0.1" value={val("logo_duration")} onChange={(e) => put("logo_duration", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
          </div>
          <div className="grid grid-cols-2 gap-3 pt-1 border-t border-[#0B1D3A]/10 mt-1">
            <label className={lbl}>Posição horizontal: <b>{val("logo_offset_x")}px</b><input type="range" min="-400" max="400" value={val("logo_offset_x")} onChange={(e) => put("logo_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-logo-x" /></label>
            <label className={lbl}>Posição vertical: <b>{val("logo_offset_y")}px</b><input type="range" min="-300" max="300" value={val("logo_offset_y")} onChange={(e) => put("logo_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-logo-y" /></label>
          </div>
          <div className="rounded-lg bg-white border border-[#0B1D3A]/10 p-3 space-y-3 mt-1">
            <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={!!val("logo_glow_enabled")} onChange={(e) => put("logo_glow_enabled", e.target.checked)} data-testid="hl-glow-enabled" /> Sombra / halo por trás do logótipo</label>
            <div className="grid grid-cols-2 gap-3">
              <label className={lbl}>Cor<ColorField value={val("logo_glow_color")} onChange={(e) => put("logo_glow_color", e.target.value)} className={cf} /></label>
              <label className={lbl}>Intensidade: <b>{Math.round((val("logo_glow_opacity") ?? 0) * 100)}%</b><input type="range" min="0" max="1" step="0.05" value={val("logo_glow_opacity")} onChange={(e) => put("logo_glow_opacity", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" data-testid="hl-glow-opacity" /></label>
              <label className={lbl}>Desfoque: <b>{val("logo_glow_blur")}px</b><input type="range" min="0" max="60" value={val("logo_glow_blur")} onChange={(e) => put("logo_glow_blur", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-glow-blur" /></label>
            </div>
            <p className="text-[10px] text-[#0B1D3A]/45">Dica: cor escura para destacar em fundos claros, ou cor clara/branca para um efeito de brilho em fundos escuros.</p>
          </div>
          <div className="rounded-lg bg-white border border-[#0B1D3A]/10 p-3 space-y-3 mt-1">
            <p className="text-xs font-bold text-[#0B1D3A]/70">Efeito de cor animado (sobre o logótipo)</p>
            <div className="grid grid-cols-2 gap-3">
              <label className={lbl}>Efeito<select value={val("logo_fx_theme")} onChange={(e) => put("logo_fx_theme", e.target.value)} className={inp} data-testid="hl-fx-theme">{EFFECT_OPTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
              <label className={lbl}>Intensidade da cor: <b>{val("logo_fx_opacity")}%</b><input type="range" min="0" max="100" value={val("logo_fx_opacity")} onChange={(e) => put("logo_fx_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-fx-opacity" disabled={val("logo_fx_theme") === "none"} /></label>
            </div>
            <div className="flex flex-wrap gap-4">
              <label className="text-xs font-semibold flex items-center gap-2"><input type="checkbox" checked={val("logo_fx_paint") !== false} onChange={(e) => put("logo_fx_paint", e.target.checked)} data-testid="hl-fx-paint" /> Cor nas letras</label>
              <label className="text-xs font-semibold flex items-center gap-2"><input type="checkbox" checked={val("logo_fx_aura") !== false} onChange={(e) => put("logo_fx_aura", e.target.checked)} data-testid="hl-fx-aura" /> Aura/brilho animado</label>
            </div>
          </div>
        </div>

        {/* ===== ESTRELA ===== */}
        <div className="rounded-lg bg-[#FFF8E6] border border-[#0B1D3A]/10 p-3 space-y-3">
          <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={val("star_enabled") === true} onChange={(e) => put("star_enabled", e.target.checked)} data-testid="hl-star-enabled" /> Estrela decorativa (independente · {EN ? "EN" : "PT"})</label>
          <div>
            <p className="text-[10px] font-bold text-[#0B1D3A]/55 mb-1">Posição rápida</p>
            <div className="flex flex-wrap gap-1.5">
              {[
                ["Topo", 0, -20], ["Topo esquerdo", -380, -10], ["Topo direito", 380, -10],
                ["Sobre o texto", 0, 90], ["Esquerda", -470, 90], ["Direita", 470, 90],
              ].map(([label, x, y]) => (
                <button key={label} type="button" onClick={() => putMany({ star_offset_x: x, star_offset_y: y })}
                  data-testid={`hl-star-preset-${label}`}
                  className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-[#0B1D3A]/8 hover:bg-[#F59E0B] hover:text-white transition-colors">{label}</button>
              ))}
            </div>
          </div>
          <div className="text-xs font-semibold">Imagem da estrela ({EN ? "EN" : "PT"})
            <div className="flex items-center gap-2 mt-1">
              <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], starImgKey)} className="text-xs" data-testid="hl-star-img" />
              {base[starImgKey] && <img src={`${backendUrl}/api/files/${base[starImgKey]}`} alt="" className="h-9 rounded border bg-[#0B1D3A]" />}
              {base[starImgKey] && <button type="button" onClick={() => setHL(starImgKey, "")} className="text-[10px] px-2 py-1 rounded bg-red-50 text-red-600">Remover</button>}
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <label className={lbl}>Tamanho: <b>{val("star_width")}px</b><input type="range" min="40" max="360" value={val("star_width")} onChange={(e) => put("star_width", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" data-testid="hl-star-w" /></label>
            <label className={lbl}>Inclinação: <b>{val("star_tilt")}°</b><input type="range" min="-45" max="45" value={val("star_tilt")} onChange={(e) => put("star_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" /></label>
            <label className={lbl}>Posição horizontal: <b>{val("star_offset_x")}px</b><input type="range" min="-500" max="500" value={val("star_offset_x")} onChange={(e) => put("star_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" data-testid="hl-star-x" /></label>
            <label className={lbl}>Posição vertical: <b>{val("star_offset_y")}px</b><input type="range" min="-400" max="400" value={val("star_offset_y")} onChange={(e) => put("star_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#F59E0B]" data-testid="hl-star-y" /></label>
            <label className={lbl}>Efeito especial<select value={val("star_effect")} onChange={(e) => put("star_effect", e.target.value)} className={inp}>{FX.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Animação de entrada<select value={val("star_anim")} onChange={(e) => put("star_anim", e.target.value)} className={inp}>{ANIMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Atraso (s): <b>{val("star_delay")}</b><input type="range" min="0" max="3" step="0.1" value={val("star_delay")} onChange={(e) => put("star_delay", parseFloat(e.target.value))} className="w-full accent-[#F59E0B]" /></label>
            <label className={lbl}>Duração (s): <b>{val("star_duration")}</b><input type="range" min="0.2" max="3" step="0.1" value={val("star_duration")} onChange={(e) => put("star_duration", parseFloat(e.target.value))} className="w-full accent-[#F59E0B]" /></label>
          </div>
          <p className="text-[10px] text-[#0B1D3A]/45">A posição da estrela é relativa ao centro da zona do logótipo.</p>
        </div>

        {/* ===== BADGE ===== */}
        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-3">
          <label className="text-xs font-bold text-[#0B1D3A]/70 flex items-center gap-2"><input type="checkbox" checked={val("badge_enabled") !== false} onChange={(e) => put("badge_enabled", e.target.checked)} data-testid="hl-badge-enabled" /> Mostrar badge / etiqueta ({EN ? "EN" : "PT"})</label>
          <div className="grid grid-cols-2 gap-3">
            <label className={`${lbl} col-span-2`}>Texto ({EN ? "EN" : "PT"})<input value={base[badgeTxtKey] || ""} onChange={(e) => setHL(badgeTxtKey, e.target.value)} className={inp} data-testid={EN ? "hl-badge-en" : "hl-badge-pt"} /></label>
            <label className={lbl}>Cor de fundo<ColorField value={val("badge_bg")} onChange={(e) => put("badge_bg", e.target.value)} className={cf} /></label>
            <label className={lbl}>Cor do texto<ColorField value={val("badge_color")} onChange={(e) => put("badge_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Fonte<select value={val("badge_font")} onChange={(e) => put("badge_font", e.target.value)} className={inp}>{FONTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Tamanho: <b>{val("badge_size")}px</b><input type="range" min="10" max="44" value={val("badge_size")} onChange={(e) => put("badge_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-badge-size" /></label>
            <label className={lbl}>Cantos: <b>{val("badge_radius")}px</b><input type="range" min="0" max="999" value={val("badge_radius")} onChange={(e) => put("badge_radius", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Inclinação: <b>{val("badge_tilt")}°</b><input type="range" min="-15" max="15" value={val("badge_tilt")} onChange={(e) => put("badge_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Contorno: <b>{val("badge_border_width")}px</b><input type="range" min="0" max="6" value={val("badge_border_width")} onChange={(e) => put("badge_border_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Cor do contorno<ColorField value={val("badge_border_color")} onChange={(e) => put("badge_border_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Efeito especial<select value={val("badge_effect")} onChange={(e) => put("badge_effect", e.target.value)} className={inp}>{FX.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Animação de entrada<select value={val("badge_anim")} onChange={(e) => put("badge_anim", e.target.value)} className={inp}>{ANIMS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Atraso (s): <b>{val("badge_delay")}</b><input type="range" min="0" max="3" step="0.1" value={val("badge_delay")} onChange={(e) => put("badge_delay", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Duração (s): <b>{val("badge_duration")}</b><input type="range" min="0.2" max="3" step="0.1" value={val("badge_duration")} onChange={(e) => put("badge_duration", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Posição horizontal: <b>{val("badge_offset_x")}px</b><input type="range" min="-400" max="400" value={val("badge_offset_x")} onChange={(e) => put("badge_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-badge-x" /></label>
            <label className={lbl}>Posição vertical: <b>{val("badge_offset_y")}px</b><input type="range" min="-300" max="300" value={val("badge_offset_y")} onChange={(e) => put("badge_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="hl-badge-y" /></label>
          </div>
          <div className="grid grid-cols-1 gap-3 pt-1">
            <div className="text-xs font-semibold">Em alternativa, imagem de badge ({EN ? "EN" : "PT"})
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadHL(e.target.files[0], badgeImgKey)} className="text-xs" />
                {base[badgeImgKey] && <img src={`${backendUrl}/api/files/${base[badgeImgKey]}`} alt="" className="h-8 rounded border" />}
                {base[badgeImgKey] && <button type="button" onClick={() => setHL(badgeImgKey, "")} className="text-[10px] px-2 py-1 rounded bg-red-50 text-red-600">Remover</button>}
              </div>
            </div>
          </div>
          {base[badgeImgKey] && <p className="text-[10px] text-[#0B1D3A]/45">Se houver imagem de badge, esta substitui o texto.</p>}
        </div>
      </div>
    </div>
  );
}
