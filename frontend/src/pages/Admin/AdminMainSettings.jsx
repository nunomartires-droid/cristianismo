import React, { useEffect, useState, useRef } from "react";
import api from "../../lib/api";
import { useApp } from "../../contexts/AppContext";
import { toast } from "sonner";
import { SlidersHorizontal, Save, Plus, Trash2, Upload, Image as ImageIcon, RotateCcw } from "lucide-react";
import MainHero, { MAIN_HERO_DEFAULTS } from "../../components/MainHero";
import { localizeForBr } from "../../contexts/AppContext";
import ColorField from "../../components/ColorField";
import { BUTTON_ICONS } from "../../lib/buttonIcons";
import AdminBackgroundSection from "../../components/admin/AdminBackgroundSection";
import AdminMainExtraSection from "../../components/admin/AdminMainExtraSection";
import RichTextEditor from "../../components/RichTextEditor";

const NEW_OVERLAY = { enabled: true, image_path: "", image_path_en: "", fit: "cover", position: "center", blend: "normal", blur: 0, opacity: 100, zoom: 1, ken_burns: false, parallax: false, anim_mode: "static", delay: 0, fade: 1, visible: 3, interval: 3 };

const FONTS = [
  { v: "dosis", label: "Dosis (tema Olimpíada — títulos)" },
  { v: "lexend", label: "Lexend (tema Olimpíada — texto)" },
  { v: "anton", label: "Anton (condensada)" },
  { v: "chango", label: "Chango (logo X-MATHS)" },
  { v: "bagel", label: "Bagel Fat One (arredondada)" },
  { v: "sniglet", label: "Sniglet (arredondada)" },
  { v: "baloo", label: "Baloo 2 (arredondada)" },
  { v: "arialround", label: "Arial Rounded" },
  { v: "arialround-bold", label: "Arial Rounded Bold" },
  { v: "montserrat", label: "Montserrat" },
  { v: "montserrat-black", label: "Montserrat Black" },
  { v: "league", label: "League Spartan Bold" },
  { v: "gotham", label: "Gotham Black" },
  { v: "nunito", label: "Nunito" }, { v: "fredoka", label: "Fredoka" }, { v: "outfit", label: "Outfit" },
  { v: "manrope", label: "Manrope" }, { v: "luckiest", label: "Luckiest Guy" },
  { v: "chewy", label: "Chewy" }, { v: "comic", label: "Comic Neue" },
];
const EFFECTS = [["none", "Nenhum"], ["float", "Flutuar"], ["pulse", "Pulsar"], ["swing", "Oscilar"], ["glow", "Brilho"], ["shine", "Cintilar"]];
const ALIGNS = [["left", "Esquerda"], ["center", "Centro"], ["right", "Direita"]];
const SHAPES = [["pill", "Pílula"], ["rounded", "Arredondado"], ["rect", "Retângulo"]];
const ACTIONS = [["route", "Página interna"], ["link", "Link / URL"], ["popup", "Popup (vídeo/texto)"], ["diploma_teacher", "Obter diplomas da turma (professor → email)"], ["diploma_student", "Obter diploma (aluno → credenciais)"]];
const ROUTES = [["/", "Início"], ["/train", "Treinar"], ["/compete", "Concurso"], ["/enroll", "Inscrição"], ["/rules", "Regras"], ["/results", "Resultados"], ["/account", "Conta"]];

// Predefined Christmas-theme color presets for band buttons (bg + matching text color)
const BAND_PRESETS = [
  { name: "Verde", bg: "#1B5E3A", color: "#FFFFFF" },
  { name: "Vermelho", bg: "#C1121F", color: "#FFFFFF" },
  { name: "Dourado", bg: "#C8A24B", color: "#0B1D3A" },
  { name: "Azul-petróleo", bg: "#005F73", color: "#FFFFFF" },
  { name: "Azul-céu", bg: "#3B82F6", color: "#FFFFFF" },
  { name: "Roxo", bg: "#6366F1", color: "#FFFFFF" },
  { name: "Amarelo", bg: "#F2B705", color: "#0B1D3A" },
  { name: "Marfim", bg: "#FFFFFF", color: "#0B1D3A" },
];

const inp = "w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 text-sm";
const lbl = "text-xs font-semibold text-[#0B1D3A]/70";
const cf = "w-full mt-1 h-9 rounded-lg border border-[#0B1D3A]/15";

export default function AdminMainSettings() {
  const { settingsRaw: settings, refreshSettings } = useApp();
  const [mh, setMh] = useState(MAIN_HERO_DEFAULTS);
  const [editLang, setEditLang] = useState("pt");
  const [saving, setSaving] = useState(false);
  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  // Background section state (saved to settings_x like the X variant)
  const [form, setForm] = useState(settings);
  const dirty = useRef(new Set());
  const mhLoaded = useRef(false);
  const ptRef = useRef(null);
  const enRef = useRef(null);

  useEffect(() => {
    if (!settings) return;
    if (!mhLoaded.current) {
      setMh({ ...MAIN_HERO_DEFAULTS, ...(settings.main_hero || {}) });
      mhLoaded.current = true;
    }
    setForm((prev) => {
      if (!prev) return settings;
      const merged = { ...settings };
      dirty.current.forEach((k) => { merged[k] = prev[k]; });
      return merged;
    });
  }, [settings]);

  const set = (k, v) => setMh((m) => ({ ...m, [k]: v }));

  // Single localized text input bound to the active edit language (pt/br/en).
  const LT = ({ field, multiline, rows = 3, testid, label = "Texto" }) => (
    <label className={lbl}>{label} ({editLang.toUpperCase()})
      {multiline
        ? <textarea value={mh[`${field}_${editLang}`] || ""} onChange={(e) => set(`${field}_${editLang}`, e.target.value)} className={inp} rows={rows} data-testid={testid} />
        : <input value={mh[`${field}_${editLang}`] || ""} onChange={(e) => set(`${field}_${editLang}`, e.target.value)} className={inp} data-testid={testid} />}
    </label>
  );
  // Localized text input for an array item (buttons/cards/strip) via a setter(i, key, val).
  const LTv = ({ base, item, i, setter, label, multiline, rows = 2, testid }) => {
    const k = `${base}_${editLang}`;
    return (
      <label className={lbl}>{label} ({editLang.toUpperCase()})
        {multiline
          ? <textarea value={item[k] || ""} onChange={(e) => setter(i, k, e.target.value)} className={inp} rows={rows} data-testid={testid} />
          : <input value={item[k] || ""} onChange={(e) => setter(i, k, e.target.value)} className={inp} data-testid={testid} />}
      </label>
    );
  };

  // Localized RICH text editor for an array item (format/align/size). Stores HTML.
  const LTrich = ({ base, item, i, setter, label, testid }) => {
    const k = `${base}_${editLang}`;
    return (
      <label className={lbl}>{label} ({editLang.toUpperCase()})
        <RichTextEditor value={item[k] || ""} onChange={(v) => setter(i, k, v)} testId={testid} />
      </label>
    );
  };

  // Reset all keys matching the given prefixes to MAIN_HERO_DEFAULTS (per-section reset)
  const resetKeys = (prefixes, label) => {
    if (!window.confirm(`Repor "${label}" para as predefinições? Esta ação afeta apenas esta secção e substitui as alterações não guardadas nela.`)) return;
    setMh((m) => {
      const next = { ...m };
      Object.keys(MAIN_HERO_DEFAULTS).forEach((k) => {
        const match = prefixes.some((pre) => (pre.endsWith("_") ? k.startsWith(pre) : (k === pre || k.startsWith(`${pre}_`))));
        if (!match) return;
        const dv = MAIN_HERO_DEFAULTS[k];
        next[k] = dv && typeof dv === "object" ? JSON.parse(JSON.stringify(dv)) : dv;
      });
      return next;
    });
    toast.success(`Secção "${label}" reposta`);
  };
  const resetBtn = (prefixes, label, testId) => (
    <button type="button" onClick={() => resetKeys(prefixes, label)} data-testid={testId} title="Repor predefinições desta secção"
      className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#C1121F] hover:bg-[#C1121F]/10 px-2 py-1 rounded-md transition-colors">
      <RotateCcw size={12} /> Repor
    </button>
  );

  // --- background section helpers ---
  const setF = (k, v) => { dirty.current.add(k); setForm((f) => ({ ...f, [k]: v })); };
  const uploadField = async (file, field) => {
    try {
      const fd = new FormData(); fd.append("file", file);
      const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      dirty.current.add(field);
      setForm((f) => ({ ...f, [field]: data.path }));
      toast.success("Imagem carregada");
    } catch (e) { toast.error("Upload falhou"); }
  };
  const overlays = (form && form.bg_overlays) || [];
  const setOverlay = (idx, key, val) => { dirty.current.add("bg_overlays"); setForm((f) => { const a = [...(f.bg_overlays || [])]; a[idx] = { ...a[idx], [key]: val }; return { ...f, bg_overlays: a }; }); };
  const addOverlay = () => { dirty.current.add("bg_overlays"); setForm((f) => ({ ...f, bg_overlays: [...(f.bg_overlays || []), { ...NEW_OVERLAY }] })); };
  const removeOverlay = (idx) => { dirty.current.add("bg_overlays"); setForm((f) => ({ ...f, bg_overlays: (f.bg_overlays || []).filter((_, i) => i !== idx) })); };
  const dupOverlay = (idx) => { dirty.current.add("bg_overlays"); setForm((f) => { const a = [...(f.bg_overlays || [])]; a.splice(idx + 1, 0, { ...a[idx] }); return { ...f, bg_overlays: a }; }); };
  const moveOverlay = (idx, dir) => { dirty.current.add("bg_overlays"); setForm((f) => { const a = [...(f.bg_overlays || [])]; const j = idx + dir; if (j < 0 || j >= a.length) return f; [a[idx], a[j]] = [a[j], a[idx]]; return { ...f, bg_overlays: a }; }); };
  const uploadOverlay = async (file, idx, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setOverlay(idx, key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
  const applyBgMode = (m) => {
    if (m === "fill_screen") { setF("bg_height_mode", "screen"); setF("bg_fit", "cover"); }
    else if (m === "full_image") { setF("bg_height_mode", "auto"); setF("bg_fit", "cover"); setF("bg_fixed", false); }
    else if (m === "full_height") { setF("bg_height_mode", "screen"); setF("bg_fit", "height"); }
    else if (m === "contain") { setF("bg_height_mode", "screen"); setF("bg_fit", "contain"); }
    else { setF("bg_height_mode", "manual"); setF("bg_fit", "cover"); }
  };
  const Toggle = ({ label, field, icon: Icon, color, testId }) => (
    <div className="flex items-center justify-between rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <div className="flex items-center gap-3">
        <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl" style={{ background: color + "15", color }}><Icon size={20} /></span>
        <p className="font-outfit font-semibold text-[#0B1D3A]">{label}</p>
      </div>
      <button onClick={() => setF(field, !(form && form[field]))} data-testid={testId}
        className={`w-14 h-8 rounded-full transition ${form && form[field] ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}>
        <span className={`absolute top-1 ${form && form[field] ? "left-7" : "left-1"} w-6 h-6 rounded-full bg-white transition-all`} />
      </button>
    </div>
  );
  const BgUploader = ({ label, field, ref_ }) => (
    <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <p className="font-outfit font-semibold text-[#0B1D3A] mb-3 flex items-center gap-2"><ImageIcon size={18} /> {label}</p>
      <div className="flex items-center gap-3">
        <input type="file" accept="image/*" ref={ref_} data-testid={`bg-uploader-${field}`}
          onChange={(e) => e.target.files?.[0] && uploadField(e.target.files[0], field)} className="text-sm" />
        {form && form[field] && (
          <>
            <img src={`${backendUrl}/api/files/${form[field]}`} alt="" className="h-16 w-24 object-cover rounded-lg border" />
            <button onClick={() => setF(field, "")} className="text-xs px-2 py-1 rounded-md bg-red-50 text-red-600">Remover</button>
          </>
        )}
      </div>
    </div>
  );

  const uploadImg = async (file, key) => {
    const fd = new FormData();
    fd.append("file", file);
    try {
      const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      set(key, data.path);
      toast.success("Imagem carregada");
    } catch (e) {
      toast.error("Upload falhou");
    }
  };

  const addBtn = () => setMh((m) => ({
    ...m,
    buttons: [...(m.buttons || []), { id: Date.now().toString(), show: true, label_pt: "Novo botão", label_en: "New button", sub_pt: "", sub_en: "", bg: "#6366F1", color: "#FFFFFF", icon: "book", action: "route", route: "/enroll", link: "", popup_pt: "", popup_en: "", video: "" }],
  }));
  const setBtn = (i, k, v) => setMh((m) => ({ ...m, buttons: (m.buttons || []).map((b, idx) => (idx === i ? { ...b, [k]: v } : b)) }));
  const delBtn = (i) => setMh((m) => ({ ...m, buttons: (m.buttons || []).filter((_, idx) => idx !== i) }));
  const applyPreset = (i, preset) => setMh((m) => ({ ...m, buttons: (m.buttons || []).map((b, idx) => (idx === i ? { ...b, bg: preset.bg, color: preset.color } : b)) }));
  const applyPaletteToAll = () => setMh((m) => ({ ...m, buttons: (m.buttons || []).map((b, idx) => { const p = BAND_PRESETS[idx % BAND_PRESETS.length]; return { ...b, bg: p.bg, color: p.color }; }) }));

  // about cards helpers
  const addCard = () => setMh((m) => ({
    ...m,
    about_cards: [...(m.about_cards || []), { id: Date.now().toString(), show: true, img: "", title_pt: "Novo cartão", title_en: "New card", desc_pt: "", desc_en: "" }],
  }));
  const setCard = (i, k, v) => setMh((m) => ({ ...m, about_cards: (m.about_cards || []).map((card, idx) => (idx === i ? { ...card, [k]: v } : card)) }));
  const delCard = (i) => setMh((m) => ({ ...m, about_cards: (m.about_cards || []).filter((_, idx) => idx !== i) }));
  const uploadCardImg = async (file, i) => {
    const fd = new FormData(); fd.append("file", file);
    try { const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setCard(i, "img", data.path); toast.success("Imagem carregada"); }
    catch (e) { toast.error("Upload falhou"); }
  };

  // info strip helpers
  const addStrip = () => setMh((m) => ({ ...m, strip_items: [...(m.strip_items || []), { id: Date.now().toString(), show: true, icon: "info", title_pt: "Novo título", title_en: "New title", sub_pt: "", sub_en: "" }] }));
  const setStrip = (i, k, v) => setMh((m) => ({ ...m, strip_items: (m.strip_items || []).map((it, idx) => (idx === i ? { ...it, [k]: v } : it)) }));
  const delStrip = (i) => setMh((m) => ({ ...m, strip_items: (m.strip_items || []).filter((_, idx) => idx !== i) }));

  const save = async () => {
    setSaving(true);
    try {
      const payload = { main_hero: mh };
      dirty.current.forEach((k) => { payload[k] = form[k]; });
      await api.put("/admin/settings_x", payload);
      dirty.current = new Set();
      await refreshSettings();
      toast.success("Definições principal guardadas");
    } catch (e) {
      toast.error("Erro ao guardar");
    } finally {
      setSaving(false);
    }
  };

  // Reusable controls for a text element (prefix p, e.g. "top", "l1")
  const TextFields = ({ p, title, multiline, letterColors }) => (
    <div className="rounded-xl bg-white border border-[#0B1D3A]/10 p-4 space-y-3" data-testid={`mh-group-${p}`}>
      <div className="flex items-center justify-between gap-2 font-outfit font-bold text-[#0B1D3A]">
        <span>{title}</span>
        <div className="flex items-center gap-2">
          {resetBtn([`${p}_`], title, `mh-reset-${p}`)}
          <label className="inline-flex items-center gap-1.5 text-xs font-semibold">
            <input type="checkbox" checked={mh[`${p}_show`] !== false} onChange={(e) => set(`${p}_show`, e.target.checked)} data-testid={`mh-${p}-show`} className="h-4 w-4 accent-[#005F73]" /> Mostrar
          </label>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div className="col-span-2">{LT({ field: p, multiline, testid: `mh-${p}-pt` })}</div>
        <label className={lbl}>Fonte<select value={mh[`${p}_font`]} onChange={(e) => set(`${p}_font`, e.target.value)} className={inp}>{FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}</select></label>
        <label className={lbl}>Cor<ColorField value={mh[`${p}_color`]} onChange={(e) => set(`${p}_color`, e.target.value)} className={cf} /></label>
        <label className={lbl}>Tamanho: <b>{mh[`${p}_size`]}px</b><input type="range" min="10" max="96" value={mh[`${p}_size`]} onChange={(e) => set(`${p}_size`, parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid={`mh-${p}-size`} /></label>
        <label className={lbl}>Efeito<select value={mh[`${p}_effect`]} onChange={(e) => set(`${p}_effect`, e.target.value)} className={inp}>{EFFECTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className={lbl}>Alinhamento<select value={mh[`${p}_align`]} onChange={(e) => set(`${p}_align`, e.target.value)} className={inp}>{ALIGNS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className={`${lbl} col-span-2`}>Espaço entre linhas: <b>{(mh[`${p}_lh`] ?? 1.15).toFixed(2)}</b><input type="range" min="0.9" max="2.4" step="0.05" value={mh[`${p}_lh`] ?? 1.15} onChange={(e) => set(`${p}_lh`, parseFloat(e.target.value))} className="w-full accent-[#005F73]" data-testid={`mh-${p}-lh`} /></label>
        <div className="grid grid-cols-2 gap-2">
          <label className={lbl}>Posição X: <b>{mh[`${p}_x`]}px</b><input type="range" min="-200" max="200" value={mh[`${p}_x`]} onChange={(e) => set(`${p}_x`, parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
          <label className={lbl}>Posição Y: <b>{mh[`${p}_y`]}px</b><input type="range" min="-150" max="150" value={mh[`${p}_y`]} onChange={(e) => set(`${p}_y`, parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
        </div>
      </div>
      {letterColors && (() => {
        const text = mh[`${p}_${editLang}`] || "";
        const arr = mh[`${p}_colors_${editLang}`] || [];
        const base = mh[`${p}_color`] || "#000000";
        const setAt = (i, val) => {
          const next = [...arr];
          while (next.length < text.length) next.push("");
          next[i] = val;
          set(`${p}_colors_${editLang}`, next);
        };
        return (
          <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3" data-testid={`mh-${p}-lettercolors`}>
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-[#0B1D3A]/70">Cor por letra ({editLang.toUpperCase()})</span>
              <button type="button" onClick={() => set(`${p}_colors_${editLang}`, [])} className="text-[11px] text-[#C1121F] hover:underline">Limpar (cor única)</button>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {[...text].map((ch, i) => (
                <label key={i} className="flex flex-col items-center gap-0.5">
                  <span className="text-[11px] font-mono text-[#0B1D3A] leading-none">{ch === " " ? "␣" : ch}</span>
                  <input type="color" value={arr[i] && /^#/.test(arr[i]) ? arr[i] : base} onChange={(e) => setAt(i, e.target.value)} className="h-6 w-6 rounded cursor-pointer border border-[#0B1D3A]/15 p-0" data-testid={`mh-${p}-letter-${i}`} />
                </label>
              ))}
            </div>
            <p className="text-[10px] text-[#0B1D3A]/40 mt-1.5">Edita no idioma da pré-visualização. Predefinido como no anexo (verde / vermelho / dourado).</p>
          </div>
        );
      })()}
    </div>
  );

  const ButtonFields = ({ p, title }) => (
    <div className="rounded-xl bg-white border border-[#0B1D3A]/10 p-4 space-y-3" data-testid={`mh-group-${p}`}>
      <div className="flex items-center justify-between gap-2 font-outfit font-bold text-[#0B1D3A]">
        <span>{title}</span>
        <div className="flex items-center gap-2">
          {resetBtn([`${p}_`], title, `mh-reset-${p}`)}
          <label className="inline-flex items-center gap-1.5 text-xs font-semibold">
            <input type="checkbox" checked={mh[`${p}_show`] !== false} onChange={(e) => set(`${p}_show`, e.target.checked)} data-testid={`mh-${p}-show`} className="h-4 w-4 accent-[#005F73]" /> Mostrar
          </label>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-3">
        <div className="col-span-2">{LT({ field: p, testid: `mh-${p}-pt` })}</div>
        <label className={`${lbl} col-span-2`}>Subtítulo ({editLang.toUpperCase()})<input value={mh[`${p}_sub_${editLang}`] || ""} onChange={(e) => set(`${p}_sub_${editLang}`, e.target.value)} className={inp} data-testid={`mh-${p}-sub-pt`} /></label>
        <label className={lbl}>Cor do texto<ColorField value={mh[`${p}_color`]} onChange={(e) => set(`${p}_color`, e.target.value)} className={cf} /></label>
        <label className={lbl}>Cor de fundo<ColorField value={mh[`${p}_bg`]} onChange={(e) => set(`${p}_bg`, e.target.value)} className={cf} /></label>
        <label className={lbl}>Fonte<select value={mh[`${p}_font`]} onChange={(e) => set(`${p}_font`, e.target.value)} className={inp}>{FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}</select></label>
        <label className={lbl}>Forma<select value={mh[`${p}_shape`]} onChange={(e) => set(`${p}_shape`, e.target.value)} className={inp}>{SHAPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className={lbl}>Ícone<select value={mh[`${p}_icon`] || ""} onChange={(e) => set(`${p}_icon`, e.target.value)} className={inp}><option value="">Sem ícone</option>{Object.entries(BUTTON_ICONS).map(([k, val]) => <option key={k} value={k}>{val.label}</option>)}</select></label>
        <label className={lbl}>Efeito<select value={mh[`${p}_effect`]} onChange={(e) => set(`${p}_effect`, e.target.value)} className={inp}>{EFFECTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className={lbl}>Tamanho: <b>{mh[`${p}_size`]}px</b><input type="range" min="11" max="28" value={mh[`${p}_size`]} onChange={(e) => set(`${p}_size`, parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
        <div className="grid grid-cols-2 gap-2">
          <label className={lbl}>Posição X: <b>{mh[`${p}_x`]}px</b><input type="range" min="-200" max="200" value={mh[`${p}_x`]} onChange={(e) => set(`${p}_x`, parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
          <label className={lbl}>Posição Y: <b>{mh[`${p}_y`]}px</b><input type="range" min="-150" max="150" value={mh[`${p}_y`]} onChange={(e) => set(`${p}_y`, parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
        </div>
      </div>
      <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-2">
        <label className={lbl}>Ação ao clicar<select value={mh[`${p}_action`]} onChange={(e) => set(`${p}_action`, e.target.value)} className={inp} data-testid={`mh-${p}-action`}>{ACTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        {mh[`${p}_action`] === "route" && (
          <label className={lbl}>Página de destino<select value={mh[`${p}_route`]} onChange={(e) => set(`${p}_route`, e.target.value)} className={inp}>{ROUTES.map(([v, l]) => <option key={v} value={v}>{l} ({v})</option>)}</select></label>
        )}
        {mh[`${p}_action`] === "link" && (
          <label className={lbl}>Link / URL<input value={mh[`${p}_link`] || ""} onChange={(e) => set(`${p}_link`, e.target.value)} placeholder="https://... ou /pagina" className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>
        )}
        {mh[`${p}_action`] === "popup" && (
          <div className="grid grid-cols-1 gap-2">
            <label className={lbl}>URL de vídeo (YouTube/MP4) — opcional<input value={mh[`${p}_video`] || ""} onChange={(e) => set(`${p}_video`, e.target.value)} placeholder="https://youtu.be/..." className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>
            {LT({ field: `${p}_popup`, multiline: true, rows: 2, label: "Texto do popup" })}
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="space-y-6" data-testid="admin-main-settings">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-3">
          <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-[#0B1D3A] text-white"><SlidersHorizontal size={22} /></span>
          <div>
            <h1 className="font-outfit font-bold text-2xl text-[#0B1D3A]" data-testid="admin-main-settings-title">Definições principal</h1>
            <p className="text-sm text-[#0B1D3A]/55">Bloco principal (hero) da página inicial — controlo independente de cada elemento.</p>
          </div>
        </div>
        <button onClick={save} disabled={saving} data-testid="main-hero-save"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[#005F73] hover:bg-[#0a4f5e] text-white font-bold text-sm transition-colors disabled:opacity-60 shrink-0">
          <Save size={16} /> {saving ? "A guardar..." : "Guardar"}
        </button>
      </div>

      {/* Live preview */}
      <div className="rounded-2xl border border-[#0B1D3A]/10 overflow-hidden" data-testid="main-hero-preview">
        <div className="flex items-center justify-between px-4 py-2 bg-[#0B1D3A]/5">
          <span className="text-xs font-bold text-[#0B1D3A]/45 uppercase tracking-wide">Idioma a editar / pré-visualizar</span>
          <div className="inline-flex rounded-full border border-[#0B1D3A]/15 overflow-hidden text-xs font-bold">
            {[["pt", "PT"], ["br", "BR"], ["en", "EN"]].map(([lg, label]) => (
              <button key={lg} type="button" onClick={() => setEditLang(lg)} data-testid={`mh-preview-lang-${lg}`}
                className={`px-3 py-1 ${editLang === lg ? "bg-[#005F73] text-white" : "bg-white text-[#0B1D3A]/60"}`}>{label}</button>
            ))}
          </div>
        </div>
        <div className="p-6 sm:p-10 bg-[#FBF7EF]">
          <MainHero config={editLang === "br" ? { ...localizeForBr(mh), enabled: true } : { ...mh, enabled: true }} lang={editLang} backendUrl={backendUrl} preview />
        </div>
      </div>

      {/* General controls */}
      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 p-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
        <label className="flex items-center gap-2.5 text-sm font-semibold text-[#0B1D3A]">
          <input type="checkbox" checked={!!mh.enabled} onChange={(e) => set("enabled", e.target.checked)} data-testid="main-hero-enabled" className="h-4 w-4 accent-[#2D9C5A]" />
          Mostrar bloco na página inicial
        </label>
        <label className={lbl}>Largura máxima: <b>{mh.max_width}px</b><input type="range" min="360" max="1100" value={mh.max_width} onChange={(e) => set("max_width", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
      </div>

      {/* Element controls (site order: título superior → linhas 1-3 → texto → botões) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {TextFields({ p: "top", title: "Título superior" })}
        {TextFields({ p: "l1", title: "Título principal — linha 1", letterColors: true })}
        {TextFields({ p: "l2", title: "Título principal — linha 2", letterColors: true })}
        {TextFields({ p: "l3", title: "Título principal — linha 3", letterColors: true })}
        {TextFields({ p: "txt", title: "Texto", multiline: true })}
        {ButtonFields({ p: "b1", title: "Botão 1" })}
        {ButtonFields({ p: "b2", title: "Botão 2" })}
      </div>

      {/* Main hero image (right side, above the band) */}
      <div className="rounded-xl bg-white border border-[#0B1D3A]/10 p-4 space-y-2" data-testid="mh-main-img">
        <div className="flex items-center justify-between">
          <span className="font-outfit font-bold text-sm text-[#0B1D3A]">Imagem principal (ao lado do texto, acima dos botões)</span>
          <div className="flex items-center gap-2">
            {resetBtn(["main_img"], "Imagem principal", "mh-reset-main-img")}
            <label className="inline-flex items-center gap-1.5 text-xs font-semibold"><input type="checkbox" checked={mh.main_img_show !== false} onChange={(e) => set("main_img_show", e.target.checked)} className="h-4 w-4 accent-[#005F73]" /> Mostrar</label>
          </div>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="flex items-center gap-2">
            <label className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-[#0B1D3A]/5 cursor-pointer hover:bg-[#0B1D3A]/10">
              <Upload size={13} /> Imagem (PT)
              <input type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files?.[0] && uploadImg(e.target.files[0], "main_img")} data-testid="mh-main-img-upload" />
            </label>
            {mh.main_img && <img src={`${backendUrl}/api/files/${mh.main_img}`} alt="" className="h-12 w-12 object-contain rounded border" />}
            {mh.main_img && <button type="button" onClick={() => set("main_img", "")} className="text-[10px] px-2 py-1 rounded bg-red-50 text-red-600">Remover</button>}
          </div>
          <div className="flex items-center gap-2">
            <label className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-[#0B1D3A]/5 cursor-pointer hover:bg-[#0B1D3A]/10">
              <Upload size={13} /> Imagem (EN)
              <input type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files?.[0] && uploadImg(e.target.files[0], "main_img_en")} data-testid="mh-main-img-en-upload" />
            </label>
            {mh.main_img_en && <img src={`${backendUrl}/api/files/${mh.main_img_en}`} alt="" className="h-12 w-12 object-contain rounded border" />}
            {mh.main_img_en && <button type="button" onClick={() => set("main_img_en", "")} className="text-[10px] px-2 py-1 rounded bg-red-50 text-red-600">Remover</button>}
          </div>
        </div>
        <p className="text-[11px] text-[#0B1D3A]/50">PT e EN são independentes. Se a imagem EN ficar vazia, é usada a imagem PT como reserva.</p>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label className={lbl}>Largura: <b>{mh.main_img_w}px</b><input type="range" min="120" max="640" value={mh.main_img_w} onChange={(e) => set("main_img_w", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
          <label className={lbl}>Posição X: <b>{mh.main_img_x}px</b><input type="range" min="-200" max="200" value={mh.main_img_x} onChange={(e) => set("main_img_x", parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
          <label className={lbl}>Posição Y: <b>{mh.main_img_y}px</b><input type="range" min="-200" max="200" value={mh.main_img_y} onChange={(e) => set("main_img_y", parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
        </div>
      </div>

      {/* Element controls moved above the main image to match site order */}

      {/* Buttons band + side images */}
      <div className="rounded-2xl bg-[#0B1D3A]/[0.03] border border-[#0B1D3A]/10 p-4 space-y-4" data-testid="mh-band-section">
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <h2 className="font-outfit font-bold text-lg text-[#0B1D3A]">Faixa de botões + imagens laterais</h2>
          <div className="flex items-center gap-3">
            {resetBtn(["band_", "btn_columns", "buttons", "left_img", "right_img"], "Faixa de botões", "mh-reset-band")}
            <label className="inline-flex items-center gap-2 text-sm font-semibold text-[#0B1D3A]">
              <input type="checkbox" checked={!!mh.band_show} onChange={(e) => set("band_show", e.target.checked)} data-testid="mh-band-show" className="h-4 w-4 accent-[#2D9C5A]" />
              Mostrar faixa na página inicial
            </label>
          </div>
        </div>
        <label className={lbl}>Nº de colunas dos botões: <b>{mh.btn_columns}</b><input type="range" min="1" max="4" value={mh.btn_columns} onChange={(e) => set("btn_columns", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-band-columns" /></label>
        <label className={lbl}>Espaço acima da faixa: <b>{mh.band_gap ?? 32}px</b><input type="range" min="0" max="160" value={mh.band_gap ?? 32} onChange={(e) => set("band_gap", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-band-gap" /></label>
        <label className={lbl}>Meio tom dos botões "Visível (sem clique)": <b>{mh.btn_dimmed_opacity ?? 45}%</b>
          <input type="range" min="10" max="90" value={mh.btn_dimmed_opacity ?? 45} onChange={(e) => set("btn_dimmed_opacity", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-band-dimmed-opacity" />
          <span className="block text-[11px] text-[#0B1D3A]/50 mt-0.5">Opacidade aplicada aos botões marcados como "Visível (meio tom, sem clique)" na lista abaixo.</span>
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3" data-testid="mh-band-position">
          <label className={lbl}>Alinhamento da faixa<select value={mh.band_align || "center"} onChange={(e) => set("band_align", e.target.value)} className={inp} data-testid="mh-band-align"><option value="left">Esquerda</option><option value="center">Centro</option><option value="right">Direita</option></select></label>
          <label className={lbl}>Deslocamento horizontal: <b>{mh.band_offset_x ?? 0}px</b><input type="range" min="-200" max="200" value={mh.band_offset_x ?? 0} onChange={(e) => set("band_offset_x", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-band-offset-x" /></label>
          <label className={lbl}>Deslocamento vertical: <b>{mh.band_offset_y ?? 0}px</b><input type="range" min="-100" max="200" value={mh.band_offset_y ?? 0} onChange={(e) => set("band_offset_y", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-band-offset-y" /></label>
        </div>

        {/* side images */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {["left", "right"].map((side) => (
            <div key={side} className="rounded-xl bg-white border border-[#0B1D3A]/10 p-3 space-y-2" data-testid={`mh-img-${side}`}>
              <div className="flex items-center justify-between">
                <span className="font-outfit font-bold text-sm text-[#0B1D3A]">Imagem {side === "left" ? "esquerda" : "direita"}</span>
                <label className="inline-flex items-center gap-1.5 text-xs font-semibold"><input type="checkbox" checked={mh[`${side}_img_show`] !== false} onChange={(e) => set(`${side}_img_show`, e.target.checked)} className="h-4 w-4 accent-[#005F73]" /> Mostrar</label>
              </div>
              <div className="flex items-center gap-2">
                <label className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-[#0B1D3A]/5 cursor-pointer hover:bg-[#0B1D3A]/10">
                  <Upload size={13} /> Carregar
                  <input type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files?.[0] && uploadImg(e.target.files[0], `${side}_img`)} data-testid={`mh-img-${side}-upload`} />
                </label>
                {mh[`${side}_img`] && <img src={`${backendUrl}/api/files/${mh[`${side}_img`]}`} alt="" className="h-10 w-10 object-contain rounded border" />}
                {mh[`${side}_img`] && <button type="button" onClick={() => set(`${side}_img`, "")} className="text-[10px] px-2 py-1 rounded bg-red-50 text-red-600">Remover</button>}
              </div>
              <label className={lbl}>Largura: <b>{mh[`${side}_img_w`]}px</b><input type="range" min="60" max="320" value={mh[`${side}_img_w`]} onChange={(e) => set(`${side}_img_w`, parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
              <div className="grid grid-cols-2 gap-2">
                <label className={lbl}>X: <b>{mh[`${side}_img_x`]}px</b><input type="range" min="-150" max="150" value={mh[`${side}_img_x`]} onChange={(e) => set(`${side}_img_x`, parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
                <label className={lbl}>Y: <b>{mh[`${side}_img_y`]}px</b><input type="range" min="-150" max="150" value={mh[`${side}_img_y`]} onChange={(e) => set(`${side}_img_y`, parseInt(e.target.value, 10))} className="w-full accent-[#C1121F]" /></label>
              </div>
            </div>
          ))}
        </div>

        {/* buttons list (unlimited) */}
        <div className="space-y-3">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <span className="font-outfit font-bold text-sm text-[#0B1D3A]">Botões ({(mh.buttons || []).length})</span>
            <div className="flex items-center gap-2">
              {(mh.buttons || []).length > 0 && (
                <button type="button" onClick={applyPaletteToAll} data-testid="mh-apply-palette-all" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1B5E3A] text-white text-xs font-bold hover:bg-[#16492e]">Aplicar paleta a todos</button>
              )}
              <button type="button" onClick={addBtn} data-testid="mh-add-btn" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#005F73] text-white text-xs font-bold hover:bg-[#024a59]"><Plus size={13} /> Adicionar botão</button>
            </div>
          </div>
          {/* color presets palette */}
          <div className="rounded-xl bg-white border border-[#0B1D3A]/10 p-3" data-testid="mh-band-palette">
            <p className={`${lbl} mb-2`}>Cores predefinidas — clica numa cor dentro de cada botão para a aplicar</p>
            <div className="flex flex-wrap gap-2">
              {BAND_PRESETS.map((p) => (
                <span key={p.name} className="inline-flex items-center gap-1.5 text-[11px] font-semibold px-2 py-1 rounded-full border border-[#0B1D3A]/10">
                  <span className="h-4 w-4 rounded-full border border-[#0B1D3A]/15" style={{ background: p.bg }} />{p.name}
                </span>
              ))}
            </div>
          </div>
          {(mh.buttons || []).length === 0 && <p className="text-xs text-[#0B1D3A]/45">Sem botões. Clica em "Adicionar botão" para criar (sem limite).</p>}
          {(mh.buttons || []).map((b, i) => (
            <div key={b.id || i} className="rounded-xl bg-white border border-[#0B1D3A]/10 p-3 space-y-2" data-testid={`mh-btn-item-${i}`}>
              <div className="flex items-center justify-between">
                <label className="inline-flex items-center gap-2 text-xs font-semibold">
                  Botão {i + 1}
                  <select
                    value={b.state || (b.show === false ? "hidden" : "active")}
                    onChange={(e) => {
                      const v = e.target.value;
                      // Store the new tri-state. Keep `show` in sync so legacy
                      // consumers still get the correct boolean: active/dimmed
                      // are both "visible", only hidden hides.
                      setBtn(i, "state", v);
                      setBtn(i, "show", v !== "hidden");
                    }}
                    className="px-2 py-1 rounded-lg border border-[#0B1D3A]/15 text-xs font-semibold bg-white"
                    data-testid={`mh-btn-${i}-state`}
                  >
                    <option value="active">Ativo</option>
                    <option value="dimmed">Visível (meio tom, sem clique)</option>
                    <option value="hidden">Oculto</option>
                  </select>
                </label>
                <button type="button" onClick={() => delBtn(i)} data-testid={`mh-btn-del-${i}`} className="text-xs px-2 py-1 rounded bg-red-50 text-red-600 inline-flex items-center gap-1"><Trash2 size={12} /> Remover</button>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {LTv({ base: "label", item: b, i, setter: setBtn, label: "Título", testid: `mh-btn-${i}-label-pt` })}
                {LTv({ base: "sub", item: b, i, setter: setBtn, label: "Subtítulo" })}
                <label className={lbl}>Cor de fundo<ColorField value={b.bg} onChange={(e) => setBtn(i, "bg", e.target.value)} className={cf} /></label>
                <label className={lbl}>Cor do texto<ColorField value={b.color} onChange={(e) => setBtn(i, "color", e.target.value)} className={cf} /></label>
                <div className="col-span-2">
                  <span className={lbl}>Cores predefinidas</span>
                  <div className="flex flex-wrap gap-1.5 mt-1">
                    {BAND_PRESETS.map((p) => (
                      <button key={p.name} type="button" title={p.name} onClick={() => applyPreset(i, p)} data-testid={`mh-btn-${i}-preset-${p.name}`}
                        className={`h-7 w-7 rounded-full border-2 transition-transform hover:scale-110 ${b.bg === p.bg ? "border-[#0B1D3A] ring-2 ring-[#0B1D3A]/20" : "border-[#0B1D3A]/15"}`}
                        style={{ background: p.bg }} />
                    ))}
                  </div>
                </div>
                <label className={lbl}>Ícone<select value={b.icon || ""} onChange={(e) => setBtn(i, "icon", e.target.value)} className={inp}><option value="">Sem ícone</option>{Object.entries(BUTTON_ICONS).map(([k, val]) => <option key={k} value={k}>{val.label}</option>)}</select></label>
                <label className={lbl}>Ação<select value={b.action} onChange={(e) => setBtn(i, "action", e.target.value)} className={inp} data-testid={`mh-btn-${i}-action`}>{ACTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
                <label className={`${lbl} col-span-2`}>Tamanho da fonte: <b>{b.size ?? 15}px</b><input type="range" min="11" max="32" value={b.size ?? 15} onChange={(e) => setBtn(i, "size", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid={`mh-btn-${i}-size`} /></label>
                <label className={lbl}>Posição horizontal (X): <b>{b.pos_x ?? 0}px</b><input type="range" min="-120" max="120" value={b.pos_x ?? 0} onChange={(e) => setBtn(i, "pos_x", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid={`mh-btn-${i}-pos-x`} /></label>
                <label className={lbl}>Posição vertical (Y): <b>{b.pos_y ?? 0}px</b><input type="range" min="-120" max="120" value={b.pos_y ?? 0} onChange={(e) => setBtn(i, "pos_y", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid={`mh-btn-${i}-pos-y`} /></label>
              </div>
              {b.action === "route" && <label className={lbl}>Página de destino<select value={b.route} onChange={(e) => setBtn(i, "route", e.target.value)} className={inp}>{ROUTES.map(([v, l]) => <option key={v} value={v}>{l} ({v})</option>)}</select></label>}
              {b.action === "link" && <label className={lbl}>Link / URL<input value={b.link || ""} onChange={(e) => setBtn(i, "link", e.target.value)} placeholder="https://... ou /pagina" className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>}
              {b.action === "popup" && (() => {
                // Separate video lists per language: PT and EN get their own
                // playlist. Legacy `videos` (single list) is kept as a fallback
                // for buttons created before language-split so nothing breaks.
                const vidsPt = Array.isArray(b.videos_pt) ? b.videos_pt
                  : (Array.isArray(b.videos) ? b.videos : (b.video ? [b.video] : []));
                const vidsEn = Array.isArray(b.videos_en) ? b.videos_en : [];
                const setVidsPt = (arr) => setBtn(i, "videos_pt", arr);
                const setVidsEn = (arr) => setBtn(i, "videos_en", arr);
                const VideoList = ({ langLabel, vids, setVids, flag }) => (
                  <div className="space-y-1.5">
                    <span className={lbl}>
                      <span className="inline-flex items-center gap-1.5">
                        <span className="text-base leading-none">{flag}</span>
                        Vídeos {langLabel} (YouTube / Facebook) — passam em loop
                      </span>
                    </span>
                    {vids.map((u, k) => (
                      <div key={k} className="flex items-center gap-1.5">
                        <input value={u} onChange={(e) => setVids(vids.map((x, j) => (j === k ? e.target.value : x)))}
                          placeholder="https://youtu.be/... ou https://facebook.com/..."
                          className="flex-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid={`mh-btn-${i}-video-${langLabel.toLowerCase()}-${k}`} />
                        <button type="button" onClick={() => setVids(vids.filter((_, j) => j !== k))}
                          className="shrink-0 inline-flex h-7 w-7 items-center justify-center rounded-lg bg-[#C1121F]/10 text-[#C1121F] hover:bg-[#C1121F]/20" data-testid={`mh-btn-${i}-video-${langLabel.toLowerCase()}-remove-${k}`}>✕</button>
                      </div>
                    ))}
                    <button type="button" onClick={() => setVids([...vids, ""])}
                      className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#005F73]/10 text-[#005F73] font-bold text-xs hover:bg-[#005F73]/20" data-testid={`mh-btn-${i}-video-${langLabel.toLowerCase()}-add`}>+ Adicionar vídeo {langLabel}</button>
                  </div>
                );
                return (
                  <div className="grid grid-cols-1 gap-3">
                    {VideoList({ langLabel: "PT", vids: vidsPt, setVids: setVidsPt, flag: "🇵🇹" })}
                    {VideoList({ langLabel: "EN", vids: vidsEn, setVids: setVidsEn, flag: "🇬🇧" })}
                    <p className="text-[10px] text-[#0B1D3A]/50">Cada idioma tem a sua própria lista. Vários vídeos passam em loop (troca a cada 30s ou com as setas). Começam sem som; o visitante pode ativar o som ou abrir na plataforma. Se a lista do idioma do visitante estiver vazia, usa a lista do outro idioma.</p>
                    {LTrich({ base: "popup", item: b, i, setter: setBtn, label: "Texto popup (aparece por baixo do vídeo)", testid: `mh-btn-${i}-popup` })}
                  </div>
                );
              })()}
            </div>
          ))}
        </div>
      </div>

      {/* About section — split block (text left + cards right) */}
      <div className="rounded-2xl bg-[#1B5E3A]/[0.04] border border-[#1B5E3A]/15 p-4 space-y-4" data-testid="mh-about-section">
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <h2 className="font-outfit font-bold text-lg text-[#0B1D3A]">Secção "Sobre o concurso" (texto + cartões)</h2>
          <div className="flex items-center gap-3">
            {resetBtn(["about_"], "Sobre o concurso", "mh-reset-about")}
            <label className="inline-flex items-center gap-2 text-sm font-semibold text-[#0B1D3A]">
              <input type="checkbox" checked={!!mh.about_show} onChange={(e) => set("about_show", e.target.checked)} data-testid="mh-about-show" className="h-4 w-4 accent-[#2D9C5A]" />
              Mostrar secção na página inicial
            </label>
          </div>
        </div>

        {/* layout settings */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <label className={lbl}>Cor de fundo do painel<ColorField value={mh.about_bg} onChange={(e) => set("about_bg", e.target.value)} className={cf} /></label>
          <label className={lbl}>Largura máxima: <b>{mh.about_max_width}px</b><input type="range" min="800" max="1400" value={mh.about_max_width} onChange={(e) => set("about_max_width", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
          <label className={lbl}>Nº de colunas dos cartões: <b>{mh.about_cols}</b><input type="range" min="1" max="4" value={mh.about_cols} onChange={(e) => set("about_cols", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-about-cols" /></label>
          <label className={lbl}>Espaço acima da secção: <b>{mh.about_gap ?? 40}px</b><input type="range" min="0" max="200" value={mh.about_gap ?? 40} onChange={(e) => set("about_gap", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-about-gap" /></label>
        </div>

        {/* left text column controls */}
        <div className="rounded-xl bg-white border border-[#0B1D3A]/10 p-4 space-y-3">
          <span className="font-outfit font-bold text-sm text-[#0B1D3A]">Coluna de texto (esquerda)</span>
          <div className="grid grid-cols-2 gap-3">
            <label className={lbl}>Alinhar coluna<select value={mh.about_align} onChange={(e) => set("about_align", e.target.value)} className={inp} data-testid="mh-about-align">{ALIGNS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={lbl}>Alinhar parágrafo<select value={mh.about_text_align || mh.about_align} onChange={(e) => set("about_text_align", e.target.value)} className={inp} data-testid="mh-about-text-align">{ALIGNS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label className={`${lbl} flex items-center gap-2`}><input type="checkbox" checked={mh.about_label_star !== false} onChange={(e) => set("about_label_star", e.target.checked)} className="h-4 w-4 accent-[#005F73]" /> Estrela no rótulo</label>
            <label className={lbl}>Cor do rótulo<ColorField value={mh.about_label_color} onChange={(e) => set("about_label_color", e.target.value)} className={cf} /></label>
            {LT({ field: "about_label", label: "Rótulo", testid: "mh-about-label-pt" })}
            {LT({ field: "about_title", label: "Título (Enter = nova linha)", multiline: true, rows: 2, testid: "mh-about-title-pt" })}
            <label className={lbl}>Cor do título<ColorField value={mh.about_title_color} onChange={(e) => set("about_title_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Fonte do título<select value={mh.about_title_font} onChange={(e) => set("about_title_font", e.target.value)} className={inp}>{FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}</select></label>
            <label className={lbl}>Tamanho do título: <b>{mh.about_title_size}px</b><input type="range" min="20" max="72" value={mh.about_title_size} onChange={(e) => set("about_title_size", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
            <label className={lbl}>Espaço entre linhas: <b>{(mh.about_title_lh ?? 1.05).toFixed(2)}</b><input type="range" min="0.9" max="2" step="0.05" value={mh.about_title_lh ?? 1.05} onChange={(e) => set("about_title_lh", parseFloat(e.target.value))} className="w-full accent-[#005F73]" /></label>
            {LT({ field: "about_text", label: "Parágrafo", multiline: true, rows: 3, testid: "mh-about-text-pt" })}
            <label className={lbl}>Cor do parágrafo<ColorField value={mh.about_text_color} onChange={(e) => set("about_text_color", e.target.value)} className={cf} /></label>
            <label className={lbl}>Tamanho do parágrafo: <b>{mh.about_text_size}px</b><input type="range" min="12" max="26" value={mh.about_text_size} onChange={(e) => set("about_text_size", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
            <label className={lbl}>Altura da linha (parágrafo): <b>{(mh.about_text_lh ?? 1.65).toFixed(2)}</b><input type="range" min="1" max="2.5" step="0.05" value={mh.about_text_lh ?? 1.65} onChange={(e) => set("about_text_lh", parseFloat(e.target.value))} className="w-full accent-[#005F73]" data-testid="mh-about-text-lh" /></label>
          </div>
          {/* button */}
          <div className="rounded-lg bg-[#F8FAFC] border border-[#0B1D3A]/10 p-3 space-y-2">
            <label className="inline-flex items-center gap-1.5 text-xs font-semibold"><input type="checkbox" checked={mh.about_btn_show !== false} onChange={(e) => set("about_btn_show", e.target.checked)} className="h-4 w-4 accent-[#005F73]" data-testid="mh-about-btn-show" /> Mostrar botão</label>
            <div className="grid grid-cols-2 gap-2">
              {LT({ field: "about_btn", label: "Botão", testid: "mh-about-btn-pt" })}
              <label className={lbl}>Cor de fundo<ColorField value={mh.about_btn_bg} onChange={(e) => set("about_btn_bg", e.target.value)} className={cf} /></label>
              <label className={lbl}>Cor do texto<ColorField value={mh.about_btn_color} onChange={(e) => set("about_btn_color", e.target.value)} className={cf} /></label>
              <label className={`${lbl} col-span-2`}>Ação<select value={mh.about_btn_action} onChange={(e) => set("about_btn_action", e.target.value)} className={inp}>{ACTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            </div>
            {mh.about_btn_action === "route" && <label className={lbl}>Página de destino<select value={mh.about_btn_route} onChange={(e) => set("about_btn_route", e.target.value)} className={inp}>{ROUTES.map(([v, l]) => <option key={v} value={v}>{l} ({v})</option>)}</select></label>}
            {mh.about_btn_action === "link" && <label className={lbl}>Link / URL<input value={mh.about_btn_link || ""} onChange={(e) => set("about_btn_link", e.target.value)} placeholder="https://... ou /pagina" className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>}
            {mh.about_btn_action === "popup" && (
              <div className="grid grid-cols-1 gap-2">
                <label className={lbl}>URL de vídeo (opcional)<input value={mh.about_btn_video || ""} onChange={(e) => set("about_btn_video", e.target.value)} placeholder="https://youtu.be/..." className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>
                {LT({ field: "about_btn_popup", label: "Texto popup", multiline: true, rows: 2 })}
              </div>
            )}
          </div>
        </div>

        {/* card style */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <label className={lbl}>Fundo do cartão<ColorField value={mh.about_card_bg} onChange={(e) => set("about_card_bg", e.target.value)} className={cf} /></label>
          <label className={lbl}>Cor do título<ColorField value={mh.about_card_title_color} onChange={(e) => set("about_card_title_color", e.target.value)} className={cf} /></label>
          <label className={lbl}>Cor do texto<ColorField value={mh.about_card_text_color} onChange={(e) => set("about_card_text_color", e.target.value)} className={cf} /></label>
          <label className={lbl}>Cor da barra<ColorField value={mh.about_card_accent} onChange={(e) => set("about_card_accent", e.target.value)} className={cf} /></label>
        </div>

        {/* cards list */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="font-outfit font-bold text-sm text-[#0B1D3A]">Cartões ({(mh.about_cards || []).length})</span>
            <button type="button" onClick={addCard} data-testid="mh-add-card" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1B5E3A] text-white text-xs font-bold hover:bg-[#16492e]"><Plus size={13} /> Adicionar cartão</button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {(mh.about_cards || []).map((card, i) => (
              <div key={card.id || i} className="rounded-xl bg-white border border-[#0B1D3A]/10 p-3 space-y-2" data-testid={`mh-about-card-${i}`}>
                <div className="flex items-center justify-between">
                  <label className="inline-flex items-center gap-1.5 text-xs font-semibold"><input type="checkbox" checked={card.show !== false} onChange={(e) => setCard(i, "show", e.target.checked)} className="h-4 w-4 accent-[#005F73]" /> Mostrar cartão {i + 1}</label>
                  <button type="button" onClick={() => delCard(i)} data-testid={`mh-card-del-${i}`} className="text-xs px-2 py-1 rounded bg-red-50 text-red-600 inline-flex items-center gap-1"><Trash2 size={12} /> Remover</button>
                </div>
                <div className="flex items-center gap-2">
                  <label className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1.5 rounded-lg bg-[#0B1D3A]/5 cursor-pointer hover:bg-[#0B1D3A]/10">
                    <Upload size={13} /> Imagem
                    <input type="file" accept="image/*" className="hidden" onChange={(e) => e.target.files?.[0] && uploadCardImg(e.target.files[0], i)} data-testid={`mh-card-${i}-img-upload`} />
                  </label>
                  {card.img && <img src={`${backendUrl}/api/files/${card.img}`} alt="" className="h-10 w-10 object-contain rounded border" />}
                  {card.img && <button type="button" onClick={() => setCard(i, "img", "")} className="text-[10px] px-2 py-1 rounded bg-red-50 text-red-600">Remover img</button>}
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {LTv({ base: "title", item: card, i, setter: setCard, label: "Título", testid: `mh-card-${i}-title-pt` })}
                  {LTv({ base: "desc", item: card, i, setter: setCard, label: "Descrição", multiline: true })}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Info strip — green band with icon items + CTA arrow */}
      <div className="rounded-2xl bg-[#1B5E3A]/[0.04] border border-[#1B5E3A]/15 p-4 space-y-4" data-testid="mh-strip-section">
        <div className="flex items-center justify-between gap-3 flex-wrap">
          <h2 className="font-outfit font-bold text-lg text-[#0B1D3A]">Faixa de informação (banda verde)</h2>
          <div className="flex items-center gap-3">
            {resetBtn(["strip_"], "Faixa de informação", "mh-reset-strip")}
            <label className="inline-flex items-center gap-2 text-sm font-semibold text-[#0B1D3A]">
              <input type="checkbox" checked={!!mh.strip_show} onChange={(e) => set("strip_show", e.target.checked)} data-testid="mh-strip-show" className="h-4 w-4 accent-[#2D9C5A]" />
              Mostrar faixa na página inicial
            </label>
          </div>
        </div>

        {/* strip style */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <label className={lbl}>Cor de fundo<ColorField value={mh.strip_bg} onChange={(e) => set("strip_bg", e.target.value)} className={cf} /></label>
          <label className={lbl}>Cor dos ícones/setas<ColorField value={mh.strip_icon_color} onChange={(e) => set("strip_icon_color", e.target.value)} className={cf} /></label>
          <label className={lbl}>Cor dos títulos<ColorField value={mh.strip_title_color} onChange={(e) => set("strip_title_color", e.target.value)} className={cf} /></label>
          <label className={lbl}>Cor das descrições<ColorField value={mh.strip_text_color} onChange={(e) => set("strip_text_color", e.target.value)} className={cf} /></label>
          <label className={lbl}>Fonte dos títulos<select value={mh.strip_title_font} onChange={(e) => set("strip_title_font", e.target.value)} className={inp}>{FONTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}</select></label>
          <label className={lbl}>Largura máxima: <b>{mh.strip_max_width}px</b><input type="range" min="800" max="1400" value={mh.strip_max_width} onChange={(e) => set("strip_max_width", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" /></label>
          <label className={lbl}>Nº de colunas: <b>{mh.strip_cols}</b><input type="range" min="1" max="4" value={mh.strip_cols} onChange={(e) => set("strip_cols", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-strip-cols" /></label>
          <label className={lbl}>Espaço acima da faixa: <b>{mh.strip_gap ?? 32}px</b><input type="range" min="0" max="200" value={mh.strip_gap ?? 32} onChange={(e) => set("strip_gap", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-strip-gap" /></label>
          <label className={lbl}>Raio dos cantos: <b>{mh.strip_radius ?? 5}px</b><input type="range" min="0" max="80" value={mh.strip_radius ?? 5} onChange={(e) => set("strip_radius", parseInt(e.target.value, 10))} className="w-full accent-[#005F73]" data-testid="mh-strip-radius" /></label>
        </div>

        {/* CTA arrow */}
        <div className="rounded-xl bg-white border border-[#0B1D3A]/10 p-3 space-y-2">
          <label className="inline-flex items-center gap-1.5 text-xs font-semibold"><input type="checkbox" checked={mh.strip_cta_show !== false} onChange={(e) => set("strip_cta_show", e.target.checked)} className="h-4 w-4 accent-[#005F73]" data-testid="mh-strip-cta-show" /> Mostrar seta (CTA) à direita</label>
          <label className={lbl}>Ação da seta<select value={mh.strip_cta_action} onChange={(e) => set("strip_cta_action", e.target.value)} className={inp}>{ACTIONS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
          {mh.strip_cta_action === "route" && <label className={lbl}>Página de destino<select value={mh.strip_cta_route} onChange={(e) => set("strip_cta_route", e.target.value)} className={inp}>{ROUTES.map(([v, l]) => <option key={v} value={v}>{l} ({v})</option>)}</select></label>}
          {mh.strip_cta_action === "link" && <label className={lbl}>Link / URL<input value={mh.strip_cta_link || ""} onChange={(e) => set("strip_cta_link", e.target.value)} placeholder="https://... ou /pagina" className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>}
          {mh.strip_cta_action === "popup" && (
            <div className="grid grid-cols-1 gap-2">
              <label className={lbl}>URL de vídeo (opcional)<input value={mh.strip_cta_video || ""} onChange={(e) => set("strip_cta_video", e.target.value)} placeholder="https://youtu.be/..." className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" /></label>
              {LT({ field: "strip_cta_popup", label: "Texto popup", multiline: true, rows: 2 })}
            </div>
          )}
        </div>

        {/* items list */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <span className="font-outfit font-bold text-sm text-[#0B1D3A]">Itens ({(mh.strip_items || []).length})</span>
            <button type="button" onClick={addStrip} data-testid="mh-add-strip" className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#1B5E3A] text-white text-xs font-bold hover:bg-[#16492e]"><Plus size={13} /> Adicionar item</button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {(mh.strip_items || []).map((it, i) => (
              <div key={it.id || i} className="rounded-xl bg-white border border-[#0B1D3A]/10 p-3 space-y-2" data-testid={`mh-strip-item-${i}`}>
                <div className="flex items-center justify-between">
                  <label className="inline-flex items-center gap-1.5 text-xs font-semibold"><input type="checkbox" checked={it.show !== false} onChange={(e) => setStrip(i, "show", e.target.checked)} className="h-4 w-4 accent-[#005F73]" /> Mostrar item {i + 1}</label>
                  <button type="button" onClick={() => delStrip(i)} data-testid={`mh-strip-del-${i}`} className="text-xs px-2 py-1 rounded bg-red-50 text-red-600 inline-flex items-center gap-1"><Trash2 size={12} /> Remover</button>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <label className={lbl}>Ícone<select value={it.icon || ""} onChange={(e) => setStrip(i, "icon", e.target.value)} className={inp}><option value="">Sem ícone</option>{Object.entries(BUTTON_ICONS).map(([k, val]) => <option key={k} value={k}>{val.label}</option>)}</select></label>
                  <span />
                  {LTv({ base: "title", item: it, i, setter: setStrip, label: "Título", testid: `mh-strip-${i}-title-pt` })}
                  {LTv({ base: "sub", item: it, i, setter: setStrip, label: "Descrição" })}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Home background — image & effects (moved from Definições X) */}
      {form && (
        <div className="space-y-4" data-testid="mh-background-section">
          <AdminBackgroundSection
            form={form} set={setF} applyBgMode={applyBgMode} backendUrl={backendUrl} ptRef={ptRef} enRef={enRef}
            overlays={overlays} setOverlay={setOverlay} addOverlay={addOverlay} removeOverlay={removeOverlay}
            dupOverlay={dupOverlay} moveOverlay={moveOverlay} uploadOverlay={uploadOverlay}
            Toggle={Toggle} BgUploader={BgUploader} />
        </div>
      )}

      {/* Sections moved from Definições X */}
      {form && (
        <AdminMainExtraSection form={form} set={setF} uploadField={uploadField} backendUrl={backendUrl} editLang={editLang} />
      )}

      <button type="button" onClick={() => setMh(MAIN_HERO_DEFAULTS)} className="text-xs font-semibold text-[#005F73] hover:underline" data-testid="main-hero-reset">
        Repor valores predefinidos
      </button>

      {/* Floating save button — always accessible to confirm any change */}
      <button onClick={save} disabled={saving} data-testid="main-hero-save-floating"
        className="fixed bottom-6 left-1/2 -translate-x-1/2 z-40 inline-flex items-center gap-2 px-6 py-3.5 rounded-full bg-[#005F73] hover:bg-[#0a4f5e] text-white font-bold text-sm shadow-[0_10px_30px_-6px_rgba(0,95,115,0.6)] transition-colors disabled:opacity-60">
        <Save size={18} /> {saving ? "A guardar..." : "Gravar alterações"}
      </button>
    </div>
  );
}
