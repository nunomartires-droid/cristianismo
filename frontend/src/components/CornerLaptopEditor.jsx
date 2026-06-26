import React, { useState } from "react";
import CornerLaptop, { CORNER_LAPTOP_DEFAULTS } from "./CornerLaptop";
import ColorField from "./ColorField";

const FONTS = [
  { v: "nunito", label: "Nunito" }, { v: "fredoka", label: "Fredoka" }, { v: "outfit", label: "Outfit" },
  { v: "manrope", label: "Manrope" }, { v: "baloo", label: "Baloo 2" }, { v: "luckiest", label: "Luckiest Guy" },
  { v: "bangers", label: "Bangers" }, { v: "pacifico", label: "Pacifico" },
];
const TAG_FX = [
  ["none", "Nenhum"], ["float", "Flutuar"], ["pulse", "Pulsar"], ["swing", "Oscilar"], ["glow", "Brilho"], ["shine", "Cintilar"],
];
const VIEWS = [
  ["real3d", "Realista 3D (como anexo)"],
  ["flat", "Normal"], ["persp_left", "Perspetiva esquerda"], ["persp_right", "Perspetiva direita"],
  ["persp_left_strong", "Perspetiva forte esq."], ["persp_right_strong", "Perspetiva forte dir."],
  ["tilt_up", "Inclinado p/ trás"], ["tilt_down", "Inclinado p/ frente"], ["iso", "Isométrica esq."],
  ["iso_right", "Isométrica dir."], ["corner_tl", "3D canto sup. esq."], ["corner_tr", "3D canto sup. dir."],
  ["corner_bl", "3D canto inf. esq."], ["corner_br", "3D canto inf. dir."], ["book_left", "Livro esq."],
  ["book_right", "Livro dir."], ["float", "Flutuante"],
];

const inp = "w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 text-sm";
const cf = "w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15";
const lbl = "text-xs font-semibold";

const COLOR_THEMES = [
  { name: "Original", dot: "#C2C6CE", vals: { lid_color: "#C2C6CE", bezel_color: "#14171F", base_color: "#AFB3BC", glow_color: "#FFD93D", screen_bg1: "#1E3A8A", screen_bg2: "#3B82F6", tag_bg: "#1B8A3A", tag_color: "#FFFFFF", tag_border_color: "#FFFFFF", tag_border_width: 0 } },
  { name: "Azul", dot: "#0EA5E9", vals: { lid_color: "#0EA5E9", bezel_color: "#0B1D3A", base_color: "#0B1D3A", glow_color: "#0EA5E9", screen_bg1: "#0EA5E9", screen_bg2: "#6366F1", tag_bg: "#F97316", tag_color: "#FFFFFF", tag_border_color: "#FFFFFF", tag_border_width: 2 } },
  { name: "Roxo", dot: "#7C3AED", vals: { lid_color: "#7C3AED", bezel_color: "#0B1D3A", base_color: "#4C1D95", glow_color: "#7C3AED", screen_bg1: "#7C3AED", screen_bg2: "#DB2777", tag_bg: "#FFD93D", tag_color: "#0B1D3A", tag_border_color: "#FFFFFF", tag_border_width: 2 } },
  { name: "Coral", dot: "#FF6B6B", vals: { lid_color: "#FF6B6B", bezel_color: "#0B1D3A", base_color: "#C92A2A", glow_color: "#FF6B6B", screen_bg1: "#FF6B6B", screen_bg2: "#F472B6", tag_bg: "#10B981", tag_color: "#FFFFFF", tag_border_color: "#FFFFFF", tag_border_width: 2 } },
  { name: "Verde", dot: "#10B981", vals: { lid_color: "#10B981", bezel_color: "#0B1D3A", base_color: "#065F46", glow_color: "#10B981", screen_bg1: "#10B981", screen_bg2: "#0EA5E9", tag_bg: "#F97316", tag_color: "#FFFFFF", tag_border_color: "#FFFFFF", tag_border_width: 2 } },
  { name: "Amarelo", dot: "#FFD93D", vals: { lid_color: "#FFD93D", bezel_color: "#0B1D3A", base_color: "#B8860B", glow_color: "#FFD93D", screen_bg1: "#FFD93D", screen_bg2: "#F97316", tag_bg: "#7C3AED", tag_color: "#FFFFFF", tag_border_color: "#FFFFFF", tag_border_width: 2 } },
];

export default function CornerLaptopEditor({ cl, setCL, uploadCL, backendUrl }) {
  const [previewLang, setPreviewLang] = useState("pt");
  const c = { ...CORNER_LAPTOP_DEFAULTS, ...cl };
  const merged = { ...c, enabled: true };

  return (
    <div className="space-y-3" data-testid="corner-laptop-editor">
      <div className="rounded-2xl bg-[#e9ebf2] p-8 border border-[#0B1D3A]/10 flex justify-center overflow-hidden" data-testid="corner-laptop-preview">
        <CornerLaptop config={{ ...merged, width: Math.min(merged.width, 300) }} lang={previewLang} backendUrl={backendUrl} preview />
      </div>
      <div className="flex justify-center gap-1">
        {["pt", "en"].map((l) => (
          <button key={l} type="button" onClick={() => setPreviewLang(l)}
            className={`px-3 py-1 rounded-full text-xs font-bold uppercase ${previewLang === l ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/10 text-[#0B1D3A]/60"}`}>{l}</button>
        ))}
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
        <div className="flex flex-wrap items-center gap-5">
          <label className="text-sm flex items-center gap-2 font-semibold"><input type="checkbox" checked={!!cl.enabled} onChange={(e) => setCL("enabled", e.target.checked)} data-testid="cl-enabled" /> Mostrar portátil no canto inferior direito</label>
          <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={c.hide_mobile !== false} onChange={(e) => setCL("hide_mobile", e.target.checked)} data-testid="cl-hide-mobile" /> Esconder no telemóvel</label>
          <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={c.float_anim !== false} onChange={(e) => setCL("float_anim", e.target.checked)} /> Animação flutuante</label>
          <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={!!c.glow} onChange={(e) => setCL("glow", e.target.checked)} /> Brilho à volta</label>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <label className={lbl}>Largura do ecrã (px)<input type="number" min="140" max="600" value={c.width} onChange={(e) => setCL("width", parseInt(e.target.value, 10) || 320)} className={inp} data-testid="cl-width" /></label>
          <label className={lbl}>Deslocar horizontal (px) — + direita / − esquerda<input type="number" value={c.offset_x} onChange={(e) => setCL("offset_x", parseInt(e.target.value, 10) || 0)} className={inp} data-testid="cl-offset-x" /></label>
          <label className={lbl}>Espaço acima / aos botões (px)<input type="number" min="0" value={c.offset_y} onChange={(e) => setCL("offset_y", parseInt(e.target.value, 10) || 0)} className={inp} /></label>
          <label className={lbl}>Camada (z-index)<input type="number" min="0" value={c.z_index} onChange={(e) => setCL("z_index", parseInt(e.target.value, 10) || 0)} className={inp} /></label>
          <label className={lbl}>Sombra
            <select value={c.shadow} onChange={(e) => setCL("shadow", e.target.value)} className={inp}>
              <option value="none">Nenhuma</option><option value="soft">Suave</option><option value="medium">Média</option><option value="strong">Forte</option>
            </select>
          </label>
          <label className={lbl}>Vista / perspetiva
            <select value={c.card_view || "flat"} onChange={(e) => setCL("card_view", e.target.value)} className={inp} data-testid="cl-card-view">
              {VIEWS.map(([val, l]) => <option key={val} value={val}>{l}</option>)}
            </select>
          </label>
          {c.glow && <label className={lbl}>Cor do brilho<ColorField value={c.glow_color} onChange={(e) => setCL("glow_color", e.target.value)} className={cf} /></label>}
          <label className={`${lbl} md:col-span-2`}>Link ao clicar (URL ou /pagina)<input value={c.link || ""} onChange={(e) => setCL("link", e.target.value)} placeholder="https://... ou /train" className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="cl-link" /></label>
        </div>

        <label className="text-sm flex items-center gap-2 font-semibold rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 px-3 py-2">
          <input type="checkbox" checked={c.screen_popup_enabled !== false} onChange={(e) => setCL("screen_popup_enabled", e.target.checked)} data-testid="cl-popup-enabled" />
          Abrir vídeo em popup ao clicar (formato grande)
          <span className="text-[11px] font-normal text-[#0B1D3A]/50">— quando há vídeo/YouTube no ecrã. Tem prioridade sobre o link.</span>
        </label>

        {c.card_view === "real3d" && (
          <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 grid grid-cols-2 md:grid-cols-3 gap-3" data-testid="cl-3d-controls">
            <label className={lbl}>Rodar horizontal (Y): <b>{c.scene_ry}°</b><input type="range" min="-45" max="45" value={c.scene_ry} onChange={(e) => setCL("scene_ry", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Rodar vertical (X): <b>{c.scene_rx}°</b><input type="range" min="-25" max="25" value={c.scene_rx} onChange={(e) => setCL("scene_rx", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Rodar plano (Z): <b>{c.scene_rz}°</b><input type="range" min="-20" max="20" value={c.scene_rz} onChange={(e) => setCL("scene_rz", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Inclinação do teclado: <b>{c.base_tilt}°</b><input type="range" min="30" max="85" value={c.base_tilt} onChange={(e) => setCL("base_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Reclinação do ecrã: <b>{c.screen_lean}°</b><input type="range" min="-10" max="30" value={c.screen_lean} onChange={(e) => setCL("screen_lean", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Profundidade (perspetiva): <b>{c.persp}px</b><input type="range" min="700" max="2600" step="50" value={c.persp} onChange={(e) => setCL("persp", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          </div>
        )}


        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-3">
          <p className="text-xs font-bold text-[#0B1D3A]/70">Estrutura (CSS)</p>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-[11px] font-bold text-[#0B1D3A]/55">Tema de cor (1 clique):</span>
            {COLOR_THEMES.map((t) => (
              <button key={t.name} type="button" data-testid={`cl-theme-${t.name}`}
                onClick={() => Object.entries(t.vals).forEach(([k, v]) => setCL(k, v))}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-[#0B1D3A]/8 hover:bg-[#0B1D3A] hover:text-white transition-colors">
                <span className="inline-block w-3 h-3 rounded-full border border-white/60" style={{ background: t.dot }} />{t.name}
              </button>
            ))}
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <label className={lbl}>Corpo / aro<ColorField value={c.lid_color} onChange={(e) => setCL("lid_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Moldura do ecrã<ColorField value={c.bezel_color} onChange={(e) => setCL("bezel_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Base / teclado<ColorField value={c.base_color} onChange={(e) => setCL("base_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Espessura moldura: <b>{c.bezel_width}px</b><input type="range" min="0" max="24" value={c.bezel_width} onChange={(e) => setCL("bezel_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            <label className={lbl}>Cantos do ecrã: <b>{c.screen_radius}px</b><input type="range" min="0" max="20" value={c.screen_radius} onChange={(e) => setCL("screen_radius", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          </div>
        </div>

        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-3">
          <p className="text-xs font-bold text-[#0B1D3A]/70">Conteúdo do ecrã</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="text-xs font-semibold">Imagem (PT)
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadCL(e.target.files[0], "screen_image")} className="text-xs" data-testid="cl-img-pt" />
                {c.screen_image && <img src={`${backendUrl}/api/files/${c.screen_image}`} alt="" className="h-9 w-14 object-cover rounded border" />}
              </div>
            </div>
            <div className="text-xs font-semibold">Imagem (EN) — opcional
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadCL(e.target.files[0], "screen_image_en")} className="text-xs" />
                {c.screen_image_en && <img src={`${backendUrl}/api/files/${c.screen_image_en}`} alt="" className="h-9 w-14 object-cover rounded border" />}
              </div>
            </div>
            <label className={lbl}>Ajuste da imagem
              <select value={c.screen_fit} onChange={(e) => setCL("screen_fit", e.target.value)} className={inp}>
                <option value="cover">Cobrir (preenche)</option><option value="contain">Conter (sem cortar)</option>
              </select>
            </label>
            <div />
            <label className={lbl}>Fundo do ecrã (topo) — sem imagem<ColorField value={c.screen_bg1} onChange={(e) => setCL("screen_bg1", e.target.value)} className={cf} /></label>
            <label className={lbl}>Fundo do ecrã (base) — sem imagem<ColorField value={c.screen_bg2} onChange={(e) => setCL("screen_bg2", e.target.value)} className={cf} /></label>
          </div>

          <div className="rounded-lg bg-white border border-[#0B1D3A]/10 p-3 mt-1 space-y-3">
            <p className="text-[11px] font-bold text-[#0B1D3A]/70">Vídeo no ecrã (ajusta-se automaticamente)</p>
            <p className="text-[10px] text-[#0B1D3A]/45">Prioridade de exibição: <b>YouTube</b> → <b>Vídeo</b> → <b>Imagem</b> → cor de fundo. O vídeo reproduz em loop, sem som.</p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <label className={lbl}>Link YouTube (PT)
                <input value={c.screen_youtube || ""} onChange={(e) => setCL("screen_youtube", e.target.value)} placeholder="https://youtu.be/... ou ID" className={inp} data-testid="cl-yt-pt" />
              </label>
              <label className={lbl}>Link YouTube (EN) — opcional
                <input value={c.screen_youtube_en || ""} onChange={(e) => setCL("screen_youtube_en", e.target.value)} placeholder="https://youtu.be/... ou ID" className={inp} data-testid="cl-yt-en" />
              </label>
              <div className="text-xs font-semibold">Carregar vídeo (PT) — mp4/webm, curto
                <div className="flex items-center gap-2 mt-1">
                  <input type="file" accept="video/mp4,video/webm,video/quicktime,video/*" onChange={(e) => e.target.files?.[0] && uploadCL(e.target.files[0], "screen_video")} className="text-xs" data-testid="cl-video-pt" />
                  {c.screen_video && <span className="text-[10px] text-emerald-600 font-bold">✓ carregado</span>}
                </div>
              </div>
              <div className="text-xs font-semibold">Carregar vídeo (EN) — opcional
                <div className="flex items-center gap-2 mt-1">
                  <input type="file" accept="video/mp4,video/webm,video/quicktime,video/*" onChange={(e) => e.target.files?.[0] && uploadCL(e.target.files[0], "screen_video_en")} className="text-xs" data-testid="cl-video-en" />
                  {c.screen_video_en && <span className="text-[10px] text-emerald-600 font-bold">✓ carregado</span>}
                </div>
              </div>
            </div>
            {(c.screen_youtube || c.screen_video || c.screen_image) && (
              <button type="button" onClick={() => { setCL("screen_youtube", ""); setCL("screen_youtube_en", ""); setCL("screen_video", ""); setCL("screen_video_en", ""); }}
                className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-[#0B1D3A]/8 hover:bg-[#C1121F] hover:text-white transition-colors" data-testid="cl-clear-video">Remover vídeos/links (voltar à imagem)</button>
            )}
          </div>
          <div className="rounded-lg bg-white border border-[#0B1D3A]/10 p-3 mt-1">
            <div className="flex items-center justify-between mb-2">
              <p className="text-[11px] font-bold text-[#0B1D3A]/70">Filtros da imagem do ecrã</p>
              <button type="button" data-testid="cl-screen-reset" onClick={() => { setCL("screen_brightness", 100); setCL("screen_contrast", 100); setCL("screen_saturate", 100); setCL("screen_overlay_opacity", 0); }}
                className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-[#0B1D3A]/8 hover:bg-[#0B1D3A] hover:text-white transition-colors">Repor</button>
            </div>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              <label className={lbl}>Brilho: <b>{c.screen_brightness}%</b><input type="range" min="0" max="200" value={c.screen_brightness} onChange={(e) => setCL("screen_brightness", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="cl-screen-brightness" /></label>
              <label className={lbl}>Contraste: <b>{c.screen_contrast}%</b><input type="range" min="0" max="200" value={c.screen_contrast} onChange={(e) => setCL("screen_contrast", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="cl-screen-contrast" /></label>
              <label className={lbl}>Saturação: <b>{c.screen_saturate}%</b><input type="range" min="0" max="200" value={c.screen_saturate} onChange={(e) => setCL("screen_saturate", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="cl-screen-saturate" /></label>
              <label className={lbl}>Cor sobreposta<ColorField value={c.screen_overlay_color} onChange={(e) => setCL("screen_overlay_color", e.target.value)} className={cf} /></label>
              <label className={lbl}>Opacidade da cor: <b>{c.screen_overlay_opacity}%</b><input type="range" min="0" max="100" value={c.screen_overlay_opacity} onChange={(e) => setCL("screen_overlay_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="cl-screen-overlay-opacity" /></label>
              <label className={lbl}>Modo de mistura
                <select value={c.screen_overlay_blend} onChange={(e) => setCL("screen_overlay_blend", e.target.value)} className={inp} data-testid="cl-screen-blend">
                  <option value="normal">Normal</option><option value="multiply">Multiplicar (escurece)</option><option value="screen">Ecrã (clareia)</option><option value="overlay">Sobrepor</option><option value="soft-light">Luz suave</option><option value="color">Cor (matiz)</option><option value="lighten">Clarear</option><option value="darken">Escurecer</option>
                </select>
              </label>
            </div>
            <p className="text-[10px] text-[#0B1D3A]/45 mt-1">Sobe o "Brilho" para clarear a imagem do ecrã. Usa a "Cor sobreposta" + modo de mistura para dar um tom.</p>
          </div>
        </div>

        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={c.tag_enabled !== false} onChange={(e) => setCL("tag_enabled", e.target.checked)} data-testid="cl-tag-enabled" /> Etiqueta / balão</label>
        <div className="grid grid-cols-2 gap-3">
          <label className={lbl}>Texto (PT)<input value={c.tag_pt || ""} onChange={(e) => setCL("tag_pt", e.target.value)} className={inp} data-testid="cl-tag-pt" /></label>
          <label className={lbl}>Texto (EN)<input value={c.tag_en || ""} onChange={(e) => setCL("tag_en", e.target.value)} className={inp} /></label>
          <label className={lbl}>Cor de fundo<ColorField value={c.tag_bg} onChange={(e) => setCL("tag_bg", e.target.value)} className={cf} /></label>
          <label className={lbl}>Cor do texto<ColorField value={c.tag_color} onChange={(e) => setCL("tag_color", e.target.value)} className={cf} /></label>
          <label className={lbl}>Fonte
            <select value={c.tag_font || "luckiest"} onChange={(e) => setCL("tag_font", e.target.value)} className={inp}>
              {FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className={lbl}>Efeito
            <select value={c.tag_effect || "none"} onChange={(e) => setCL("tag_effect", e.target.value)} className={inp}>
              {TAG_FX.map(([val, l]) => <option key={val} value={val}>{l}</option>)}
            </select>
          </label>
          <label className={lbl}>Tamanho: <b>{c.tag_size}px</b><input type="range" min="11" max="40" value={c.tag_size} onChange={(e) => setCL("tag_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          <label className={lbl}>Cantos: <b>{c.tag_radius}px</b><input type="range" min="0" max="40" value={c.tag_radius} onChange={(e) => setCL("tag_radius", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          <label className={lbl}>Inclinação: <b>{c.tag_tilt}°</b><input type="range" min="-20" max="20" value={c.tag_tilt} onChange={(e) => setCL("tag_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          <label className={lbl}>Posição
            <select value={c.tag_pos} onChange={(e) => setCL("tag_pos", e.target.value)} className={inp} data-testid="cl-tag-pos">
              <option value="top_right">Topo direita</option><option value="top_left">Topo esquerda</option><option value="top_center">Topo centro</option>
            </select>
          </label>
          <label className={lbl}>Espessura do contorno: <b>{c.tag_border_width}px</b><input type="range" min="0" max="6" value={c.tag_border_width} onChange={(e) => setCL("tag_border_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          {(c.tag_border_width || 0) > 0 && <label className={lbl}>Cor do contorno<ColorField value={c.tag_border_color} onChange={(e) => setCL("tag_border_color", e.target.value)} className={cf} /></label>}
          <label className={lbl}>Deslocar X: <b>{c.tag_offset_x}px</b><input type="range" min="-80" max="80" value={c.tag_offset_x} onChange={(e) => setCL("tag_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
          <label className={lbl}>Deslocar Y: <b>{c.tag_offset_y}px</b><input type="range" min="-80" max="80" value={c.tag_offset_y} onChange={(e) => setCL("tag_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
        </div>
      </div>
    </div>
  );
}
