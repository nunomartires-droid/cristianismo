import React, { useEffect, useState } from "react";
import { Image as ImageIcon, Eye, Sparkles as SparkleIcon } from "lucide-react";
import ChristmasBackdrop from "../ChristmasBackdrop";
import ColorField from "../ColorField";
import { EFFECT_OPTIONS } from "../../lib/effectPresets";

function BgDimsInfo({ url }) {
  const [d, setD] = useState(null);
  useEffect(() => {
    if (!url) { setD(null); return; }
    const img = new Image();
    img.onload = () => setD({ w: img.naturalWidth, h: img.naturalHeight });
    img.onerror = () => setD(null);
    img.src = url;
  }, [url]);
  if (!d || !d.w) return null;
  const r = d.w / d.h;
  const commons = [["16:9", 16 / 9], ["4:3", 4 / 3], ["3:2", 3 / 2], ["1:1", 1], ["21:9", 21 / 9], ["9:16", 9 / 16], ["2:3", 2 / 3], ["3:4", 3 / 4]];
  let best = commons[0], bd = Infinity;
  for (const c of commons) { const diff = Math.abs(r - c[1]); if (diff < bd) { bd = diff; best = c; } }
  const ratioLabel = bd < 0.04 ? best[0] : `${r.toFixed(2)}:1`;
  const is169 = Math.abs(r - 16 / 9) < 0.05;
  return (
    <div className={`mt-2 rounded-lg px-3 py-2 text-xs ${is169 ? "bg-[#2D9C5A]/10 text-[#1d6b3d]" : "bg-amber-50 text-amber-800 border border-amber-200"}`} data-testid="bg-dims-info">
      <b>{d.w}×{d.h}px</b> · rácio {ratioLabel}
      {!is169 && <span> — para ecrãs típicos o ideal é <b>16:9</b> (ex.: 1920×1080). Com o modo "Imagem completa à largura" aparece na mesma toda a imagem, sem cortes.</span>}
    </div>
  );
}

export default function AdminBackgroundSection({ form, set, applyBgMode, backendUrl, ptRef, enRef, overlays, setOverlay, addOverlay, removeOverlay, dupOverlay, moveOverlay, uploadOverlay, Toggle, BgUploader }) {
  const bgPreviewUrl = form.background_image_path ? `${backendUrl}/api/files/${form.background_image_path}` : null;
  return (
    <>
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Fundo da Home — Imagem & Efeitos</h2>

      <div className="rounded-2xl border border-[#0B1D3A]/10 overflow-hidden" data-testid="x-bg-live-preview">
        {form.bg_height_mode === "auto" ? (
          <div className="relative isolate">
            {form.background_image_path
              ? <img src={`${backendUrl}/api/files/${form.background_image_path}`} alt="" className="w-full h-auto block" />
              : <div className="h-64" style={{ background: form.background_gradient_custom || "#1a1030" }} />}
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              <span className="px-3 py-1.5 rounded-full bg-white/70 text-[#0B1D3A] font-outfit font-bold text-sm shadow">Imagem completa à largura — sem cortar, sem margens</span>
            </div>
          </div>
        ) : (
        <div className="relative h-64 isolate">
          <ChristmasBackdrop
            bgUrl={(form.background_image_path ? `${backendUrl}/api/files/${form.background_image_path}` : null)}
            gradient={form.background_gradient}
            customGradient={form.background_gradient_custom}
            overlayOpacity={form.background_overlay_opacity}
            overlayColor={form.bg_overlay_color}
            fit={form.bg_fit}
            position={form.bg_position}
            blur={form.bg_blur}
            zoom={form.bg_zoom}
            kenBurns={form.bg_ken_burns}
            parallax={false}
            glass={form.bg_glass}
            blendMode={form.bg_blend_mode}
            fixed={false}
            offsetY={form.bg_offset_y}
            preview={true}
            effect={form.background_effect}
            effectOpacity={form.background_effect_opacity}
            effectBlend={form.background_effect_blend}
            overlays={(form.bg_overlays || []).map((o) => ({
              enabled: o.enabled,
              url: o.image_path ? `${backendUrl}/api/files/${o.image_path}` : "",
              fit: o.fit, position: o.position, blend: o.blend, blur: o.blur, opacity: o.opacity,
              zoom: o.zoom, kenBurns: o.ken_burns, parallax: false, animMode: "static",
            }))}
          />
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <span className="px-3 py-1.5 rounded-full bg-white/70 text-[#0B1D3A] font-outfit font-bold text-sm shadow">Pré-visualização ao vivo</span>
          </div>
        </div>
        )}
        <p className="text-xs text-[#0B1D3A]/50 px-4 py-2 bg-white border-t border-[#0B1D3A]/10">Mostra a imagem (PT) com os efeitos aplicados. A paralaxe e o "fixo" só se notam no site real ao deslizar.</p>
      </div>

      <BgUploader label="Fundo da Home (PT)" field="background_image_path" ref_={ptRef} />
      <BgDimsInfo url={form.background_image_path ? `${backendUrl}/api/files/${form.background_image_path}` : null} />
      <BgUploader label="Home background (EN)" field="background_image_path_en" ref_={enRef} />
      <BgDimsInfo url={form.background_image_path_en ? `${backendUrl}/api/files/${form.background_image_path_en}` : null} />

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5" data-testid="x-bg-effect-section">
        <h3 className="font-outfit font-bold text-[#0B1D3A]/70 mb-1">Efeito de cor animado (sobre a imagem de fundo)</h3>
        <p className="text-xs text-[#0B1D3A]/50 mb-4">Aplica uma camada de gradiente animado por cima da imagem (a imagem continua visível por baixo).</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <label className="text-xs font-semibold">Efeito
            <select value={form.background_effect || "none"} onChange={(e) => set("background_effect", e.target.value)} className="w-full mt-1 px-2 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="x-bg-effect">
              {EFFECT_OPTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
            </select>
          </label>
          <label className="text-xs font-semibold">Intensidade: <b>{form.background_effect_opacity ?? 50}%</b>
            <input type="range" min="0" max="100" value={form.background_effect_opacity ?? 50} onChange={(e) => set("background_effect_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="x-bg-effect-opacity" disabled={(form.background_effect || "none") === "none"} />
          </label>
          <label className="text-xs font-semibold">Modo de mistura
            <select value={form.background_effect_blend || "overlay"} onChange={(e) => set("background_effect_blend", e.target.value)} className="w-full mt-1 px-2 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="x-bg-effect-blend" disabled={(form.background_effect || "none") === "none"}>
              <option value="normal">Normal</option><option value="overlay">Sobrepor</option><option value="soft-light">Luz suave</option><option value="multiply">Multiplicar</option><option value="screen">Ecrã</option><option value="color">Cor (matiz)</option><option value="lighten">Clarear</option><option value="hard-light">Luz forte</option>
            </select>
          </label>
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 grid grid-cols-1 md:grid-cols-2 gap-4">
        <label className="block text-sm">Apresentação do fundo (dimensão e ajuste)
          <select
            value={form.bg_height_mode === "manual" ? "manual" : form.bg_height_mode === "auto" ? "full_image" : form.bg_fit === "height" ? "full_height" : form.bg_fit === "contain" ? "contain" : "fill_screen"}
            onChange={(e) => applyBgMode(e.target.value)}
            className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="bg-present-mode">
            <option value="fill_screen">Preencher o ecrã (corta o excesso)</option>
            <option value="full_image">Imagem completa à largura (sem cortar, sem margens) — recomendado</option>
            <option value="full_height">Altura total da imagem, centrada</option>
            <option value="contain">Imagem inteira com margens (conter)</option>
            <option value="manual">Altura personalizada</option>
          </select>
        </label>
        {bgPreviewUrl && (
          <div className="md:col-span-2">
            <p className="text-xs font-semibold text-[#0B1D3A]/60 mb-2">Pré-visualização dos modos (toca para escolher)</p>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              {[
                { id: "fill_screen", label: "Preencher", fit: "cover" },
                { id: "full_image", label: "Completa (largura)", fit: "contain" },
                { id: "full_height", label: "Altura total", fit: "height" },
                { id: "contain", label: "Imagem inteira", fit: "contain" },
              ].map((m) => {
                const active = m.id === "full_image"
                  ? form.bg_height_mode === "auto"
                  : form.bg_height_mode !== "manual" && form.bg_height_mode !== "auto" && (
                  (m.id === "fill_screen" && form.bg_fit !== "height" && form.bg_fit !== "contain") ||
                  (m.id === "full_height" && form.bg_fit === "height") ||
                  (m.id === "contain" && form.bg_fit === "contain")
                );
                return (
                  <button key={m.id} type="button" onClick={() => applyBgMode(m.id)}
                    className={`rounded-xl overflow-hidden border-2 transition-all ${active ? "border-[#7B2CBF] ring-2 ring-[#7B2CBF]/30" : "border-[#0B1D3A]/10 hover:border-[#7B2CBF]/40"}`}
                    data-testid={`bg-mode-preview-${m.id}`}>
                    <div className="relative w-full h-24 overflow-hidden flex items-center justify-center" style={{ background: "#1a1030" }}>
                      {m.fit === "height" ? (
                        <img src={bgPreviewUrl} alt="" className="h-full w-auto max-w-none" />
                      ) : (
                        <img src={bgPreviewUrl} alt="" className="w-full h-full" style={{ objectFit: m.fit }} />
                      )}
                    </div>
                    <div className={`text-xs font-bold py-1.5 text-center ${active ? "bg-[#7B2CBF] text-white" : "bg-white text-[#0B1D3A]/60"}`}>{m.label}</div>
                  </button>
                );
              })}
            </div>
          </div>
        )}
        {form.bg_height_mode === "manual" && (
          <label className="block text-sm">Valor da altura
            <input value={form.bg_height_value || ""} onChange={(e) => set("bg_height_value", e.target.value)}
              placeholder="ex: 600px ou 80vh"
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="bg-height-value" />
          </label>
        )}
        {form.bg_fit !== "height" && form.bg_fit !== "contain" && (
        <label className="block text-sm">Posicionamento (parte visível da imagem)
          <select value={form.bg_position || "center"} onChange={(e) => set("bg_position", e.target.value)}
            className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="bg-position-select">
            <option value="top">Topo</option>
            <option value="center 25%">Topo-centro (25%)</option>
            <option value="center">Centro</option>
            <option value="center 65%">Centro-baixo (65%)</option>
            <option value="center 80%">Mais abaixo (80%)</option>
            <option value="center 92%">Quase no fundo (92%)</option>
            <option value="bottom">Fundo</option>
            <option value="left">Esquerda</option>
            <option value="right">Direita</option>
            <option value="left top">Topo-esquerda</option>
            <option value="right top">Topo-direita</option>
            <option value="left bottom">Fundo-esquerda</option>
            <option value="right bottom">Fundo-direita</option>
            <option value="top left">Topo esquerda</option>
            <option value="top right">Topo direita</option>
            <option value="bottom left">Fundo esquerda</option>
            <option value="bottom right">Fundo direita</option>
          </select>
        </label>
        )}
        <label className="block text-sm">Mesclagem (Blend Mode)
          <select value={form.bg_blend_mode || "normal"} onChange={(e) => set("bg_blend_mode", e.target.value)}
            className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="bg-blend-select">
            <option value="normal">Normal</option>
            <option value="multiply">Multiplicar</option>
            <option value="screen">Ecrã</option>
            <option value="overlay">Sobreposição</option>
            <option value="soft-light">Luz suave</option>
            <option value="hard-light">Luz forte</option>
            <option value="luminosity">Luminosidade</option>
            <option value="color">Cor</option>
          </select>
        </label>
        <label className="block text-sm">Desfoque (Blur): <span className="font-bold">{form.bg_blur ?? 0}px</span>
          <input type="range" min="0" max="30" step="1" value={form.bg_blur ?? 0}
            onChange={(e) => set("bg_blur", parseInt(e.target.value, 10))}
            className="w-full mt-2 accent-[#7B2CBF]" data-testid="bg-blur-slider" />
        </label>
        <label className="block text-sm">Zoom da imagem: <span className="font-bold">{Number(form.bg_zoom ?? 1).toFixed(2)}x</span>
          <input type="range" min="0.2" max="3" step="0.05" value={form.bg_zoom ?? 1}
            onChange={(e) => set("bg_zoom", parseFloat(e.target.value))}
            className="w-full mt-2 accent-[#7B2CBF]" data-testid="bg-zoom-slider" />
          <span className="block text-[10px] text-[#0B1D3A]/50">Abaixo de 1.00x reduz a imagem (mostra mais à volta); acima amplia.</span>
        </label>
        <label className="block text-sm">Deslocar verticalmente: <span className="font-bold">{Number(form.bg_offset_y ?? 0)}px</span>
          <input type="range" min="-2000" max="2000" step="10" value={form.bg_offset_y ?? 0}
            onChange={(e) => set("bg_offset_y", parseInt(e.target.value, 10))}
            className="w-full mt-2 accent-[#7B2CBF]" data-testid="bg-offset-y-slider" />
          <span className="block text-[10px] text-[#0B1D3A]/50">Valores negativos puxam a imagem toda para cima (a parte de baixo/neve sobe); positivos empurram para baixo.</span>
        </label>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 items-center">
          <label className="block text-sm">Cor da Sobreposição (Overlay)
            <ColorField value={form.bg_overlay_color || "#ffffff"} onChange={(e) => set("bg_overlay_color", e.target.value)}
              className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="bg-overlay-color" />
          </label>
          <label className="block text-sm font-medium">
            Intensidade da sobreposição: <span className="font-bold">{form.background_overlay_opacity ?? 40}%</span>
            <input type="range" min="0" max="100" step="5"
              value={form.background_overlay_opacity ?? 40}
              onChange={(e) => set("background_overlay_opacity", parseInt(e.target.value, 10))}
              className="w-full mt-2 accent-[#005F73]" data-testid="bg-overlay-opacity" />
          </label>
        </div>
        <p className="text-xs text-[#0B1D3A]/50">0% = imagem nítida (sem véu) · 100% = totalmente coberta pela cor. Só se aplica quando há imagem de fundo.</p>
      </div>

      <Toggle label="Zoom lento (Ken Burns)" field="bg_ken_burns" icon={SparkleIcon} color="#7B2CBF" testId="toggle-bg-ken-burns" />
      <Toggle label="Paralaxe (Parallax) ao deslizar" field="bg_parallax" icon={SparkleIcon} color="#005F73" testId="toggle-bg-parallax" />
      <Toggle label="Vidro Fosco (Glassmorphic)" field="bg_glass" icon={SparkleIcon} color="#2D6A4F" testId="toggle-bg-glass" />
      <Toggle label="Preenchimento Fixo (Fixed) — fundo fixo ao deslizar" field="bg_fixed" icon={SparkleIcon} color="#C1121F" testId="toggle-bg-fixed" />
      <Toggle label="Imagem de fundo começa abaixo do cabeçalho" field="bg_below_header" icon={ImageIcon} color="#0B1D3A" testId="toggle-bg-below-header" />

      <p className="text-xs text-[#0B1D3A]/50 px-1">
        <b>Apresentação do fundo:</b> <b>Preencher o ecrã</b> — a imagem preenche toda a área visível (corta o que não cabe; use o <i>Posicionamento</i> para escolher a parte visível). · <b>Altura total da imagem, centrada</b> — mostra a imagem com a altura total entre cabeçalho e rodapé, centrada (pode cortar as laterais). · <b>Imagem inteira com margens</b> — mostra a imagem completa, com margens se necessário. · <b>Altura personalizada</b> — define um valor (px, vh, %). Só se aplica quando há imagem de fundo.
      </p>

      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Imagens sobrepostas (camadas)</h2>
      <p className="text-xs text-[#0B1D3A]/50 -mt-2">Adicione várias imagens por cima do fundo principal, cada uma com mesclagem, zoom, efeitos e tempo próprios.</p>
      {overlays.map((ov, idx) => (
        <div key={idx} className="rounded-2xl bg-white p-5 border-2 border-[#7B2CBF]/20 space-y-3" data-testid={`overlay-card-${idx}`}>
          <div className="flex items-center justify-between">
            <p className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><ImageIcon size={18}/> Camada {idx + 1}</p>
            <div className="flex items-center gap-2">
              <button onClick={() => moveOverlay(idx, -1)} disabled={idx === 0} className="text-xs px-2 py-1 rounded bg-[#0B1D3A]/5 disabled:opacity-30" title="Mover para cima (atrás)" data-testid={`overlay-up-${idx}`}>↑</button>
              <button onClick={() => moveOverlay(idx, 1)} disabled={idx === overlays.length - 1} className="text-xs px-2 py-1 rounded bg-[#0B1D3A]/5 disabled:opacity-30" title="Mover para baixo (à frente)" data-testid={`overlay-down-${idx}`}>↓</button>
              <label className="text-xs flex items-center gap-1"><input type="checkbox" checked={ov.enabled !== false} onChange={(e) => setOverlay(idx, "enabled", e.target.checked)} data-testid={`overlay-enabled-${idx}`}/> Ativa</label>
              <button onClick={() => dupOverlay(idx)} className="text-xs px-2 py-1 rounded bg-[#005F73]/10 text-[#005F73]">Duplicar</button>
              <button onClick={() => removeOverlay(idx)} className="text-xs px-2 py-1 rounded bg-red-50 text-red-600" data-testid={`overlay-remove-${idx}`}>Eliminar</button>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div className="text-sm">Imagem (PT)
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadOverlay(e.target.files[0], idx, "image_path")} className="text-xs" data-testid={`overlay-file-${idx}`}/>
                {ov.image_path && <img src={`${backendUrl}/api/files/${ov.image_path}`} alt="" className="h-12 w-16 object-cover rounded border"/>}
              </div>
            </div>
            <div className="text-sm">Imagem (EN) — opcional
              <div className="flex items-center gap-2 mt-1">
                <input type="file" accept="image/*" onChange={(e) => e.target.files?.[0] && uploadOverlay(e.target.files[0], idx, "image_path_en")} className="text-xs"/>
                {ov.image_path_en && <img src={`${backendUrl}/api/files/${ov.image_path_en}`} alt="" className="h-12 w-16 object-cover rounded border"/>}
              </div>
            </div>
          </div>
          <BgDimsInfo url={ov.image_path ? `${backendUrl}/api/files/${ov.image_path}` : null} />
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <label className="text-xs font-semibold">Mesclagem
              <select value={ov.blend || "normal"} onChange={(e) => setOverlay(idx, "blend", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid={`overlay-blend-${idx}`}>
                <option value="normal">Normal</option><option value="multiply">Multiplicar</option><option value="screen">Ecrã</option><option value="overlay">Sobreposição</option><option value="soft-light">Luz suave</option><option value="hard-light">Luz forte</option><option value="lighten">Clarear</option><option value="darken">Escurecer</option><option value="color-dodge">Subexposição</option><option value="difference">Diferença</option><option value="luminosity">Luminosidade</option>
              </select>
            </label>
            <label className="text-xs font-semibold">Ajuste
              <select value={ov.fit || "cover"} onChange={(e) => setOverlay(idx, "fit", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15">
                <option value="cover">Preencher</option><option value="width">Largura completa (sem cortar)</option><option value="contain">Conter</option><option value="fill">Esticar</option><option value="none">Original</option>
              </select>
            </label>
            <label className="text-xs font-semibold">Posição
              <select value={ov.position || "center"} onChange={(e) => setOverlay(idx, "position", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15">
                <option value="top">Topo</option><option value="center 25%">Topo-centro (25%)</option><option value="center">Centro</option><option value="center 65%">Centro-baixo (65%)</option><option value="center 80%">Mais abaixo (80%)</option><option value="center 92%">Quase no fundo (92%)</option><option value="bottom">Fundo</option><option value="left">Esquerda</option><option value="right">Direita</option><option value="left top">Topo-esquerda</option><option value="right top">Topo-direita</option><option value="left bottom">Fundo-esquerda</option><option value="right bottom">Fundo-direita</option>
              </select>
            </label>
            <label className="text-xs font-semibold">Animação
              <select value={ov.anim_mode || "static"} onChange={(e) => setOverlay(idx, "anim_mode", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid={`overlay-anim-${idx}`}>
                <option value="static">Sempre visível</option><option value="delay">Após atraso</option><option value="cycle">Pisca/ciclo</option><option value="once">Única</option>
              </select>
            </label>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <label className="text-xs font-semibold">Zoom: <b>{Number(ov.zoom ?? 1).toFixed(2)}x</b>
              <input type="range" min="0.2" max="3" step="0.05" value={ov.zoom ?? 1} onChange={(e) => setOverlay(idx, "zoom", parseFloat(e.target.value))} className="w-full accent-[#7B2CBF]" data-testid={`overlay-zoom-${idx}`}/>
            </label>
            <label className="text-xs font-semibold">Opacidade: <b>{ov.opacity ?? 100}%</b>
              <input type="range" min="0" max="100" step="5" value={ov.opacity ?? 100} onChange={(e) => setOverlay(idx, "opacity", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]"/>
            </label>
            <label className="text-xs font-semibold">Desfoque: <b>{ov.blur ?? 0}px</b>
              <input type="range" min="0" max="30" step="1" value={ov.blur ?? 0} onChange={(e) => setOverlay(idx, "blur", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]"/>
            </label>
          </div>
          <div className="flex flex-wrap items-center gap-4">
            <label className="text-xs flex items-center gap-1"><input type="checkbox" checked={!!ov.ken_burns} onChange={(e) => setOverlay(idx, "ken_burns", e.target.checked)}/> Zoom lento (Ken Burns)</label>
            <label className="text-xs flex items-center gap-1"><input type="checkbox" checked={!!ov.parallax} onChange={(e) => setOverlay(idx, "parallax", e.target.checked)}/> Paralaxe</label>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <label className="text-xs font-semibold">Atraso (s)<input type="number" min="0" step="0.5" value={ov.delay ?? 0} onChange={(e) => setOverlay(idx, "delay", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15"/></label>
            <label className="text-xs font-semibold">Fade (s)<input type="number" min="0" step="0.1" value={ov.fade ?? 1} onChange={(e) => setOverlay(idx, "fade", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15"/></label>
            <label className="text-xs font-semibold">Visível (s)<input type="number" min="0" step="0.5" value={ov.visible ?? 3} onChange={(e) => setOverlay(idx, "visible", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15"/></label>
            <label className="text-xs font-semibold">Intervalo (s)<input type="number" min="0" step="0.5" value={ov.interval ?? 3} onChange={(e) => setOverlay(idx, "interval", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15"/></label>
          </div>
        </div>
      ))}
      <button onClick={addOverlay} className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg bg-[#7B2CBF] text-white font-bold" data-testid="add-overlay-btn"><ImageIcon size={16}/> Adicionar imagem sobreposta</button>
      <p className="text-xs text-[#0B1D3A]/50">Cada camada sobrepõe-se à anterior. <b>Zoom</b> amplia a imagem; <b>Mesclagem</b> combina com o fundo; <b>Animação</b> controla atraso/ciclo/fade. A pré-visualização mostra as camadas sempre visíveis.</p>

      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Cabeçalho</h2>
      <Toggle label="Mostrar cabeçalho no site" field="header_enabled" icon={Eye} color="#2D6A4F" testId="toggle-header-enabled" />
      <Toggle label="Auto-esconder ao deslizar (desaparece ao descer, reaparece ao subir)" field="header_autohide" icon={Eye} color="#005F73" testId="toggle-header-autohide" />
      <p className="text-xs text-[#0B1D3A]/50">Aplica-se a todo o site. Se desligar "Mostrar cabeçalho", o logótipo/menu deixam de aparecer em todas as páginas.</p>
    </>
  );
}
