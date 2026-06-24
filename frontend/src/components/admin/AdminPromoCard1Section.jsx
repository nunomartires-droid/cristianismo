import React from "react";
import ColorField from "../ColorField";
import PromoCard from "../PromoCard";
import { BUTTON_ICONS } from "../../lib/buttonIcons";
import { FONT_OPTIONS } from "../../lib/fontOptions";

export default function AdminPromoCard1Section({ pc, setPC, uploadPC, previewLang, setPreviewLang, backendUrl }) {
  return (
    <>
      <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Cartão promocional (canto inferior esquerdo)</h2>
      <p className="text-xs text-[#0B1D3A]/50 -mt-2">Cartão estilo "Loja Online" sobre a Home. Edite textos (PT/EN), cores, fontes, ícone e botão.</p>

      <div className="rounded-2xl bg-[#1a1030] p-6 border border-[#0B1D3A]/10 flex justify-center" data-testid="promo-card-preview">
        <PromoCard promo={{ ...pc, enabled: true }} lang={previewLang} backendUrl={backendUrl} preview />
      </div>
      <div className="flex justify-center gap-1">
        {["pt", "en"].map((l) => (
          <button key={l} type="button" onClick={() => setPreviewLang(l)}
            className={`px-3 py-1 rounded-full text-xs font-bold uppercase ${previewLang === l ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/10 text-[#0B1D3A]/60"}`}>{l}</button>
        ))}
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
        <div className="flex flex-wrap items-center gap-5">
          <label className="text-sm flex items-center gap-2 font-semibold"><input type="checkbox" checked={!!pc.enabled} onChange={(e) => setPC("enabled", e.target.checked)} data-testid="promo-enabled" /> Mostrar cartão na Home</label>
          <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={pc.dismissible !== false} onChange={(e) => setPC("dismissible", e.target.checked)} /> Permitir fechar (X)</label>
          <label className="text-sm flex items-center gap-2"><input type="checkbox" checked={pc.show_awning !== false} onChange={(e) => setPC("show_awning", e.target.checked)} /> Toldo (riscas) no ícone</label>
        </div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <label className="text-xs font-semibold">Largura (px)<input type="number" min="180" max="420" value={pc.width ?? 260} onChange={(e) => setPC("width", parseInt(e.target.value, 10) || 260)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Distância esquerda (px)<input type="number" min="0" value={pc.offset_x ?? 24} onChange={(e) => setPC("offset_x", parseInt(e.target.value, 10) || 0)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Distância base (px)<input type="number" min="0" value={pc.offset_y ?? 24} onChange={(e) => setPC("offset_y", parseInt(e.target.value, 10) || 0)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cantos (px)<input type="number" min="0" max="48" value={pc.card_radius ?? 28} onChange={(e) => setPC("card_radius", parseInt(e.target.value, 10) || 0)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
        </div>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Fundo do cartão (topo)<ColorField value={pc.card_bg1 || "#5B2A86"} onChange={(e) => setPC("card_bg1", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Fundo do cartão (base)<ColorField value={pc.card_bg2 || "#2E1248"} onChange={(e) => setPC("card_bg2", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Posição na Home
            <select value={pc.anchor || "below_alunos"} onChange={(e) => setPC("anchor", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-anchor">
              <option value="below_alunos">Por baixo do bloco ALUNOS (colado ao scroll)</option>
              <option value="corner">Canto inferior esquerdo (fixo)</option>
            </select>
          </label>
          <label className="text-xs font-semibold">Sombra
            <select value={pc.shadow_strength || "medium"} onChange={(e) => setPC("shadow_strength", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-shadow">
              <option value="none">Sem sombra</option><option value="soft">Suave</option><option value="medium">Média</option><option value="strong">Forte</option>
            </select>
          </label>
        </div>
        <label className="text-xs font-semibold block">Deslocar para a esquerda (relativo aos botões): <b>{pc.shift_x ?? 0}px</b>
          <input type="range" min="-160" max="40" value={pc.shift_x ?? 0} onChange={(e) => setPC("shift_x", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-shift-x" />
          <span className="text-[10px] text-[#0B1D3A]/40">Valores negativos aproximam o cartão da margem esquerda (modo "abaixo do bloco ALUNOS").</span>
        </label>
        <label className="text-xs font-semibold block">Espaço acima / aos botões: <b>{pc.space_top ?? 20}px</b>
          <input type="range" min="0" max="160" value={pc.space_top ?? 20} onChange={(e) => setPC("space_top", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-space-top" />
          <span className="text-[10px] text-[#0B1D3A]/40">Distância entre o cartão e os botões acima (modo "abaixo do bloco ALUNOS").</span>
        </label>
        <label className="text-xs font-semibold block">Vista / perspetiva do cartão
          <select value={pc.card_view || "flat"} onChange={(e) => setPC("card_view", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-card-view">
            <option value="flat">Normal (sem perspetiva)</option>
            <option value="persp_left">Perspetiva — virado à esquerda</option>
            <option value="persp_right">Perspetiva — virado à direita</option>
            <option value="persp_left_strong">Perspetiva forte — esquerda</option>
            <option value="persp_right_strong">Perspetiva forte — direita</option>
            <option value="tilt_up">Inclinado para trás (topo recuado)</option>
            <option value="tilt_down">Inclinado para a frente</option>
            <option value="iso">Isométrica — esquerda</option>
            <option value="iso_right">Isométrica — direita</option>
            <option value="corner_tl">3D canto superior esquerdo</option>
            <option value="corner_tr">3D canto superior direito</option>
            <option value="corner_bl">3D canto inferior esquerdo</option>
            <option value="corner_br">3D canto inferior direito</option>
            <option value="book_left">Livro aberto — esquerda</option>
            <option value="book_right">Livro aberto — direita</option>
            <option value="float">Flutuante (subtil)</option>
            <option value="iso">Isométrico (3D)</option>
          </select>
        </label>
        <label className="text-xs font-semibold block">Efeito global do cartão
          <select value={pc.card_effect || "none"} onChange={(e) => setPC("card_effect", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-card-effect">
            <option value="none">Nenhum</option>
            <option value="float">Flutuar (sobe e desce)</option>
            <option value="pulse">Pulsar (zoom suave)</option>
            <option value="swing">Oscilar (balança)</option>
            <option value="glow">Brilho (halo animado)</option>
            <option value="shine">Cintilar (brilho)</option>
            <option value="shimmer">Shimmer (varrimento de luz)</option>
          </select>
        </label>
        <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-2">
          <label className="text-xs font-bold flex items-center gap-2"><input type="checkbox" checked={!!pc.border_enabled} onChange={(e) => setPC("border_enabled", e.target.checked)} data-testid="promo-border-enabled" /> Rebordo à volta da caixa</label>
          {pc.border_enabled && (
            <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
              <label className="text-xs font-semibold">Cor<ColorField value={pc.border_color || "#FFD23F"} onChange={(e) => setPC("border_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-border-color" /></label>
              <label className="text-xs font-semibold">Tipo
                <select value={pc.border_style || "solid"} onChange={(e) => setPC("border_style", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-border-style">
                  <option value="solid">Sólido</option><option value="dashed">Tracejado</option><option value="dotted">Pontilhado</option><option value="double">Duplo</option>
                </select>
              </label>
              <label className="text-xs font-semibold">Espessura: <b>{pc.border_width ?? 3}px</b><input type="range" min="1" max="12" value={pc.border_width ?? 3} onChange={(e) => setPC("border_width", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" /></label>
            </div>
          )}
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="font-outfit font-bold text-[#0B1D3A]">Ícone do topo</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <label className="text-xs font-semibold">Tipo
            <select value={pc.icon_type || "lucide"} onChange={(e) => setPC("icon_type", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-icon-type">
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
            <label className="text-xs font-semibold">Ícone
              <select value={pc.icon_name || "cart"} onChange={(e) => setPC("icon_name", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-icon-name">
                {Object.entries(BUTTON_ICONS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
              </select>
            </label>
          )}
          <label className="text-xs font-semibold">Fundo do ícone<ColorField value={pc.icon_bg || "#FFC107"} onChange={(e) => setPC("icon_bg", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cor do ícone<ColorField value={pc.icon_color || "#3D1A5B"} onChange={(e) => setPC("icon_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold md:col-span-2">Tamanho do ícone: <b>{pc.icon_size ?? 62}px</b><input type="range" min="36" max="120" value={pc.icon_size ?? 62} onChange={(e) => setPC("icon_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-icon-size" /></label>
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="font-outfit font-bold text-[#0B1D3A]">Título (2 linhas)</p>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Linha 1 (PT)<input value={pc.title1_pt || ""} onChange={(e) => setPC("title1_pt", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-title1-pt" /></label>
          <label className="text-xs font-semibold">Linha 1 (EN)<input value={pc.title1_en || ""} onChange={(e) => setPC("title1_en", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Linha 2 (PT)<input value={pc.title2_pt || ""} onChange={(e) => setPC("title2_pt", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Linha 2 (EN)<input value={pc.title2_en || ""} onChange={(e) => setPC("title2_en", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cor linha 1<ColorField value={pc.title1_color || "#FFFFFF"} onChange={(e) => setPC("title1_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cor linha 2<ColorField value={pc.title2_color || "#FFD23F"} onChange={(e) => setPC("title2_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold md:col-span-2">Fonte do título
            <select value={pc.title_font || "luckiest"} onChange={(e) => setPC("title_font", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15">
              {FONT_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-xs font-semibold md:col-span-2">Alinhamento do título
            <select value={pc.title_align || "left"} onChange={(e) => setPC("title_align", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-title-align">
              <option value="left">Esquerda</option><option value="center">Centrado</option><option value="right">Direita</option>
            </select>
          </label>
          <label className="text-xs font-semibold md:col-span-2">Tamanho do título: <b>{pc.title_size ?? 30}px</b><input type="range" min="18" max="56" value={pc.title_size ?? 30} onChange={(e) => setPC("title_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-title-size" /></label>
          <label className="text-xs font-semibold md:col-span-2">Inclinação do título: <b>{pc.title_tilt ?? 0}°</b><input type="range" min="-15" max="15" value={pc.title_tilt ?? 0} onChange={(e) => setPC("title_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-title-tilt" /></label>
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="font-outfit font-bold text-[#0B1D3A]">Linha divisória (anexa)</p>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Estilo
            <select value={pc.divider_style || "line"} onChange={(e) => setPC("divider_style", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-divider-style">
              <option value="none">Sem linha</option>
              <option value="line">Linha simples</option>
              <option value="glow">Linha com brilho</option>
              <option value="glow_pulse">Brilho a pulsar (animado)</option>
              <option value="gradient">Gradiente (esbatido)</option>
              <option value="rainbow">Arco-íris</option>
              <option value="shadow">Linha com sombra</option>
              <option value="double">Linha dupla</option>
              <option value="dashed">Tracejada</option>
              <option value="dotted">Pontilhada</option>
              <option value="dots_large">Pontos grandes</option>
            </select>
          </label>
          <label className="text-xs font-semibold">Cor<ColorField value={pc.divider_color || "#FFFFFF"} onChange={(e) => setPC("divider_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-divider-color" /></label>
          <label className="text-xs font-semibold">Espessura: <b>{pc.divider_thickness ?? 1}px</b><input type="range" min="1" max="10" value={pc.divider_thickness ?? 1} onChange={(e) => setPC("divider_thickness", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-divider-thickness" /></label>
          <label className="text-xs font-semibold">Inclinação: <b>{pc.divider_tilt ?? 0}°</b><input type="range" min="-15" max="15" value={pc.divider_tilt ?? 0} onChange={(e) => setPC("divider_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-divider-tilt" /></label>
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <label className="font-outfit font-bold text-[#0B1D3A] flex items-center gap-2"><input type="checkbox" checked={pc.badge_enabled !== false} onChange={(e) => setPC("badge_enabled", e.target.checked)} /> Etiqueta destaque</label>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Texto (PT)<input value={pc.badge_pt || ""} onChange={(e) => setPC("badge_pt", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-badge-pt" /></label>
          <label className="text-xs font-semibold">Texto (EN)<input value={pc.badge_en || ""} onChange={(e) => setPC("badge_en", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cor de fundo<ColorField value={pc.badge_bg || "#E91E8C"} onChange={(e) => setPC("badge_bg", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cor do texto<ColorField value={pc.badge_color || "#FFFFFF"} onChange={(e) => setPC("badge_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold md:col-span-2">Fonte
            <select value={pc.badge_font || "baloo"} onChange={(e) => setPC("badge_font", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15">
              {FONT_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-xs font-semibold">Tamanho da letra: <b>{pc.badge_size ?? 17}px</b><input type="range" min="11" max="30" value={pc.badge_size ?? 17} onChange={(e) => setPC("badge_size", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-badge-size" /></label>
          <label className="text-xs font-semibold">Forma (contorno)
            <select value={pc.badge_shape || "pill"} onChange={(e) => setPC("badge_shape", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-badge-shape">
              <option value="pill">Pílula (arredondada)</option>
              <option value="rounded">Retângulo arredondado</option>
              <option value="rect">Retângulo</option>
              <option value="ribbon">Fita (pontas em V)</option>
              <option value="burst">Selo / estrela</option>
              <option value="tag">Etiqueta de preço</option>
              <option value="banner">Bandeira</option>
              <option value="chevron">Seta</option>
              <option value="shield">Escudo</option>
              <option value="diamond">Losango</option>
              <option value="hexagon">Hexágono</option>
              <option value="octagon">Octógono</option>
              <option value="parallelogram">Paralelogramo</option>
              <option value="cut_corners">Cantos cortados</option>
              <option value="double_chevron">Seta dupla</option>
              <option value="bookmark">Marcador</option>
              <option value="star4">Estrela (4 pontas)</option>
            </select>
          </label>
          <label className="text-xs font-semibold">Efeito
            <select value={pc.badge_effect || "none"} onChange={(e) => setPC("badge_effect", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-badge-effect">
              <option value="none">Nenhum</option>
              <option value="glow">Brilho (cor da etiqueta)</option>
              <option value="shadow">Sombra forte</option>
              <option value="sticker">Contorno branco (autocolante)</option>
              <option value="pulse">Pulsar (animado)</option>
              <option value="shine">Cintilar (animado)</option>
            </select>
          </label>
          <label className="text-xs font-semibold md:col-span-2">Inclinação: <b>{pc.badge_tilt ?? 0}°</b><input type="range" min="-20" max="20" value={pc.badge_tilt ?? 0} onChange={(e) => setPC("badge_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-badge-tilt" /></label>
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="font-outfit font-bold text-[#0B1D3A]">Subtítulo</p>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Texto (PT)<input value={pc.subtitle_pt || ""} onChange={(e) => setPC("subtitle_pt", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-subtitle-pt" /></label>
          <label className="text-xs font-semibold">Texto (EN)<input value={pc.subtitle_en || ""} onChange={(e) => setPC("subtitle_en", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cor<ColorField value={pc.subtitle_color || "#FFFFFF"} onChange={(e) => setPC("subtitle_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Fonte
            <select value={pc.subtitle_font || "baloo"} onChange={(e) => setPC("subtitle_font", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15">
              {FONT_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-xs font-semibold col-span-2">Inclinação: <b>{pc.subtitle_tilt ?? 0}°</b><input type="range" min="-20" max="20" value={pc.subtitle_tilt ?? 0} onChange={(e) => setPC("subtitle_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-subtitle-tilt" /></label>
        </div>
      </div>

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
        <p className="font-outfit font-bold text-[#0B1D3A]">Botão</p>
        <div className="grid grid-cols-2 gap-3">
          <label className="text-xs font-semibold">Texto (PT)<input value={pc.btn_pt || ""} onChange={(e) => setPC("btn_pt", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" data-testid="promo-btn-pt" /></label>
          <label className="text-xs font-semibold">Texto (EN)<input value={pc.btn_en || ""} onChange={(e) => setPC("btn_en", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold md:col-span-2">Link (URL ou /pagina)<input value={pc.btn_link || ""} onChange={(e) => setPC("btn_link", e.target.value)} placeholder="https://... ou /loja" className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="promo-btn-link" /></label>
          <label className="text-xs font-semibold">Cor de fundo<ColorField value={pc.btn_bg || "#FFC107"} onChange={(e) => setPC("btn_bg", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold">Cor do texto<ColorField value={pc.btn_color || "#C1121F"} onChange={(e) => setPC("btn_color", e.target.value)} className="w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15" /></label>
          <label className="text-xs font-semibold md:col-span-2">Fonte
            <select value={pc.btn_font || "luckiest"} onChange={(e) => setPC("btn_font", e.target.value)} className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15">
              {FONT_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-xs font-semibold md:col-span-2">Inclinação do botão: <b>{pc.btn_tilt ?? 0}°</b><input type="range" min="-20" max="20" value={pc.btn_tilt ?? 0} onChange={(e) => setPC("btn_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7B2CBF]" data-testid="promo-btn-tilt" /></label>
        </div>
      </div>
    </>
  );
}
