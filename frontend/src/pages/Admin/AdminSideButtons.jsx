import React, { useEffect, useState, useRef } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { Plus, Trash2, Edit, Save, X, Copy, Eye, GraduationCap, Users, Sparkles } from "lucide-react";
import ClayCard, { BUTTON_COLORS, BUTTON_FORMATS, BUTTON_EFFECTS, ColorSelect, paletteFromColor } from "../../components/ClayCard";
import ColorField from "../../components/ColorField";
import { BUTTON_ICON_OPTIONS, getButtonIcon } from "../../lib/buttonIcons";

const COLORS = Object.entries(BUTTON_COLORS).map(([v, c]) => ({ v, label: c.label }));

const SIZES = [
  { v: "2xs", label: "Mini" },
  { v: "xs", label: "Muito pequeno" },
  { v: "sm", label: "Pequeno" },
  { v: "md", label: "Médio" },
  { v: "lg", label: "Grande" },
];

const INTERNAL_ROUTES = [
  { v: "/train", label: "Treinar (/train)" },
  { v: "/compete", label: "Competir (/compete)" },
  { v: "/enroll", label: "Inscrever turma (/enroll)" },
  { v: "/rules", label: "Regras (/rules)" },
  { v: "/results", label: "Resultados (/results)" },
  { v: "/account", label: "Área de conta (/account)" },
  { v: "/terms", label: "Termos (/terms)" },
  { v: "/privacy", label: "Privacidade (/privacy)" },
  { v: "/", label: "Início (/)" },
];

const EMPTY = {
  group: "alunos", label_pt: "", label_en: "", subtitle_pt: "", subtitle_en: "",
  icon: "", color: "coral", format: "clay", effect: "lift", size: "sm",
  title_size: 0, title_size_en: 0, subtitle_size: 0, title_font: "", subtitle_font: "",
  link_type: "internal", link_url: "/train", active: true, order: 0,
  btn_width: 0, btn_height: 0,
};

const FONTS = [
  { v: "", label: "Padrão" },
  { v: "fredoka", label: "Fredoka" }, { v: "nunito", label: "Nunito" }, { v: "outfit", label: "Outfit" },
  { v: "manrope", label: "Manrope" }, { v: "baloo", label: "Baloo 2" }, { v: "luckiest", label: "Luckiest Guy" },
];

function badgeSizesA(ring) {
  const on = ring && ring.enabled;
  const size = on ? Number(ring.size) || 40 : 28;
  const m = ring && ring.margin != null ? Math.max(0, Number(ring.margin)) : 10;
  const module = on ? Math.max(28, size) : 28;
  const iconCircle = on ? Math.max(22, Math.round(size * 0.66)) : 28;
  const glyph = Math.round(iconCircle * 0.55);
  const fontSize = on ? Math.max(14, Math.round(size * 0.34)) : 16;
  const padX = on ? (m + 4) : 16;
  const padY = on ? Math.max(4, m) : 6;
  return { module, iconCircle, glyph, fontSize, padX, padY };
}

function PreviewBadge({ title, color, iconKey, align, format = "pill", effect = "none", opacity = 100, ring = null, tilt = 0, shadow = true }) {
  const c = paletteFromColor(color);
  const Icon = getButtonIcon(iconKey, null);
  const sz = badgeSizesA(ring);
  const style = { "--btn-bg": c.bg, "--btn-dark": c.dark, "--btn-text": c.text, opacity: Math.max(0, Math.min(100, Number(opacity))) / 100, overflow: ring && ring.enabled ? "visible" : undefined, transform: tilt ? `rotate(${tilt}deg)` : undefined, paddingLeft: `${sz.padX}px`, paddingRight: `${sz.padX}px`, paddingTop: `${sz.padY}px`, paddingBottom: `${sz.padY}px`, boxShadow: shadow === false ? "none" : undefined };
  const anim = ring && ring.anim ? ring.anim : "none";
  const bs = anim === "spin" ? "dashed" : "solid";
  const ico = Icon ? (
    <span className="relative inline-flex items-center justify-center shrink-0" style={{ width: `${sz.module}px`, height: `${sz.module}px` }}>
      {ring && ring.enabled && (
        <span className={`absolute rounded-full pointer-events-none ${anim !== "none" ? `ring-anim-${anim}` : ""}`} style={{ width: `${ring.size}px`, height: `${ring.size}px`, left: "50%", top: "50%", transform: "translate(-50%, -50%)", border: `${ring.thickness}px ${bs} ${ring.color}`, opacity: Math.max(0, Math.min(100, Number(ring.opacity))) / 100, "--ring-color": ring.color }} />
      )}
      <span className="btn-icon inline-flex items-center justify-center rounded-full" style={{ width: `${sz.iconCircle}px`, height: `${sz.iconCircle}px` }}>
        <Icon size={sz.glyph} strokeWidth={2.4} />
      </span>
    </span>
  ) : null;
  return (
    <div className={`absolute -top-4 ${align === "right" ? "right-3" : "left-3"} z-10`}>
      <span className={`home-btn side-badge fmt-${format} fx-${effect} gap-2 font-fredoka font-bold`} style={style}>
        {align !== "right" && ico}
        <span className="uppercase tracking-wide" style={{ fontSize: `${sz.fontSize}px` }}>{title}</span>
        {align === "right" && ico}
      </span>
    </div>
  );
}

function hexRgba(hex, op) {
  let h = (hex || "#FFFFFF").replace("#", "");
  if (h.length === 3) h = h.split("").map((c) => c + c).join("");
  const r = parseInt(h.slice(0, 2), 16) || 255, g = parseInt(h.slice(2, 4), 16) || 255, b = parseInt(h.slice(4, 6), 16) || 255;
  return `rgba(${r},${g},${b},${Math.max(0, Math.min(100, Number(op))) / 100})`;
}

function Preview({ items, sx }) {
  const [lang, setLang] = useState("pt");
  const sortO = (a, b) => (a.order || 0) - (b.order || 0);
  const alunos = items.filter((b) => b.group === "alunos" && b.active !== false).sort(sortO);
  const docentes = items.filter((b) => b.group === "docentes" && b.active !== false).sort(sortO);
  const geral = items.filter((b) => b.group === "geral" && b.active !== false).sort(sortO);
  const boxEnabled = sx.side_box_enabled !== false;
  const boxStyle = { backgroundColor: hexRgba(sx.side_box_color || "#FFFFFF", sx.side_box_opacity ?? 85) };
  const card = (b, style) => (
    <ClayCard key={b.id} color={b.color} format={b.format} effect={b.effect} size={b.size || "sm"}
      titleSize={lang === "en" ? (b.title_size_en ?? b.title_size) : b.title_size} subtitleSize={b.subtitle_size}
      titleFont={b.title_font} subtitleFont={b.subtitle_font}
      icon={getButtonIcon(b.icon, null)} title={lang === "pt" ? b.label_pt : b.label_en}
      subtitle={lang === "pt" ? b.subtitle_pt : b.subtitle_en} onClick={() => {}} className="w-full" style={style} />
  );
  const block = (rows, group, align) => {
    const defTitle = group === "alunos" ? (lang === "pt" ? "Alunos" : "Students")
      : group === "docentes" ? (lang === "pt" ? "Docentes" : "Teachers")
      : (lang === "pt" ? "Geral" : "General");
    const title = (lang === "pt" ? sx[`side_${group}_title_pt`] : sx[`side_${group}_title_en`]) || defTitle;
    const defColor = group === "alunos" ? "mix_green" : group === "docentes" ? "mix_purple" : "mix_blue";
    const bc = sx[`side_${group}_badge_color`] || defColor;
    const bi = sx[`side_${group}_badge_icon`] || (group === "geral" ? "sparkles" : "graduation");
    const bf = sx[`side_${group}_badge_format`] || "pill";
    const be = sx[`side_${group}_badge_effect`] || "none";
    const bo = sx[`side_${group}_badge_opacity`] ?? 100;
    const ring = {
      enabled: sx[`side_${group}_badge_ring_enabled`] === true,
      color: sx[`side_${group}_badge_ring_color`] || "#FFFFFF",
      thickness: sx[`side_${group}_badge_ring_thickness`] ?? 2,
      size: sx[`side_${group}_badge_ring_size`] ?? 40,
      opacity: sx[`side_${group}_badge_ring_opacity`] ?? 70,
      anim: sx[`side_${group}_badge_ring_anim`] || "none",
      margin: sx[`side_${group}_badge_ring_margin`] ?? 10,
    };
    const tilt = sx[`side_${group}_badge_tilt`] ?? 0;
    const badgeShadow = sx[`side_${group}_badge_shadow`] !== false;
    const badgeVisible = sx[`side_${group}_badge_visible`] !== false;
    const boxShadowOn = sx.side_box_shadow !== false;
    const grpBoxColor = sx[`side_${group}_box_color`] || sx.side_box_color || "#FFFFFF";
    const grpBoxOpacity = sx[`side_${group}_box_opacity`] ?? sx.side_box_opacity ?? 85;
    const grpBoxStyle = { backgroundColor: hexRgba(grpBoxColor, grpBoxOpacity) };
    const sz = badgeSizesA(ring);
    const boxPadTop = badgeVisible ? Math.max(28, (sz.module + 2 * sz.padY) - 16 + 12) : 12;
    const cols = group === "geral" ? Math.max(1, Math.min(3, sx.side_geral_cols ?? 2)) : 1;
    const gW = group === "geral" ? (Number(sx.side_geral_btn_width) || 0) : 0;
    const gH = group === "geral" ? (Number(sx.side_geral_btn_height) || 0) : 0;
    const stl = gH ? { minHeight: `${gH}px` } : undefined;
    let content;
    if (!rows.length) content = <p className="text-xs text-[#0B1D3A]/40 py-4 text-center">Sem botões.</p>;
    else if (group === "geral") {
      const colTpl = gW > 0 ? `${gW}px` : "minmax(0, 1fr)";
      content = <div className="grid gap-3" style={{ gridTemplateColumns: `repeat(${cols}, ${colTpl})` }}>{rows.map((b) => card(b, stl))}</div>;
    } else content = <div className="flex flex-col gap-3">{rows.map((b) => card(b, stl))}</div>;
    const blockStyle = group === "geral" && (cols > 1 || gW > 0) ? { width: "max-content", maxWidth: "100%" } : undefined;
    return (
      <div className="relative" style={blockStyle}>
        {boxEnabled && badgeVisible && <PreviewBadge title={title} color={bc} iconKey={bi} align={align} format={bf} effect={be} opacity={bo} ring={ring} tilt={tilt} shadow={badgeShadow} />}
        <div className={boxEnabled ? `rounded-3xl ${boxShadowOn ? "shadow-lg" : ""} border border-white/40 px-3 pb-3` : ""} style={boxEnabled ? { ...grpBoxStyle, paddingTop: `${boxPadTop}px` } : undefined}>
          {content}
        </div>
      </div>
    );
  };
  return (
    <div className="rounded-2xl border border-[#0B1D3A]/10 mb-8 overflow-hidden" data-testid="side-buttons-preview">
      <div className="flex items-center justify-between px-4 py-3 bg-[#0B1D3A] text-white">
        <span className="font-outfit font-bold flex items-center gap-2"><Eye size={16} /> Pré-visualização (cantos da Home)</span>
        <div className="inline-flex rounded-full bg-white/15 p-0.5 text-xs font-semibold">
          <button onClick={() => setLang("pt")} className={`px-3 py-1 rounded-full ${lang === "pt" ? "bg-white text-[#0B1D3A]" : "text-white"}`}>PT</button>
          <button onClick={() => setLang("en")} className={`px-3 py-1 rounded-full ${lang === "en" ? "bg-white text-[#0B1D3A]" : "text-white"}`}>EN</button>
        </div>
      </div>
      <div className="bg-[#1c3a5e] p-6 pt-9">
        <div className="grid grid-cols-2 gap-8">
          <div className="space-y-6">
            {block(alunos, "alunos", "left")}
            {(sx.side_geral_enabled !== false) && block(geral, "geral", "left")}
          </div>
          {block(docentes, "docentes", "right")}
        </div>
      </div>
    </div>
  );
}

function GlobalButtonsPreview({ items, form }) {
  const live = form && form.group === "alunos" && (form.label_pt || form.label_en) ? form : null;
  const src = live || (items || []).find((b) => b.group === "alunos") || (items || [])[0];
  const format = src?.format || "clay";
  const effect = src?.effect || "lift";
  const font = src?.title_font || "fredoka";
  const samples = [
    { label: "Entrar", color: "#005F73" },
    { label: "Inscrever turma", color: "#FF6B6B" },
    { label: "Descarregar diploma", color: "#2FBF4F" },
  ];
  return (
    <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-6" data-testid="global-buttons-preview">
      <h2 className="font-outfit font-bold text-[#0B1D3A] mb-1">Estilo global dos botões do site</h2>
      <p className="text-sm text-[#0B1D3A]/55 mb-4">Os botões de ação das <b>restantes páginas</b> (Competir, Conta, Inscrição, Fim do quiz, etc.) herdam o <b>formato</b>, o <b>efeito</b> e o <b>tipo de letra</b> do <b>1.º botão do grupo “Alunos”</b>. A cor de cada botão mantém-se própria. Atual: formato <b>{format}</b> · efeito <b>{effect}</b> · letra <b>{font}</b>. <i>(Aplica-se após Guardar.)</i></p>
      <div className="flex flex-wrap gap-3">
        {samples.map((s, i) => {
          const c = paletteFromColor(s.color);
          return (
            <span key={i} className={`home-btn fmt-${format} fx-${effect} px-6 py-3 font-${font} font-bold`}
              style={{ "--btn-bg": c.bg, "--btn-dark": c.dark, "--btn-text": c.text, width: "auto", display: "inline-block", textAlign: "center" }}
              data-testid={`global-btn-preview-${i}`}>
              {s.label}
            </span>
          );
        })}
      </div>
    </div>
  );
}

export default function AdminSideButtons() {
  const [items, setItems] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [sx, setSx] = useState({});
  const formRef = useRef(null);

  const load = async () => {
    const { data } = await api.get("/admin/side-buttons");
    setItems(data || []);
  };
  const loadSx = async () => {
    const { data } = await api.get("/admin/settings/base");
    setSx(data || {});
  };
  useEffect(() => { load(); loadSx(); }, []);

  const setSxField = (k, v) => setSx((s) => ({ ...s, [k]: v }));
  const saveSx = async () => {
    const keys = ["side_box_enabled", "side_box_color", "side_box_opacity", "side_box_shadow",
      "side_alunos_badge_shadow", "side_docentes_badge_shadow",
      "side_alunos_badge_visible", "side_docentes_badge_visible", "side_geral_badge_visible",
      "side_alunos_box_color", "side_docentes_box_color", "side_geral_box_color",
      "side_alunos_box_opacity", "side_docentes_box_opacity", "side_geral_box_opacity",
      "side_alunos_title_pt", "side_alunos_title_en", "side_alunos_badge_color", "side_alunos_badge_icon",
      "side_docentes_title_pt", "side_docentes_title_en", "side_docentes_badge_color", "side_docentes_badge_icon",
      "side_alunos_badge_format", "side_alunos_badge_effect", "side_alunos_badge_opacity",
      "side_docentes_badge_format", "side_docentes_badge_effect", "side_docentes_badge_opacity",
      "side_alunos_badge_ring_enabled", "side_alunos_badge_ring_color", "side_alunos_badge_ring_thickness", "side_alunos_badge_ring_size", "side_alunos_badge_ring_opacity",
      "side_docentes_badge_ring_enabled", "side_docentes_badge_ring_color", "side_docentes_badge_ring_thickness", "side_docentes_badge_ring_size", "side_docentes_badge_ring_opacity",
      "side_alunos_badge_ring_anim", "side_docentes_badge_ring_anim", "side_alunos_badge_tilt", "side_docentes_badge_tilt",
      "side_alunos_badge_ring_margin", "side_docentes_badge_ring_margin",
      "side_geral_enabled", "side_geral_cols", "side_geral_btn_width", "side_geral_btn_height", "side_geral_title_pt", "side_geral_title_en",
      "side_geral_badge_color", "side_geral_badge_icon", "side_geral_badge_format", "side_geral_badge_effect", "side_geral_badge_opacity", "side_geral_badge_shadow",
      "side_geral_badge_ring_enabled", "side_geral_badge_ring_color", "side_geral_badge_ring_thickness", "side_geral_badge_ring_size", "side_geral_badge_ring_opacity", "side_geral_badge_ring_anim", "side_geral_badge_ring_margin", "side_geral_badge_tilt",
      "side_block_width_pct", "side_alunos_top_pct", "side_alunos_left_pct", "side_docentes_top_pct", "side_docentes_right_pct",
      "side_centro_top_pct", "side_centro_width_pct"];
    const payload = {};
    keys.forEach((k) => { if (sx[k] !== undefined) payload[k] = sx[k]; });
    try { await api.put("/admin/settings", payload); toast.success("Caixas e badges guardados"); }
    catch (e) { toast.error(e.response?.data?.detail || "Erro"); }
  };

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const reset = () => { setForm(EMPTY); setEditingId(null); };

  const submit = async (e) => {
    e.preventDefault();
    if (!form.label_pt.trim() || !form.label_en.trim()) { toast.error("Preenche o título (PT e EN)"); return; }
    if (!form.link_url.trim()) { toast.error("Indica o link/rota do botão"); return; }
    try {
      if (editingId) { await api.put(`/admin/side-buttons/${editingId}`, form); toast.success("Botão atualizado"); }
      else { await api.post("/admin/side-buttons", form); toast.success("Botão criado"); }
      reset();
      load();
    } catch (e) { toast.error(e.response?.data?.detail || "Erro"); }
  };

  const edit = (b) => { setEditingId(b.id); setForm({ ...EMPTY, ...b }); setTimeout(() => formRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50); };
  const remove = async (id) => { if (!window.confirm("Eliminar este botão?")) return; await api.delete(`/admin/side-buttons/${id}`); load(); };
  const duplicate = async (id) => { await api.post(`/admin/side-buttons/${id}/duplicate`); toast.success("Botão duplicado"); load(); };
  const toggleActive = async (b) => { await api.put(`/admin/side-buttons/${b.id}`, { active: !b.active }); load(); };
  const changeOrder = async (b, delta) => { await api.put(`/admin/side-buttons/${b.id}`, { order: (b.order || 0) + delta }); load(); };

  const inputCls = "w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15";

  const GroupTable = ({ group, label, Icon }) => {
    const rows = items.filter((b) => b.group === group).sort((a, b) => (a.order || 0) - (b.order || 0));
    return (
      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-hidden mb-6" data-testid={`side-table-${group}`}>
        <div className="px-4 py-3 bg-[#F8FAFC] flex items-center gap-2 font-outfit font-bold text-[#0B1D3A]">
          <Icon size={18} /> {label}
        </div>
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="text-left px-4 py-2">Ordem</th>
              <th className="text-left px-4 py-2">Título (PT)</th>
              <th className="text-left px-4 py-2">Link</th>
              <th className="text-left px-4 py-2">Ativo</th>
              <th className="text-right px-4 py-2">Ações</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((b) => (
              <tr key={b.id} onClick={() => edit(b)} className="border-t border-[#0B1D3A]/5 cursor-pointer hover:bg-[#0B1D3A]/[0.03] transition-colors" data-testid={`side-row-${b.id}`}>
                <td className="px-4 py-2">
                  <div className="inline-flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                    <button onClick={() => changeOrder(b, -1)} className="px-1.5 rounded bg-[#0B1D3A]/5" title="Subir">▲</button>
                    <span className="font-bold w-6 text-center">{b.order}</span>
                    <button onClick={() => changeOrder(b, 1)} className="px-1.5 rounded bg-[#0B1D3A]/5" title="Descer">▼</button>
                  </div>
                </td>
                <td className="px-4 py-2">{b.label_pt}</td>
                <td className="px-4 py-2 text-[#0B1D3A]/70">{b.link_type === "external" ? "↗ " : "→ "}{b.link_url}</td>
                <td className="px-4 py-2">
                  <button onClick={(e) => { e.stopPropagation(); toggleActive(b); }} data-testid={`side-toggle-${b.id}`} className={`text-xs px-2 py-1 rounded-full font-semibold ${b.active ? "bg-[#2D9C5A]/15 text-[#2D9C5A]" : "bg-[#0B1D3A]/10 text-[#0B1D3A]/50"}`}>
                    {b.active ? "Ativo" : "Inativo"}
                  </button>
                </td>
                <td className="px-4 py-2 text-right">
                  <div className="inline-flex gap-2" onClick={(e) => e.stopPropagation()}>
                    <button onClick={() => edit(b)} className="px-2 py-1.5 rounded-md bg-[#0B1D3A]/5" data-testid={`side-edit-${b.id}`} title="Editar"><Edit size={14} /></button>
                    <button onClick={() => duplicate(b.id)} className="px-2 py-1.5 rounded-md bg-[#005F73]/10 text-[#005F73]" data-testid={`side-copy-${b.id}`} title="Duplicar"><Copy size={14} /></button>
                    <button onClick={() => remove(b.id)} className="px-2 py-1.5 rounded-md bg-red-50 text-red-600" data-testid={`side-delete-${b.id}`} title="Eliminar"><Trash2 size={14} /></button>
                  </div>
                </td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan="5" className="px-4 py-6 text-center text-[#0B1D3A]/50">Sem botões neste grupo.</td></tr>}
          </tbody>
        </table>
      </div>
    );
  };

  return (
    <div data-testid="admin-side-buttons-page">
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-1">Botões X</h1>
      <p className="text-sm text-[#0B1D3A]/55 mb-6">Botões adicionais nos cantos da página inicial. <b>Alunos</b> = canto superior esquerdo · <b>Docentes</b> = canto superior direito. Empilham-se na vertical pela ordem definida. No telemóvel aparecem por baixo do conteúdo.</p>

      <Preview items={items} sx={sx} />

      <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-8 space-y-4" data-testid="side-box-settings">
        <h2 className="font-outfit font-bold text-[#0B1D3A]">Caixas de enquadramento e Badges</h2>
        <label className="flex items-center gap-2 text-sm font-semibold">
          <input type="checkbox" checked={sx.side_box_enabled !== false} onChange={(e) => setSxField("side_box_enabled", e.target.checked)} data-testid="sx-box-enabled" />
          Mostrar caixa de enquadramento por trás de cada bloco
        </label>
        <label className="flex items-center gap-2 text-sm font-semibold">
          <input type="checkbox" checked={sx.side_box_shadow !== false} onChange={(e) => setSxField("side_box_shadow", e.target.checked)} data-testid="sx-box-shadow" />
          Sombra na caixa de enquadramento
        </label>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <label className="text-sm font-semibold">Cor da caixa
            <ColorField value={sx.side_box_color || "#FFFFFF"} onChange={(e) => setSxField("side_box_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="sx-box-color" />
          </label>
          <label className="text-sm font-semibold md:col-span-2">Transparência da caixa: <span className="font-bold">{sx.side_box_opacity ?? 85}%</span>
            <input type="range" min="0" max="100" step="5" value={sx.side_box_opacity ?? 85} onChange={(e) => setSxField("side_box_opacity", parseInt(e.target.value, 10))} className="w-full mt-2 accent-[#005F73]" data-testid="sx-box-opacity" />
          </label>
        </div>

        <div className="rounded-xl bg-[#FFF7E6] border border-[#FFD93D]/40 p-4 space-y-3">
          <p className="text-sm font-bold text-[#0B1D3A]">📐 Posição dos blocos (alinhar com a imagem de fundo)</p>
          <p className="text-xs text-[#0B1D3A]/60">Os valores são em % da largura/altura total. Para alinhar <b>exatamente</b> com os painéis desenhados na imagem de fundo, use o modo <b>"Altura do fundo: Automática"</b> (Definições X) para a imagem aparecer inteira sem cortes.</p>
          <label className="block text-sm font-semibold">Largura dos blocos: <span className="font-bold">{sx.side_block_width_pct ?? 20}%</span>
            <input type="range" min="10" max="35" step="0.5" value={sx.side_block_width_pct ?? 20} onChange={(e) => setSxField("side_block_width_pct", parseFloat(e.target.value))} className="w-full mt-1 accent-[#7B2CBF]" data-testid="sx-block-width" />
          </label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <p className="text-xs font-bold text-[#0B1D3A]/70">ALUNOS (esquerda)</p>
              <label className="block text-xs">Distância do topo: <b>{sx.side_alunos_top_pct ?? 5}%</b>
                <input type="range" min="0" max="60" step="0.5" value={sx.side_alunos_top_pct ?? 5} onChange={(e) => setSxField("side_alunos_top_pct", parseFloat(e.target.value))} className="w-full accent-[#2D9C5A]" data-testid="sx-alunos-top" />
              </label>
              <label className="block text-xs">Distância da esquerda: <b>{sx.side_alunos_left_pct ?? 3}%</b>
                <input type="range" min="0" max="40" step="0.5" value={sx.side_alunos_left_pct ?? 3} onChange={(e) => setSxField("side_alunos_left_pct", parseFloat(e.target.value))} className="w-full accent-[#2D9C5A]" data-testid="sx-alunos-left" />
              </label>
            </div>
            <div className="space-y-2">
              <p className="text-xs font-bold text-[#0B1D3A]/70">DOCENTES (direita)</p>
              <label className="block text-xs">Distância do topo: <b>{sx.side_docentes_top_pct ?? 5}%</b>
                <input type="range" min="0" max="60" step="0.5" value={sx.side_docentes_top_pct ?? 5} onChange={(e) => setSxField("side_docentes_top_pct", parseFloat(e.target.value))} className="w-full accent-[#7C3AED]" data-testid="sx-docentes-top" />
              </label>
              <label className="block text-xs">Distância da direita: <b>{sx.side_docentes_right_pct ?? 3}%</b>
                <input type="range" min="0" max="40" step="0.5" value={sx.side_docentes_right_pct ?? 3} onChange={(e) => setSxField("side_docentes_right_pct", parseFloat(e.target.value))} className="w-full accent-[#7C3AED]" data-testid="sx-docentes-right" />
              </label>
            </div>
            <div className="space-y-2">
              <p className="text-xs font-bold text-[#0B1D3A]/70">CENTRO (coluna central)</p>
              <label className="block text-xs">Distância do topo: <b>{sx.side_centro_top_pct ?? 42}%</b>
                <input type="range" min="0" max="80" step="0.5" value={sx.side_centro_top_pct ?? 42} onChange={(e) => setSxField("side_centro_top_pct", parseFloat(e.target.value))} className="w-full accent-[#D4A017]" data-testid="sx-centro-top" />
              </label>
              <label className="block text-xs">Largura da coluna: <b>{sx.side_centro_width_pct ?? 24}%</b>
                <input type="range" min="10" max="50" step="0.5" value={sx.side_centro_width_pct ?? 24} onChange={(e) => setSxField("side_centro_width_pct", parseFloat(e.target.value))} className="w-full accent-[#D4A017]" data-testid="sx-centro-width" />
              </label>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-2">
          <div className="rounded-xl bg-[#F8FAFC] p-4 space-y-2 border border-[#0B1D3A]/5">
            <p className="text-sm font-bold text-[#0B1D3A] flex items-center gap-1.5"><GraduationCap size={15} /> Badge ALUNOS (esquerda)</p>
            <div className="grid grid-cols-2 gap-2">
              <label className="text-xs font-semibold">Título (PT)
                <input value={sx.side_alunos_title_pt || ""} onChange={(e) => setSxField("side_alunos_title_pt", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-alunos-title-pt" placeholder="Alunos" />
              </label>
              <label className="text-xs font-semibold">Title (EN)
                <input value={sx.side_alunos_title_en || ""} onChange={(e) => setSxField("side_alunos_title_en", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-alunos-title-en" placeholder="Students" />
              </label>
              <label className="text-xs font-semibold">Cor
                <ColorSelect value={sx.side_alunos_badge_color || "mix_green"} onChange={(v) => setSxField("side_alunos_badge_color", v)} testId="sx-alunos-color" className={inputCls + " mt-1"} />
              </label>
              <label className="text-xs font-semibold">Ícone
                <select value={sx.side_alunos_badge_icon || "graduation"} onChange={(e) => setSxField("side_alunos_badge_icon", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-alunos-icon">
                  <option value="">Sem ícone</option>
                  {BUTTON_ICON_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </label>
              <label className="text-xs font-semibold">Forma
                <select value={sx.side_alunos_badge_format || "pill"} onChange={(e) => setSxField("side_alunos_badge_format", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-alunos-format">
                  {BUTTON_FORMATS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </label>
              <label className="text-xs font-semibold">Efeito
                <select value={sx.side_alunos_badge_effect || "none"} onChange={(e) => setSxField("side_alunos_badge_effect", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-alunos-effect">
                  {BUTTON_EFFECTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </label>
              <label className="text-xs font-semibold col-span-2">Transparência: <b>{sx.side_alunos_badge_opacity ?? 100}%</b>
                <input type="range" min="20" max="100" step="5" value={sx.side_alunos_badge_opacity ?? 100} onChange={(e) => setSxField("side_alunos_badge_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" data-testid="sx-alunos-opacity" />
              </label>
              <div className="col-span-2 rounded-lg bg-white border border-[#0B1D3A]/10 p-2.5 space-y-2">
                <label className="text-xs font-bold flex items-center gap-2"><input type="checkbox" checked={sx.side_alunos_badge_ring_enabled === true} onChange={(e) => setSxField("side_alunos_badge_ring_enabled", e.target.checked)} data-testid="sx-alunos-ring-enabled" /> Anel/círculo à volta do ícone</label>
                {sx.side_alunos_badge_ring_enabled && (
                  <div className="grid grid-cols-2 gap-2">
                    <label className="text-xs font-semibold">Cor<ColorField value={sx.side_alunos_badge_ring_color || "#FFFFFF"} onChange={(e) => setSxField("side_alunos_badge_ring_color", e.target.value)} className="w-full mt-1 h-8 rounded border border-[#0B1D3A]/15" data-testid="sx-alunos-ring-color" /></label>
                    <label className="text-xs font-semibold">Espessura: <b>{sx.side_alunos_badge_ring_thickness ?? 2}px</b><input type="range" min="1" max="8" value={sx.side_alunos_badge_ring_thickness ?? 2} onChange={(e) => setSxField("side_alunos_badge_ring_thickness", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" /></label>
                    <label className="text-xs font-semibold">Tamanho: <b>{sx.side_alunos_badge_ring_size ?? 40}px</b><input type="range" min="28" max="64" value={sx.side_alunos_badge_ring_size ?? 40} onChange={(e) => setSxField("side_alunos_badge_ring_size", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" /></label>
                    <label className="text-xs font-semibold">Opacidade: <b>{sx.side_alunos_badge_ring_opacity ?? 70}%</b><input type="range" min="10" max="100" step="5" value={sx.side_alunos_badge_ring_opacity ?? 70} onChange={(e) => setSxField("side_alunos_badge_ring_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" /></label>
                    <label className="text-xs font-semibold col-span-2">Animação
                      <select value={sx.side_alunos_badge_ring_anim || "none"} onChange={(e) => setSxField("side_alunos_badge_ring_anim", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-alunos-ring-anim">
                        <option value="none">Sem animação</option><option value="pulse">Pulsar</option><option value="spin">Rodar (tracejado)</option><option value="glow">Brilho</option>
                      </select>
                    </label>
                    <label className="text-xs font-semibold col-span-2">Margem do anel (espaço até ao bordo): <b>{sx.side_alunos_badge_ring_margin ?? 10}px</b><input type="range" min="0" max="30" value={sx.side_alunos_badge_ring_margin ?? 10} onChange={(e) => setSxField("side_alunos_badge_ring_margin", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" data-testid="sx-alunos-ring-margin" /></label>
                  </div>
                )}
              </div>
              <label className="text-xs font-semibold col-span-2">Inclinação do badge: <b>{sx.side_alunos_badge_tilt ?? 0}°</b>
                <input type="range" min="-20" max="20" step="1" value={sx.side_alunos_badge_tilt ?? 0} onChange={(e) => setSxField("side_alunos_badge_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" data-testid="sx-alunos-tilt" />
              </label>
              <label className="text-xs font-semibold col-span-2 flex items-center gap-2"><input type="checkbox" checked={sx.side_alunos_badge_shadow !== false} onChange={(e) => setSxField("side_alunos_badge_shadow", e.target.checked)} data-testid="sx-alunos-shadow" /> Sombra no badge</label>
              <label className="text-xs font-semibold col-span-2 flex items-center gap-2"><input type="checkbox" checked={sx.side_alunos_badge_visible !== false} onChange={(e) => setSxField("side_alunos_badge_visible", e.target.checked)} data-testid="sx-alunos-badge-visible" /> Badge visível</label>
              <label className="text-xs font-semibold">Cor da caixa<ColorField value={sx.side_alunos_box_color || sx.side_box_color || "#FFFFFF"} onChange={(e) => setSxField("side_alunos_box_color", e.target.value)} className="w-full mt-1 h-8 rounded border border-[#0B1D3A]/15" data-testid="sx-alunos-box-color" /></label>
              <label className="text-xs font-semibold">Transparência da caixa: <b>{sx.side_alunos_box_opacity ?? sx.side_box_opacity ?? 85}%</b><input type="range" min="0" max="100" step="5" value={sx.side_alunos_box_opacity ?? sx.side_box_opacity ?? 85} onChange={(e) => setSxField("side_alunos_box_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" data-testid="sx-alunos-box-opacity" /></label>
            </div>
          </div>
          <div className="rounded-xl bg-[#F8FAFC] p-4 space-y-2 border border-[#0B1D3A]/5">
            <p className="text-sm font-bold text-[#0B1D3A] flex items-center gap-1.5"><Users size={15} /> Badge DOCENTES (direita)</p>
            <div className="grid grid-cols-2 gap-2">
              <label className="text-xs font-semibold">Título (PT)
                <input value={sx.side_docentes_title_pt || ""} onChange={(e) => setSxField("side_docentes_title_pt", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-docentes-title-pt" placeholder="Docentes" />
              </label>
              <label className="text-xs font-semibold">Title (EN)
                <input value={sx.side_docentes_title_en || ""} onChange={(e) => setSxField("side_docentes_title_en", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-docentes-title-en" placeholder="Teachers" />
              </label>
              <label className="text-xs font-semibold">Cor
                <ColorSelect value={sx.side_docentes_badge_color || "mix_purple"} onChange={(v) => setSxField("side_docentes_badge_color", v)} testId="sx-docentes-color" className={inputCls + " mt-1"} />
              </label>
              <label className="text-xs font-semibold">Ícone
                <select value={sx.side_docentes_badge_icon || "graduation"} onChange={(e) => setSxField("side_docentes_badge_icon", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-docentes-icon">
                  <option value="">Sem ícone</option>
                  {BUTTON_ICON_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </label>
              <label className="text-xs font-semibold">Forma
                <select value={sx.side_docentes_badge_format || "pill"} onChange={(e) => setSxField("side_docentes_badge_format", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-docentes-format">
                  {BUTTON_FORMATS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </label>
              <label className="text-xs font-semibold">Efeito
                <select value={sx.side_docentes_badge_effect || "none"} onChange={(e) => setSxField("side_docentes_badge_effect", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-docentes-effect">
                  {BUTTON_EFFECTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </label>
              <label className="text-xs font-semibold col-span-2">Transparência: <b>{sx.side_docentes_badge_opacity ?? 100}%</b>
                <input type="range" min="20" max="100" step="5" value={sx.side_docentes_badge_opacity ?? 100} onChange={(e) => setSxField("side_docentes_badge_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#7C3AED]" data-testid="sx-docentes-opacity" />
              </label>
              <div className="col-span-2 rounded-lg bg-white border border-[#0B1D3A]/10 p-2.5 space-y-2">
                <label className="text-xs font-bold flex items-center gap-2"><input type="checkbox" checked={sx.side_docentes_badge_ring_enabled === true} onChange={(e) => setSxField("side_docentes_badge_ring_enabled", e.target.checked)} data-testid="sx-docentes-ring-enabled" /> Anel/círculo à volta do ícone</label>
                {sx.side_docentes_badge_ring_enabled && (
                  <div className="grid grid-cols-2 gap-2">
                    <label className="text-xs font-semibold">Cor<ColorField value={sx.side_docentes_badge_ring_color || "#FFFFFF"} onChange={(e) => setSxField("side_docentes_badge_ring_color", e.target.value)} className="w-full mt-1 h-8 rounded border border-[#0B1D3A]/15" data-testid="sx-docentes-ring-color" /></label>
                    <label className="text-xs font-semibold">Espessura: <b>{sx.side_docentes_badge_ring_thickness ?? 2}px</b><input type="range" min="1" max="8" value={sx.side_docentes_badge_ring_thickness ?? 2} onChange={(e) => setSxField("side_docentes_badge_ring_thickness", parseInt(e.target.value, 10))} className="w-full accent-[#7C3AED]" /></label>
                    <label className="text-xs font-semibold">Tamanho: <b>{sx.side_docentes_badge_ring_size ?? 40}px</b><input type="range" min="28" max="64" value={sx.side_docentes_badge_ring_size ?? 40} onChange={(e) => setSxField("side_docentes_badge_ring_size", parseInt(e.target.value, 10))} className="w-full accent-[#7C3AED]" /></label>
                    <label className="text-xs font-semibold">Opacidade: <b>{sx.side_docentes_badge_ring_opacity ?? 70}%</b><input type="range" min="10" max="100" step="5" value={sx.side_docentes_badge_ring_opacity ?? 70} onChange={(e) => setSxField("side_docentes_badge_ring_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#7C3AED]" /></label>
                    <label className="text-xs font-semibold col-span-2">Animação
                      <select value={sx.side_docentes_badge_ring_anim || "none"} onChange={(e) => setSxField("side_docentes_badge_ring_anim", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-docentes-ring-anim">
                        <option value="none">Sem animação</option><option value="pulse">Pulsar</option><option value="spin">Rodar (tracejado)</option><option value="glow">Brilho</option>
                      </select>
                    </label>
                    <label className="text-xs font-semibold col-span-2">Margem do anel (espaço até ao bordo): <b>{sx.side_docentes_badge_ring_margin ?? 10}px</b><input type="range" min="0" max="30" value={sx.side_docentes_badge_ring_margin ?? 10} onChange={(e) => setSxField("side_docentes_badge_ring_margin", parseInt(e.target.value, 10))} className="w-full accent-[#7C3AED]" data-testid="sx-docentes-ring-margin" /></label>
                  </div>
                )}
              </div>
              <label className="text-xs font-semibold col-span-2">Inclinação do badge: <b>{sx.side_docentes_badge_tilt ?? 0}°</b>
                <input type="range" min="-20" max="20" step="1" value={sx.side_docentes_badge_tilt ?? 0} onChange={(e) => setSxField("side_docentes_badge_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#7C3AED]" data-testid="sx-docentes-tilt" />
              </label>
              <label className="text-xs font-semibold col-span-2 flex items-center gap-2"><input type="checkbox" checked={sx.side_docentes_badge_shadow !== false} onChange={(e) => setSxField("side_docentes_badge_shadow", e.target.checked)} data-testid="sx-docentes-shadow" /> Sombra no badge</label>
              <label className="text-xs font-semibold col-span-2 flex items-center gap-2"><input type="checkbox" checked={sx.side_docentes_badge_visible !== false} onChange={(e) => setSxField("side_docentes_badge_visible", e.target.checked)} data-testid="sx-docentes-badge-visible" /> Badge visível</label>
              <label className="text-xs font-semibold">Cor da caixa<ColorField value={sx.side_docentes_box_color || sx.side_box_color || "#FFFFFF"} onChange={(e) => setSxField("side_docentes_box_color", e.target.value)} className="w-full mt-1 h-8 rounded border border-[#0B1D3A]/15" data-testid="sx-docentes-box-color" /></label>
              <label className="text-xs font-semibold">Transparência da caixa: <b>{sx.side_docentes_box_opacity ?? sx.side_box_opacity ?? 85}%</b><input type="range" min="0" max="100" step="5" value={sx.side_docentes_box_opacity ?? sx.side_box_opacity ?? 85} onChange={(e) => setSxField("side_docentes_box_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#2D9C5A]" data-testid="sx-docentes-box-opacity" /></label>
            </div>
          </div>
        </div>
        <div className="rounded-xl bg-[#EAF3FF] border border-[#2563EB]/25 p-4 space-y-2 mt-2">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <p className="text-sm font-bold text-[#0B1D3A] flex items-center gap-1.5"><Sparkles size={15} /> Bloco GERAL (abaixo dos Alunos)</p>
            <label className="text-xs font-semibold flex items-center gap-2"><input type="checkbox" checked={sx.side_geral_enabled !== false} onChange={(e) => setSxField("side_geral_enabled", e.target.checked)} data-testid="sx-geral-enabled" /> Mostrar bloco</label>
          </div>
          <p className="text-xs text-[#0B1D3A]/55">Botões lado a lado. As configurações são iguais às dos outros blocos. Define no formulário abaixo o grupo <b>Geral</b> para adicionar botões.</p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            <label className="text-xs font-semibold">Botões por linha
              <select value={sx.side_geral_cols ?? 2} onChange={(e) => setSxField("side_geral_cols", parseInt(e.target.value, 10))} className={inputCls + " mt-1"} data-testid="sx-geral-cols">
                <option value={1}>1 (empilhados)</option><option value={2}>2 (lado a lado)</option><option value={3}>3</option>
              </select>
            </label>
            <label className="text-xs font-semibold">Largura do botão (px)
              <input type="number" min="0" value={sx.side_geral_btn_width ?? 0} onChange={(e) => setSxField("side_geral_btn_width", parseInt(e.target.value, 10) || 0)} className={inputCls + " mt-1"} data-testid="sx-geral-btn-width" placeholder="0 = automático" />
              <span className="block text-[10px] text-[#0B1D3A]/45 font-normal">0 = automático (preenche a coluna). Se definido, os botões ficam com esta largura fixa.</span>
            </label>
            <label className="text-xs font-semibold">Altura do botão (px)
              <input type="number" min="0" value={sx.side_geral_btn_height ?? 0} onChange={(e) => setSxField("side_geral_btn_height", parseInt(e.target.value, 10) || 0)} className={inputCls + " mt-1"} data-testid="sx-geral-btn-height" placeholder="0 = automático" />
              <span className="block text-[10px] text-[#0B1D3A]/45 font-normal">0 = automático (ajusta ao conteúdo).</span>
            </label>
            <label className="text-xs font-semibold">Título (PT)
              <input value={sx.side_geral_title_pt || ""} onChange={(e) => setSxField("side_geral_title_pt", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-geral-title-pt" placeholder="Geral" />
            </label>
            <label className="text-xs font-semibold">Title (EN)
              <input value={sx.side_geral_title_en || ""} onChange={(e) => setSxField("side_geral_title_en", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-geral-title-en" placeholder="General" />
            </label>
            <label className="text-xs font-semibold">Cor
              <ColorSelect value={sx.side_geral_badge_color || "mix_blue"} onChange={(v) => setSxField("side_geral_badge_color", v)} testId="sx-geral-color" className={inputCls + " mt-1"} />
            </label>
            <label className="text-xs font-semibold">Ícone
              <select value={sx.side_geral_badge_icon || "sparkles"} onChange={(e) => setSxField("side_geral_badge_icon", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-geral-icon">
                <option value="">Sem ícone</option>
                {BUTTON_ICON_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
              </select>
            </label>
            <label className="text-xs font-semibold">Forma
              <select value={sx.side_geral_badge_format || "pill"} onChange={(e) => setSxField("side_geral_badge_format", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-geral-format">
                {BUTTON_FORMATS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
              </select>
            </label>
            <label className="text-xs font-semibold">Efeito
              <select value={sx.side_geral_badge_effect || "none"} onChange={(e) => setSxField("side_geral_badge_effect", e.target.value)} className={inputCls + " mt-1"} data-testid="sx-geral-effect">
                {BUTTON_EFFECTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
              </select>
            </label>
            <label className="text-xs font-semibold">Transparência: <b>{sx.side_geral_badge_opacity ?? 100}%</b>
              <input type="range" min="20" max="100" step="5" value={sx.side_geral_badge_opacity ?? 100} onChange={(e) => setSxField("side_geral_badge_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#2563EB]" data-testid="sx-geral-opacity" />
            </label>
          </div>
          <div className="rounded-lg bg-white border border-[#0B1D3A]/10 p-2.5 space-y-2">
            <label className="text-xs font-bold flex items-center gap-2"><input type="checkbox" checked={sx.side_geral_badge_ring_enabled === true} onChange={(e) => setSxField("side_geral_badge_ring_enabled", e.target.checked)} data-testid="sx-geral-ring-enabled" /> Anel/círculo à volta do ícone</label>
            {sx.side_geral_badge_ring_enabled && (
              <div className="grid grid-cols-2 gap-2">
                <label className="text-xs font-semibold">Cor<ColorField value={sx.side_geral_badge_ring_color || "#FFFFFF"} onChange={(e) => setSxField("side_geral_badge_ring_color", e.target.value)} className="w-full mt-1 h-8 rounded border border-[#0B1D3A]/15" /></label>
                <label className="text-xs font-semibold">Espessura: <b>{sx.side_geral_badge_ring_thickness ?? 2}px</b><input type="range" min="1" max="8" value={sx.side_geral_badge_ring_thickness ?? 2} onChange={(e) => setSxField("side_geral_badge_ring_thickness", parseInt(e.target.value, 10))} className="w-full accent-[#2563EB]" /></label>
                <label className="text-xs font-semibold">Tamanho: <b>{sx.side_geral_badge_ring_size ?? 40}px</b><input type="range" min="28" max="64" value={sx.side_geral_badge_ring_size ?? 40} onChange={(e) => setSxField("side_geral_badge_ring_size", parseInt(e.target.value, 10))} className="w-full accent-[#2563EB]" /></label>
                <label className="text-xs font-semibold">Opacidade: <b>{sx.side_geral_badge_ring_opacity ?? 70}%</b><input type="range" min="10" max="100" step="5" value={sx.side_geral_badge_ring_opacity ?? 70} onChange={(e) => setSxField("side_geral_badge_ring_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#2563EB]" /></label>
                <label className="text-xs font-semibold col-span-2">Animação
                  <select value={sx.side_geral_badge_ring_anim || "none"} onChange={(e) => setSxField("side_geral_badge_ring_anim", e.target.value)} className={inputCls + " mt-1"}>
                    <option value="none">Sem animação</option><option value="pulse">Pulsar</option><option value="spin">Rodar (tracejado)</option><option value="glow">Brilho</option>
                  </select>
                </label>
                <label className="text-xs font-semibold col-span-2">Margem do anel: <b>{sx.side_geral_badge_ring_margin ?? 10}px</b><input type="range" min="0" max="30" value={sx.side_geral_badge_ring_margin ?? 10} onChange={(e) => setSxField("side_geral_badge_ring_margin", parseInt(e.target.value, 10))} className="w-full accent-[#2563EB]" /></label>
              </div>
            )}
          </div>
          <label className="text-xs font-semibold block">Inclinação do badge: <b>{sx.side_geral_badge_tilt ?? 0}°</b>
            <input type="range" min="-20" max="20" step="1" value={sx.side_geral_badge_tilt ?? 0} onChange={(e) => setSxField("side_geral_badge_tilt", parseInt(e.target.value, 10))} className="w-full accent-[#2563EB]" data-testid="sx-geral-tilt" />
          </label>
          <label className="text-xs font-semibold flex items-center gap-2"><input type="checkbox" checked={sx.side_geral_badge_shadow !== false} onChange={(e) => setSxField("side_geral_badge_shadow", e.target.checked)} data-testid="sx-geral-shadow" /> Sombra no badge</label>
          <label className="text-xs font-semibold flex items-center gap-2"><input type="checkbox" checked={sx.side_geral_badge_visible !== false} onChange={(e) => setSxField("side_geral_badge_visible", e.target.checked)} data-testid="sx-geral-badge-visible" /> Badge visível</label>
          <div className="grid grid-cols-2 gap-2">
            <label className="text-xs font-semibold">Cor da caixa<ColorField value={sx.side_geral_box_color || sx.side_box_color || "#FFFFFF"} onChange={(e) => setSxField("side_geral_box_color", e.target.value)} className="w-full mt-1 h-8 rounded border border-[#0B1D3A]/15" data-testid="sx-geral-box-color" /></label>
            <label className="text-xs font-semibold">Transparência da caixa: <b>{sx.side_geral_box_opacity ?? sx.side_box_opacity ?? 85}%</b><input type="range" min="0" max="100" step="5" value={sx.side_geral_box_opacity ?? sx.side_box_opacity ?? 85} onChange={(e) => setSxField("side_geral_box_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#2563EB]" data-testid="sx-geral-box-opacity" /></label>
          </div>
        </div>
        <button onClick={saveSx} className="bg-[#005F73] text-white rounded-lg font-bold inline-flex items-center gap-2 px-5 py-2.5" data-testid="sx-save-btn">
          <Save size={16} /> Guardar caixas e badges
        </button>
      </div>


      <form ref={formRef} onSubmit={submit} className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-8 space-y-4" data-testid="side-button-form">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <label className="text-sm font-semibold">Grupo (localização)
            <select value={form.group} onChange={(e) => set("group", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-group">
              <option value="alunos">Alunos — canto superior esquerdo</option>
              <option value="docentes">Docentes — canto superior direito</option>
              <option value="centro">Centro — coluna central</option>
              <option value="geral">Geral — abaixo do bloco Alunos (lado a lado)</option>
            </select>
          </label>
          <label className="text-sm font-semibold">Tamanho
            <select value={form.size} onChange={(e) => set("size", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-size">
              {SIZES.map((s) => <option key={s.v} value={s.v}>{s.label}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold">Ordem
            <input type="number" value={form.order} onChange={(e) => set("order", parseInt(e.target.value) || 0)} className={`${inputCls} mt-1`} data-testid="side-order" />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm font-semibold">Largura manual (px)
            <input type="number" min="0" value={form.btn_width || 0} onChange={(e) => set("btn_width", parseInt(e.target.value) || 0)} className={`${inputCls} mt-1`} data-testid="side-btn-width" />
            <span className="block text-[10px] text-[#0B1D3A]/50 font-normal">0 = automático (segue o "Tamanho")</span>
          </label>
          <label className="text-sm font-semibold">Altura manual (px)
            <input type="number" min="0" value={form.btn_height || 0} onChange={(e) => set("btn_height", parseInt(e.target.value) || 0)} className={`${inputCls} mt-1`} data-testid="side-btn-height" />
            <span className="block text-[10px] text-[#0B1D3A]/50 font-normal">0 = automático</span>
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm font-semibold">Título (PT)
            <input value={form.label_pt} onChange={(e) => set("label_pt", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-label-pt" placeholder="Sou aluno e quero treinar" />
          </label>
          <label className="text-sm font-semibold">Title (EN)
            <input value={form.label_en} onChange={(e) => set("label_en", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-label-en" />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm font-semibold">Subtítulo (PT)
            <input value={form.subtitle_pt} onChange={(e) => set("subtitle_pt", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-subtitle-pt" />
          </label>
          <label className="text-sm font-semibold">Subtitle (EN)
            <input value={form.subtitle_en} onChange={(e) => set("subtitle_en", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-subtitle-en" />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm font-semibold">Tamanho do título (PT): <b>{form.title_size ? `${form.title_size}px` : "auto"}</b>
            <input type="range" min="0" max="40" value={form.title_size || 0} onChange={(e) => set("title_size", parseInt(e.target.value, 10))} className="w-full mt-1 accent-[#2D9C5A]" data-testid="side-title-size" />
            <span className="block text-[10px] text-[#0B1D3A]/50 font-normal">0 = automático (segue o "Tamanho")</span>
          </label>
          <label className="text-sm font-semibold">Tamanho do título (EN): <b>{form.title_size_en ? `${form.title_size_en}px` : "auto"}</b>
            <input type="range" min="0" max="40" value={form.title_size_en || 0} onChange={(e) => set("title_size_en", parseInt(e.target.value, 10))} className="w-full mt-1 accent-[#005F73]" data-testid="side-title-size-en" />
            <span className="block text-[10px] text-[#0B1D3A]/50 font-normal">0 = automático · independente do PT</span>
          </label>
          <label className="text-sm font-semibold">Tamanho do subtítulo: <b>{form.subtitle_size ? `${form.subtitle_size}px` : "auto"}</b>
            <input type="range" min="0" max="28" value={form.subtitle_size || 0} onChange={(e) => set("subtitle_size", parseInt(e.target.value, 10))} className="w-full mt-1 accent-[#2D9C5A]" data-testid="side-subtitle-size" />
            <span className="block text-[10px] text-[#0B1D3A]/50 font-normal">0 = automático</span>
          </label>
          <label className="text-sm font-semibold">Tipo de letra (título)
            <select value={form.title_font || ""} onChange={(e) => set("title_font", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-title-font">
              {FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold">Tipo de letra (subtítulo)
            <select value={form.subtitle_font || ""} onChange={(e) => set("subtitle_font", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-subtitle-font">
              {FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <label className="text-sm font-semibold">Cor
            <ColorSelect value={form.color} onChange={(v) => set("color", v)} testId="side-color" className={`${inputCls} mt-1`} />
          </label>
          <label className="text-sm font-semibold">Formato (forma)
            <select value={form.format} onChange={(e) => set("format", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-format">
              {BUTTON_FORMATS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold">Efeito
            <select value={form.effect} onChange={(e) => set("effect", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-effect">
              {BUTTON_EFFECTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold">Ícone
            <select value={form.icon || ""} onChange={(e) => set("icon", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-icon">
              <option value="">Sem ícone</option>
              {BUTTON_ICON_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
          <label className="text-sm font-semibold">Tipo de link
            <select value={form.link_type} onChange={(e) => set("link_type", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-link-type">
              <option value="internal">Página interna</option>
              <option value="external">Link externo (URL)</option>
            </select>
          </label>
          {form.link_type === "internal" ? (
            <label className="text-sm font-semibold md:col-span-2">Página de destino
              <select value={form.link_url} onChange={(e) => set("link_url", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-link-internal">
                {INTERNAL_ROUTES.map((r) => <option key={r.v} value={r.v}>{r.label}</option>)}
                {!INTERNAL_ROUTES.some((r) => r.v === form.link_url) && <option value={form.link_url}>{form.link_url}</option>}
              </select>
            </label>
          ) : (
            <label className="text-sm font-semibold md:col-span-2">URL externo (abre em novo separador)
              <input value={form.link_url} onChange={(e) => set("link_url", e.target.value)} className={`${inputCls} mt-1`} data-testid="side-link-external" placeholder="https://exemplo.com" />
            </label>
          )}
        </div>

        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 text-sm font-semibold">
            <input type="checkbox" checked={!!form.active} onChange={(e) => set("active", e.target.checked)} data-testid="side-active" /> Ativo
          </label>
        </div>

        <div className="flex gap-2">
          <button type="submit" className="bg-[#0B1D3A] text-white rounded-lg font-bold inline-flex items-center gap-2 px-5 py-2.5" data-testid="side-submit-btn">
            {editingId ? <Save size={16} /> : <Plus size={16} />} {editingId ? "Atualizar botão" : "Adicionar botão"}
          </button>
          {editingId && <button type="button" onClick={reset} className="inline-flex items-center gap-1 px-4 py-2.5 rounded-lg bg-[#0B1D3A]/5 text-[#0B1D3A]"><X size={16} /> Cancelar</button>}
        </div>
      </form>

      <GroupTable group="alunos" label="Alunos (canto superior esquerdo)" Icon={GraduationCap} />
      <GroupTable group="docentes" label="Docentes (canto superior direito)" Icon={Users} />
      <GroupTable group="centro" label="Centro (coluna central)" Icon={Sparkles} />
      <GroupTable group="geral" label="Geral (abaixo dos Alunos · lado a lado)" Icon={Sparkles} />
    </div>
  );
}
