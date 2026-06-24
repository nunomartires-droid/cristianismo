import React, { useEffect, useState, useRef } from "react";
import api from "../../lib/api";
import { useApp } from "../../contexts/AppContext";
import { toast } from "sonner";
import { Save, Snowflake, PartyPopper, Sparkles as SparkleIcon, Rocket, Image as ImageIcon, Eye, Music, Volume2 } from "lucide-react";
import Countdown from "../../components/Countdown";
import ChristmasBackdrop from "../../components/ChristmasBackdrop";
import { EFFECT_OPTIONS } from "../../lib/effectPresets";
import PromoCard from "../../components/PromoCard";
import PromoCardEditor, { CARD2_DEFAULTS } from "../../components/PromoCardEditor";
import CornerLaptopEditor from "../../components/CornerLaptopEditor";
import HeroLogoEditor from "../../components/HeroLogoEditor";
import ColorField from "../../components/ColorField";
import { BUTTON_ICONS } from "../../lib/buttonIcons";

const FONT_OPTIONS = [
  { v: "nunito", label: "Nunito (arredondada, default)" },
  { v: "fredoka", label: "Fredoka (divertida)" },
  { v: "outfit", label: "Outfit (moderna)" },
  { v: "manrope", label: "Manrope (limpa)" },
  { v: "baloo", label: "Baloo 2 (gorda, infantil)" },
  { v: "chewy", label: "Chewy (cartoon)" },
  { v: "luckiest", label: "Luckiest Guy (cómic)" },
  { v: "comic", label: "Comic Neue (banda desenhada)" },
];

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


const NEW_OVERLAY = { enabled: true, image_path: "", image_path_en: "", fit: "cover", position: "center", blend: "normal", blur: 0, opacity: 100, zoom: 1, ken_burns: false, parallax: false, anim_mode: "static", delay: 0, fade: 1, visible: 3, interval: 3 };

const DIPLOMA_ELEMENTS = [
  ["logo", "Logótipo (imagem)"],
  ["title", "Título"],
  ["subtitle", "Subtítulo"],
  ["awarded", "Etiqueta \u201cAtribuído a\u201d"],
  ["name", "Nome do aluno"],
  ["school", "Escola"],
  ["message", "Texto do diploma"],
  ["quiz", "Nome do concurso"],
  ["time", "Tempo final"],
  ["avgtime", "Tempo médio da prova"],
  ["ranking", "Posição no ranking"],
  ["footer", "Rodapé"],
];

const DEFAULT_LAYOUT = {
  logo:     { x: 0.5, y: 0.90,  size: 80, font: "regular", color: "", align: "center", visible: false },
  title:    { x: 0.5, y: 0.80,  size: 38, font: "bold",    color: "#FF6B6B", align: "center", visible: true },
  subtitle: { x: 0.5, y: 0.745, size: 17, font: "regular", color: "", align: "center", visible: true },
  awarded:  { x: 0.5, y: 0.655, size: 13, font: "italic",  color: "", align: "center", visible: true },
  name:     { x: 0.5, y: 0.583, size: 38, font: "bold",    color: "", align: "center", visible: true },
  school:   { x: 0.5, y: 0.516, size: 14, font: "regular", color: "", align: "center", visible: true },
  message:  { x: 0.5, y: 0.46,  size: 12, font: "italic",  color: "", align: "center", visible: true },
  quiz:     { x: 0.5, y: 0.40,  size: 14, font: "bold",    color: "", align: "center", visible: true },
  time:     { x: 0.5, y: 0.34,  size: 18, font: "bold",    color: "", align: "center", visible: true },
  avgtime:  { x: 0.5, y: 0.295, size: 12, font: "regular", color: "", align: "center", visible: true },
  ranking:  { x: 0.5, y: 0.24,  size: 12, font: "bold",    color: "", align: "center", visible: true },
  footer:   { x: 0.5, y: 0.108, size: 13, font: "italic",  color: "", align: "center", visible: true },
};

export default function AdminSettings({ variant = "base" }) {
  const { settings, refreshSettings } = useApp();
  const [form, setForm] = useState(settings);
  const [previewLang, setPreviewLang] = useState("pt");
  const ptRef = useRef(null);
  const enRef = useRef(null);
  const dirty = useRef(new Set());
  const isX = variant === "x";

  useEffect(() => {
    if (isX) {
      setForm((prev) => {
        if (!prev) return settings;
        const merged = { ...settings };
        dirty.current.forEach((k) => { merged[k] = prev[k]; });
        return merged;
      });
    } else {
      api.get("/admin/settings/base").then((r) => setForm(r.data)).catch(() => setForm(settings));
    }
  }, [settings, isX]);

  const upload = async (file, field) => {
    try {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      dirty.current.add(field);
      setForm((f) => ({ ...f, [field]: data.path }));
      toast.success("Imagem carregada");
    } catch (e) { toast.error("Upload falhou"); }
  };

  const save = async () => {
    try {
      if (isX) {
        const payload = {};
        dirty.current.forEach((k) => { payload[k] = form[k]; });
        await api.put("/admin/settings_x", payload);
        dirty.current = new Set();
        toast.success("Definições X guardadas (sobrepõem as Definições)");
      } else {
        await api.put("/admin/settings", form);
        dirty.current = new Set();
        toast.success("Definições guardadas");
      }
      await refreshSettings();
    } catch (e) { toast.error("Erro"); }
  };

  const set = (k, v) => { dirty.current.add(k); setForm((f) => ({ ...f, [k]: v })); };
  const overlays = form.bg_overlays || [];
  const setOverlay = (idx, key, val) => { dirty.current.add("bg_overlays"); setForm((f) => { const a = [...(f.bg_overlays || [])]; a[idx] = { ...a[idx], [key]: val }; return { ...f, bg_overlays: a }; }); };
  const addOverlay = () => { dirty.current.add("bg_overlays"); setForm((f) => ({ ...f, bg_overlays: [...(f.bg_overlays || []), { ...NEW_OVERLAY }] })); };
  const removeOverlay = (idx) => { dirty.current.add("bg_overlays"); setForm((f) => ({ ...f, bg_overlays: (f.bg_overlays || []).filter((_, i) => i !== idx) })); };
  const dupOverlay = (idx) => { dirty.current.add("bg_overlays"); setForm((f) => { const a = [...(f.bg_overlays || [])]; a.splice(idx + 1, 0, { ...a[idx] }); return { ...f, bg_overlays: a }; }); };
  const moveOverlay = (idx, dir) => { dirty.current.add("bg_overlays"); setForm((f) => { const a = [...(f.bg_overlays || [])]; const j = idx + dir; if (j < 0 || j >= a.length) return f; [a[idx], a[j]] = [a[j], a[idx]]; return { ...f, bg_overlays: a }; }); };
  const uploadOverlay = async (file, idx, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setOverlay(idx, key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
  const pc = form.promo_card || {};
  const setPC = (key, val) => { dirty.current.add("promo_card"); setForm((f) => ({ ...f, promo_card: { ...(f.promo_card || {}), [key]: val } })); };
  const uploadPC = async (file, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setPC(key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
  const pc2 = form.promo_card_2 || {};
  const setPC2 = (key, val) => { dirty.current.add("promo_card_2"); setForm((f) => ({ ...f, promo_card_2: { ...(f.promo_card_2 || {}), [key]: val } })); };
  const uploadPC2 = async (file, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setPC2(key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
  const cl = form.corner_laptop || {};
  const setCL = (key, val) => { dirty.current.add("corner_laptop"); setForm((f) => ({ ...f, corner_laptop: { ...(f.corner_laptop || {}), [key]: val } })); };
  const uploadCL = async (file, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setCL(key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
  const hl = form.hero_logo || {};
  const setHL = (key, val) => { dirty.current.add("hero_logo"); setForm((f) => ({ ...f, hero_logo: { ...(f.hero_logo || {}), [key]: val } })); };
  const uploadHL = async (file, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setHL(key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
  const applyBgMode = (m) => {
    if (m === "fill_screen") { set("bg_height_mode", "screen"); set("bg_fit", "cover"); }
    else if (m === "full_image") { set("bg_height_mode", "auto"); set("bg_fit", "cover"); set("bg_fixed", false); }
    else if (m === "full_height") { set("bg_height_mode", "screen"); set("bg_fit", "height"); }
    else if (m === "contain") { set("bg_height_mode", "screen"); set("bg_fit", "contain"); }
    else { set("bg_height_mode", "manual"); set("bg_fit", "cover"); }
  };
  const bgPreviewUrl = form.background_image_path ? `${process.env.REACT_APP_BACKEND_URL}/api/files/${form.background_image_path}` : null;
  const getL = (key, prop) => {
    const lay = form.diploma_layout || {};
    const v = (lay[key] || {})[prop];
    return v === undefined || v === null ? DEFAULT_LAYOUT[key][prop] : v;
  };
  const setL = (key, prop, val) => {
    dirty.current.add("diploma_layout");
    setForm((f) => {
      const lay = { ...(f.diploma_layout || {}) };
      lay[key] = { ...DEFAULT_LAYOUT[key], ...(lay[key] || {}), [prop]: val };
      return { ...f, diploma_layout: lay };
    });
  };
  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  const Toggle = ({ label, field, icon: Icon, color, testId }) => (
    <div className="flex items-center justify-between rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <div className="flex items-center gap-3">
        <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl" style={{ background: color + "15", color }}>
          <Icon size={20}/>
        </span>
        <p className="font-outfit font-semibold text-[#0B1D3A]">{label}</p>
      </div>
      <button onClick={() => set(field, !form[field])} data-testid={testId}
        className={`w-14 h-8 rounded-full transition ${form[field] ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}>
        <span className={`absolute top-1 ${form[field] ? "left-7" : "left-1"} w-6 h-6 rounded-full bg-white transition-all`} />
      </button>
    </div>
  );

  const BgUploader = ({ label, field, ref_ }) => (
    <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <p className="font-outfit font-semibold text-[#0B1D3A] mb-3 flex items-center gap-2"><ImageIcon size={18}/> {label}</p>
      <div className="flex items-center gap-3">
        <input type="file" accept="image/*" ref={ref_} data-testid={`bg-uploader-${field}`}
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0], field)} className="text-sm" />
        {form[field] && (
          <>
            <img src={`${backendUrl}/api/files/${form[field]}`} alt="" className="h-16 w-24 object-cover rounded-lg border" />
            <button onClick={() => set(field, "")} className="text-xs px-2 py-1 rounded-md bg-red-50 text-red-600">Remover</button>
          </>
        )}
      </div>
    </div>
  );

  const PdfUploader = ({ label, field, testId }) => (
    <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
      <p className="font-outfit font-semibold text-[#0B1D3A] mb-3 flex items-center gap-2"><ImageIcon size={18}/> {label}</p>
      <div className="flex items-center gap-3 flex-wrap">
        <input type="file" accept="application/pdf"
          onChange={(e) => e.target.files?.[0] && upload(e.target.files[0], field)} className="text-sm" data-testid={testId} />
        {form[field] && (
          <>
            <a href={`${backendUrl}/api/files/${form[field]}`} target="_blank" rel="noreferrer" className="text-sm text-[#005F73] underline">Ver PDF</a>
            <button onClick={() => set(field, "")} className="text-xs px-2 py-1 rounded-md bg-red-50 text-red-600">Remover</button>
          </>
        )}
      </div>
    </div>
  );

  return (
    <div data-testid="admin-settings-page">
      <button onClick={save} data-testid="settings-save-floating"
        className={`fixed bottom-6 left-1/2 -translate-x-1/2 z-50 inline-flex items-center gap-2 px-6 py-3 rounded-full text-white font-bold shadow-2xl transition-colors ${isX ? "bg-[#7B2CBF] hover:bg-[#6a25a6]" : "bg-[#0B1D3A] hover:bg-[#1a2f5a]"}`}>
        <Save size={18}/> {isX ? "Guardar Definições X" : "Guardar"}
      </button>
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-2">{isX ? "Definições X" : "Definições"}</h1>
      {isX && (
        <div className="rounded-2xl bg-[#7B2CBF]/[0.07] border border-[#7B2CBF]/25 px-4 py-3 mb-6 text-sm text-[#0B1D3A]/80 max-w-2xl" data-testid="settings-x-banner">
          Os valores que <strong>alterar aqui</strong> sobrepõem-se às Definições originais no site. Os campos que <strong>não tocar</strong> continuam a usar as Definições originais.
        </div>
      )}

      <div className="space-y-4 max-w-2xl">
        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Música de Fundo</h2>
        <Toggle label="Música de fundo ativa" field="music_enabled" icon={Music} color="#C1121F" testId="toggle-music-enabled" />
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-4">
          <label className="block text-sm">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 font-semibold"><Volume2 size={16} className="text-[#C1121F]" /> Volume</span>
              <span className="text-[#0B1D3A]/60 font-mono" data-testid="music-volume-value">{form.music_volume ?? 20}%</span>
            </div>
            <input type="range" min="0" max="100" step="5" value={form.music_volume ?? 20}
              onChange={(e) => set("music_volume", parseInt(e.target.value))}
              className="w-full mt-2 accent-[#C1121F]" data-testid="music-volume-slider" />
            <span className="text-xs text-[#0B1D3A]/50">Recomendado: 15–30% (moderado/baixo).</span>
          </label>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
              <p className="text-sm font-semibold mb-1">🇵🇹 Música (Português)</p>
              <input type="file" accept="audio/*" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0], "music_path_pt")} className="text-sm" data-testid="music-upload-pt" />
              {form.music_path_pt && (
                <div className="mt-2 flex items-center gap-2">
                  <audio controls src={`${backendUrl}/api/files/${form.music_path_pt}`} className="h-8 max-w-[180px]" />
                  <button onClick={() => set("music_path_pt", "")} className="text-xs px-2 py-1 rounded-md bg-red-50 text-red-600">Remover</button>
                </div>
              )}
            </div>
            <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
              <p className="text-sm font-semibold mb-1">🇬🇧 Música (English)</p>
              <input type="file" accept="audio/*" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0], "music_path_en")} className="text-sm" data-testid="music-upload-en" />
              {form.music_path_en && (
                <div className="mt-2 flex items-center gap-2">
                  <audio controls src={`${backendUrl}/api/files/${form.music_path_en}`} className="h-8 max-w-[180px]" />
                  <button onClick={() => set("music_path_en", "")} className="text-xs px-2 py-1 rounded-md bg-red-50 text-red-600">Remover</button>
                </div>
              )}
            </div>
          </div>
          <p className="text-xs text-[#0B1D3A]/50">A música toca em loop e muda automaticamente conforme o idioma. Por restrição dos browsers, começa após a 1ª interação na página. Os visitantes podem ligar/desligar no botão flutuante (canto inferior esquerdo). Formatos: mp3, m4a, ogg, wav.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Logo e Texto</h2>
        <Toggle label="Mostrar imagem do logotipo" field="show_logo_image" icon={Eye} color="#0B1D3A" testId="toggle-show-logo-image" />
        <Toggle label="Mostrar texto estilizado (NATALMÁTICO / X-MATHS Challenge)" field="show_logo_text" icon={Eye} color="#2D6A4F" testId="toggle-show-logo-text" />
        <BgUploader label="Logo do cabeçalho (PT) — circular topo esquerdo" field="header_logo_path_pt" ref_={null} />
        <BgUploader label="Header logo (EN) — circular top-left" field="header_logo_path_en" ref_={null} />
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <label className="block text-sm">Estilo do anel à volta do logo do cabeçalho
            <select value={form.header_logo_ring_variant || "rainbow"} onChange={(e) => set("header_logo_ring_variant", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="ring-variant-select">
              <option value="rainbow">Arco-íris a rodar (default, festivo)</option>
              <option value="solid">Sólido coral (calmo)</option>
              <option value="dotted">Pontilhado a rodar (subtil)</option>
              <option value="pulse">Pulsante (chama a atenção)</option>
              <option value="snow">Neve a orbitar (mágico)</option>
              <option value="none">Sem anel (minimalista)</option>
            </select>
          </label>
          <p className="text-xs text-[#0B1D3A]/50 mt-2">Sugestão: <b>Sólido</b> ou <b>Sem anel</b> nas fases de inscrição; <b>Arco-íris</b> ou <b>Pulsante</b> à medida que o concurso se aproxima; <b>Neve</b> no dia do concurso.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Badge "Edição" & Subtítulo (Home)</h2>
        <p className="text-xs text-[#0B1D3A]/50 -mt-2">O <b>texto</b> edita-se no separador <b>Textos</b> (chaves <code>edition_badge</code> e <code>tagline</code>). Aqui defines a <b>cor</b> e o <b>tipo de letra</b>.</p>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="md:col-span-3 text-sm font-bold text-[#0B1D3A]/70">Badge "Edição 2026"</div>
          <label className="block text-sm">Cor de fundo do badge
            <ColorField value={form.hero_badge_bg_color || "#FFD93D"} onChange={(e) => set("hero_badge_bg_color", e.target.value)}
              className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="hero-badge-bg" />
          </label>
          <label className="block text-sm">Cor do texto do badge
            <ColorField value={form.hero_badge_text_color || "#0B1D3A"} onChange={(e) => set("hero_badge_text_color", e.target.value)}
              className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="hero-badge-text" />
          </label>
          <label className="block text-sm">Tipo de letra do badge
            <select value={form.hero_badge_font || "nunito"} onChange={(e) => set("hero_badge_font", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="hero-badge-font">
              {FONT_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>

          <div className="md:col-span-3 text-sm font-bold text-[#0B1D3A]/70 mt-2">Subtítulo (tagline)</div>
          <label className="block text-sm">Cor do subtítulo
            <ColorField value={form.hero_tagline_color || "#0B1D3A"} onChange={(e) => set("hero_tagline_color", e.target.value)}
              className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="hero-tagline-color" />
          </label>
          <label className="block text-sm md:col-span-2">Tipo de letra do subtítulo
            <select value={form.hero_tagline_font || "nunito"} onChange={(e) => set("hero_tagline_font", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="hero-tagline-font">
              {FONT_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>

          <div className="md:col-span-3 mt-2 p-4 rounded-xl bg-[#F8FAFC] flex flex-col items-center gap-2">
            <span className="text-xs text-[#0B1D3A]/40">Pré-visualização</span>
            <span className={`inline-flex items-center gap-2 px-4 py-1.5 rounded-full border font-${form.hero_badge_font || "nunito"} font-bold text-sm`}
              style={{ backgroundColor: form.hero_badge_bg_color || "#FFD93D", borderColor: form.hero_badge_bg_color || "#FFD93D", color: form.hero_badge_text_color || "#0B1D3A" }}>
              ✦ {form.hero_badge_font ? "Edição 2026" : "Edição 2026"}
            </span>
            <p className={`font-${form.hero_tagline_font || "nunito"} text-base md:text-lg`} style={{ color: form.hero_tagline_color || "#0B1D3A" }}>
              O desafio matemático mais mágico do Natal
            </p>
          </div>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Fundo da Página</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <label className="block text-sm">Gradiente CSS personalizado (avançado)
            <input value={form.background_gradient_custom || ""} onChange={(e) => set("background_gradient_custom", e.target.value)}
              placeholder="ex: linear-gradient(180deg, #FFE0B5 0%, #FF9AA2 100%)"
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="gradient-custom-input"/>
          </label>
          <p className="text-xs text-[#0B1D3A]/50">Usado como fundo quando não há imagem de fundo definida. Se carregares uma imagem de fundo (em Definições X), sobrepõe-se a este gradiente.</p>
        </div>
        {isX && (
          <div className="space-y-4" data-testid="x-home-background-section">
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

          </div>
        )}

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Caixa inferior (sobre a imagem de fundo)</h2>
        <p className="text-xs text-[#0B1D3A]/50 -mt-2">2ª caixa, centrada ao fundo da imagem de fundo. Mesmas opções do Cartão promocional. Por defeito é branca com texto escuro.</p>
        <PromoCardEditor pc={pc2} setPC={setPC2} uploadPC={uploadPC2} backendUrl={backendUrl} />

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Logótipo principal + Badge (zona central)</h2>
        <p className="text-xs text-[#0B1D3A]/50 -mt-2">Carrega a imagem do logótipo (PT/EN) e configura o badge (texto editável, cores, efeitos e tempo de entrada).</p>
        <HeroLogoEditor hl={hl} setHL={setHL} uploadHL={uploadHL} backendUrl={backendUrl} />

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Portátil + Etiqueta (canto inferior direito)</h2>
        <p className="text-xs text-[#0B1D3A]/50 -mt-2">Portátil em CSS com imagem/gradiente no ecrã e balão editável (ex.: "Experimenta o jogo!"). Fica fixo no canto inferior direito.</p>
        <CornerLaptopEditor cl={cl} setCL={setCL} uploadCL={uploadCL} backendUrl={backendUrl} />

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Contagem Decrescente</h2>
        <div className="rounded-2xl p-5 border border-[#0B1D3A]/5 mb-3"
             style={{ background: "linear-gradient(180deg, #FFE0B5 0%, #FF9AA2 100%)" }} data-testid="countdown-live-preview">
          <div className="flex items-center justify-between mb-3">
            <p className="text-sm font-semibold text-[#0B1D3A]/80">Pré-visualização ao vivo</p>
            <div className="flex gap-1 bg-white/70 rounded-full p-1">
              {["pt", "en"].map((l) => (
                <button key={l} type="button" onClick={() => setPreviewLang(l)}
                  className={`px-3 py-1 rounded-full text-xs font-bold uppercase transition-colors ${previewLang === l ? "bg-[#0B1D3A] text-white" : "text-[#0B1D3A]/60"}`}
                  data-testid={`preview-lang-${l}`}>{l}</button>
              ))}
            </div>
          </div>
          <div className="flex justify-center py-2">
            <Countdown previewSettings={form} previewLang={previewLang} forceShow />
          </div>
          <p className="text-[11px] text-[#0B1D3A]/50 mt-2 text-center">Atualiza em tempo real conforme editas em baixo. Os avisos só aparecem quando faltarem os dias definidos.</p>
        </div>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={!!form.countdown_enabled} onChange={(e) => set("countdown_enabled", e.target.checked)} data-testid="countdown-enabled-checkbox" />
            Ativar contagem decrescente
          </label>
          <label className="block text-sm">Data/Hora alvo
            <input type="datetime-local" value={form.countdown_target_iso ? form.countdown_target_iso.slice(0,16) : ""}
              onChange={(e) => set("countdown_target_iso", e.target.value ? new Date(e.target.value).toISOString() : "")}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-target-input"/>
          </label>
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-sm">Posição
              <select value={form.countdown_position || "below_tagline"} onChange={(e) => set("countdown_position", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-position-select">
                <option value="below_badge">Centrado abaixo da badge "Edição"</option>
                <option value="center">Centrado horizontalmente no ecrã</option>
                <option value="below_logo">Abaixo do logo</option>
                <option value="below_tagline">Abaixo do subtítulo</option>
                <option value="below_buttons">Abaixo dos botões</option>
                <option value="below_lang">Abaixo dos botões Início/EN (canto sup. dir.)</option>
                <option value="header_below_buttons">Abaixo dos botões Início/EN (dentro do cabeçalho)</option>
                <option value="right_of_logo">À direita do logo (dentro do cabeçalho)</option>
                <option value="below_logo_corner">Canto sup. esquerdo (abaixo do logo)</option>
              </select>
            </label>
            <label className="block text-sm">Tamanho
              <select value={form.countdown_size || "md"} onChange={(e) => set("countdown_size", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-size-select">
                <option value="xxxs">Minúsculo</option><option value="xxs">Muito Pequeno</option><option value="xs">Extra Pequeno</option><option value="sm">Pequeno</option><option value="md">Médio</option>
                <option value="lg">Grande</option><option value="xl">Extra Grande</option>
              </select>
            </label>
            <label className="block text-sm">Tipo de letra
              <select value={form.countdown_font || "fredoka"} onChange={(e) => set("countdown_font", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-font-select">
                <option value="fredoka">Fredoka (arredondada)</option>
                <option value="outfit">Outfit (moderna)</option>
                <option value="nunito">Nunito (suave)</option>
                <option value="manrope">Manrope (clean)</option>
              </select>
            </label>
            <label className="block text-sm">Cor da etiqueta
              <ColorField value={form.countdown_label_color || "#FF6B6B"} onChange={(e) => set("countdown_label_color", e.target.value)}
                className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/>
            </label>
            <label className="block text-sm">Cor dos números
              <ColorField value={form.countdown_number_color || "#FFD93D"} onChange={(e) => set("countdown_number_color", e.target.value)}
                className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/>
            </label>
            <label className="block text-sm">Fundo dos cartões
              <ColorField value={form.countdown_number_bg || "#0B1D3A"} onChange={(e) => set("countdown_number_bg", e.target.value)}
                className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/>
            </label>
          </div>
          <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
            <p className="text-sm font-semibold mb-2">Indicadores a mostrar</p>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {[["countdown_show_days","Dias"],["countdown_show_hours","Horas"],["countdown_show_minutes","Minutos"],["countdown_show_seconds","Segundos"]].map(([field, lbl]) => (
                <label key={field} className="flex items-center gap-2 text-sm cursor-pointer rounded-lg border border-[#0B1D3A]/10 px-3 py-2">
                  <input type="checkbox" checked={form[field] !== false} onChange={(e) => set(field, e.target.checked)} className="h-4 w-4 accent-[#005F73]" data-testid={`toggle-${field}`} />
                  {lbl}
                </label>
              ))}
            </div>
          </div>
          <label className="block text-sm">Etiqueta (PT)
            <input value={form.countdown_label_pt || ""} onChange={(e) => set("countdown_label_pt", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/>
          </label>
          <label className="block text-sm">Label (EN)
            <input value={form.countdown_label_en || ""} onChange={(e) => set("countdown_label_en", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/>
          </label>
          <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
            <p className="text-sm font-semibold mb-2">Número grande (ex: "12") — tipo de letra e tamanho</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="block text-sm">Tipo de letra
                <select value={form.countdown_number_font || ""} onChange={(e) => set("countdown_number_font", e.target.value)}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-number-font">
                  <option value="">(herdar global)</option>
                  <option value="fredoka">Fredoka (arredondada)</option>
                  <option value="outfit">Outfit (moderna)</option>
                  <option value="nunito">Nunito (suave)</option>
                  <option value="manrope">Manrope (clean)</option>
                </select>
              </label>
              <label className="block text-sm">Tamanho (px) — 0 = automático
                <input type="number" min="0" value={form.countdown_number_size_px ?? 0}
                  onChange={(e) => set("countdown_number_size_px", e.target.value === "" ? 0 : parseInt(e.target.value, 10))}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-number-size"/>
              </label>
            </div>
          </div>
          <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
            <p className="text-sm font-semibold mb-2">Texto "Dias" (mostrado por baixo do número)</p>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <label className="block text-sm">Texto (PT)
                <input value={form.countdown_days_label_pt ?? ""} onChange={(e) => set("countdown_days_label_pt", e.target.value)}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-pt"/>
              </label>
              <label className="block text-sm">Text (EN)
                <input value={form.countdown_days_label_en ?? ""} onChange={(e) => set("countdown_days_label_en", e.target.value)}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-en"/>
              </label>
              <label className="block text-sm">Cor do texto
                <ColorField value={form.countdown_days_label_color || "#FF6B6B"} onChange={(e) => set("countdown_days_label_color", e.target.value)}
                  className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-color"/>
              </label>
              <label className="block text-sm">Tipo de letra
                <select value={form.countdown_days_label_font || ""} onChange={(e) => set("countdown_days_label_font", e.target.value)}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-font">
                  <option value="">(herdar global)</option>
                  <option value="fredoka">Fredoka (arredondada)</option>
                  <option value="outfit">Outfit (moderna)</option>
                  <option value="nunito">Nunito (suave)</option>
                  <option value="manrope">Manrope (clean)</option>
                </select>
              </label>
              <label className="block text-sm">Tamanho (px) — 0 = automático
                <input type="number" min="0" value={form.countdown_days_label_size_px ?? 0}
                  onChange={(e) => set("countdown_days_label_size_px", e.target.value === "" ? 0 : parseInt(e.target.value, 10))}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-days-label-size"/>
              </label>
            </div>
          </div>
          <div className="rounded-xl border border-[#0B1D3A]/10 p-3">
            <p className="text-sm font-semibold mb-2">Mensagem no fim do prazo (quando a contagem chega a zero)</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="block text-sm">Mensagem (PT)
                <input value={form.countdown_finished_msg_pt ?? ""} onChange={(e) => set("countdown_finished_msg_pt", e.target.value)}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-finished-pt"/>
              </label>
              <label className="block text-sm">Message (EN)
                <input value={form.countdown_finished_msg_en ?? ""} onChange={(e) => set("countdown_finished_msg_en", e.target.value)}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-finished-en"/>
              </label>
            </div>
          </div>
          <div className="rounded-xl border border-[#0B1D3A]/10 p-3 space-y-4">
            <p className="text-sm font-semibold">Avisos automáticos (banner junto à contagem)</p>
            <p className="text-xs text-[#0B1D3A]/50">Cada aviso aparece quando faltarem N dias (ou menos). Mostra-se sempre o aviso mais próximo do prazo.</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="block text-sm">Tipo de letra das mensagens
                <select value={form.countdown_message_font || ""} onChange={(e) => set("countdown_message_font", e.target.value)}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-message-font">
                  <option value="">(herdar global)</option>
                  <option value="fredoka">Fredoka (arredondada)</option>
                  <option value="outfit">Outfit (moderna)</option>
                  <option value="nunito">Nunito (suave)</option>
                  <option value="manrope">Manrope (clean)</option>
                </select>
              </label>
              <label className="block text-sm">Tamanho das mensagens (px) — 0 = automático
                <input type="number" min="0" value={form.countdown_message_size_px ?? 0}
                  onChange={(e) => set("countdown_message_size_px", e.target.value === "" ? 0 : parseInt(e.target.value, 10))}
                  className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="countdown-message-size"/>
              </label>
            </div>
            {[1, 2, 3].map((i) => (
              <div key={i} className="rounded-lg bg-[#0B1D3A]/[0.03] p-3 space-y-2">
                <div className="flex items-center justify-between gap-3 flex-wrap">
                  <label className="flex items-center gap-2 text-sm font-medium">
                    <input type="checkbox" checked={!!form[`countdown_reminder${i}_enabled`]}
                      onChange={(e) => set(`countdown_reminder${i}_enabled`, e.target.checked)}
                      className="h-4 w-4 accent-[#005F73]" data-testid={`reminder${i}-enabled`} />
                    Ativar aviso {i}
                  </label>
                  <label className="flex items-center gap-2 text-sm">
                    Dias antes
                    <input type="number" min="0" value={form[`countdown_reminder${i}_days`] ?? ""}
                      onChange={(e) => set(`countdown_reminder${i}_days`, e.target.value === "" ? null : parseInt(e.target.value, 10))}
                      className="w-20 px-2 py-1 rounded-lg border border-[#0B1D3A]/15" data-testid={`reminder${i}-days`} />
                  </label>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <label className="block text-sm">Mensagem (PT)
                    <input value={form[`countdown_reminder${i}_pt`] ?? ""} onChange={(e) => set(`countdown_reminder${i}_pt`, e.target.value)}
                      className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`reminder${i}-pt`} />
                  </label>
                  <label className="block text-sm">Message (EN)
                    <input value={form[`countdown_reminder${i}_en`] ?? ""} onChange={(e) => set(`countdown_reminder${i}_en`, e.target.value)}
                      className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid={`reminder${i}-en`} />
                  </label>
                </div>
              </div>
            ))}
          </div>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Ranking público</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <label className="flex items-center gap-2 text-sm mb-3">
            <input type="checkbox" checked={(form.ranking_top_n || 0) === 0}
              onChange={(e) => set("ranking_top_n", e.target.checked ? 0 : 10)} data-testid="ranking-show-all-checkbox"/>
            Mostrar todos os participantes
          </label>
          <label className={`block text-sm ${(form.ranking_top_n || 0) === 0 ? "opacity-40 pointer-events-none" : ""}`}>Nº de alunos a mostrar (Top N)
            <input type="number" min="1" max="100" value={form.ranking_top_n || 10}
              onChange={(e) => set("ranking_top_n", parseInt(e.target.value) || 10)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="ranking-top-input"/>
          </label>
          <label className="mt-3 flex items-center gap-2 text-sm">
            <input type="checkbox" checked={!!form.show_school_in_ranking}
              onChange={(e) => set("show_school_in_ranking", e.target.checked)} data-testid="show-school-checkbox"/>
            Mostrar escola no ranking público
          </label>
        </div>

        <button onClick={save} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#0B1D3A] text-white font-bold" data-testid="settings-save-btn">
          <Save size={16}/> Guardar
        </button>
      </div>

      <div className="space-y-4 max-w-2xl mt-8">
        <h2 className="font-outfit font-bold text-[#0B1D3A]/70">Jogo / Quiz</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3" data-testid="quiz-game-settings">
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-sm">Tamanho da fonte da pergunta
              <select value={form.quiz_question_font_size || "md"} onChange={(e) => set("quiz_question_font_size", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-font-size-select">
                <option value="sm">Pequeno</option>
                <option value="md">Médio</option>
                <option value="lg">Grande</option>
                <option value="xl">Extra Grande</option>
              </select>
            </label>
            <label className="block text-sm">Tamanho da imagem
              <select value={form.quiz_image_size || "md"} onChange={(e) => set("quiz_image_size", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-image-size-select">
                <option value="sm">Pequena</option>
                <option value="md">Média</option>
                <option value="lg">Grande</option>
                <option value="xl">Extra Grande</option>
              </select>
            </label>
          </div>
          <p className="text-xs text-[#0B1D3A]/50">O tempo total de cada quiz define-se na página <b>Quizzes</b> (campo "Tempo total").</p>
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-sm">Mensagem fim do tempo (PT)
              <input value={form.quiz_time_up_message_pt || ""} onChange={(e) => set("quiz_time_up_message_pt", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-timeup-pt-input"/>
            </label>
            <label className="block text-sm">Time-up message (EN)
              <input value={form.quiz_time_up_message_en || ""} onChange={(e) => set("quiz_time_up_message_en", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-timeup-en-input"/>
            </label>
            <label className="block text-sm">Texto botão "Sair" (PT)
              <input value={form.quiz_exit_label_pt || ""} onChange={(e) => set("quiz_exit_label_pt", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-label-pt-input"/>
            </label>
            <label className="block text-sm">"Exit" button text (EN)
              <input value={form.quiz_exit_label_en || ""} onChange={(e) => set("quiz_exit_label_en", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-label-en-input"/>
            </label>
            <label className="block text-sm">Confirmação de saída (PT)
              <input value={form.quiz_exit_confirm_pt || ""} onChange={(e) => set("quiz_exit_confirm_pt", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-confirm-pt-input"/>
            </label>
            <label className="block text-sm">Exit confirmation (EN)
              <input value={form.quiz_exit_confirm_en || ""} onChange={(e) => set("quiz_exit_confirm_en", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-confirm-en-input"/>
            </label>
            <label className="block text-sm">Botão "Continuar" (PT)
              <input value={form.quiz_exit_continue_pt || ""} onChange={(e) => set("quiz_exit_continue_pt", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-continue-pt-input"/>
            </label>
            <label className="block text-sm">"Continue" button (EN)
              <input value={form.quiz_exit_continue_en || ""} onChange={(e) => set("quiz_exit_continue_en", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-continue-en-input"/>
            </label>
            <label className="block text-sm">Botão "Desistir" (PT)
              <input value={form.quiz_exit_quit_pt || ""} onChange={(e) => set("quiz_exit_quit_pt", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-quit-pt-input"/>
            </label>
            <label className="block text-sm">"Give up" button (EN)
              <input value={form.quiz_exit_quit_en || ""} onChange={(e) => set("quiz_exit_quit_en", e.target.value)}
                className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="quiz-exit-quit-en-input"/>
            </label>
          </div>
        </div>
        <button onClick={save} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#0B1D3A] text-white font-bold" data-testid="settings-save-btn-game">
          <Save size={16}/> Guardar
        </button>
      </div>

      <div className="space-y-4 max-w-2xl mt-8">
        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Área de Professores e Encarregados (login)</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3" data-testid="account-login-settings">
          <p className="text-xs text-[#0B1D3A]/50">Controle quais métodos de início de sessão aparecem na área de conta (/account) e no formulário de inscrição.</p>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={form.account_email_enabled !== false}
              onChange={(e) => set("account_email_enabled", e.target.checked)}
              className="h-4 w-4 accent-[#005F73]" data-testid="account-email-enabled" />
            Entrar com email e palavra-passe
          </label>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={form.account_google_enabled !== false}
              onChange={(e) => set("account_google_enabled", e.target.checked)}
              className="h-4 w-4 accent-[#005F73]" data-testid="account-google-enabled" />
            Entrar com Google
          </label>
          <label className="flex items-center gap-2 text-sm font-medium">
            <input type="checkbox" checked={form.account_facebook_enabled !== false}
              onChange={(e) => set("account_facebook_enabled", e.target.checked)}
              className="h-4 w-4 accent-[#005F73]" data-testid="account-facebook-enabled" />
            Entrar com Facebook / Instagram
          </label>
          <p className="text-xs text-[#0B1D3A]/40">Nota: se desativar todos, o início de sessão fica indisponível, mas continua a ser possível inscrever turmas sem conta.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Termos e Política de Privacidade</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <label className="block text-sm">Termos e Condições (PT)
            <textarea value={form.terms_content_pt || ""} onChange={(e) => set("terms_content_pt", e.target.value)} rows="6" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="terms-pt"/>
          </label>
          <label className="block text-sm">Terms & Conditions (EN)
            <textarea value={form.terms_content_en || ""} onChange={(e) => set("terms_content_en", e.target.value)} rows="6" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="terms-en"/>
          </label>
          <label className="block text-sm">Política de Privacidade (PT)
            <textarea value={form.privacy_content_pt || ""} onChange={(e) => set("privacy_content_pt", e.target.value)} rows="6" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="privacy-pt"/>
          </label>
          <label className="block text-sm">Privacy Policy (EN)
            <textarea value={form.privacy_content_en || ""} onChange={(e) => set("privacy_content_en", e.target.value)} rows="6" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid="privacy-en"/>
          </label>
          <p className="text-xs text-[#0B1D3A]/50">Visível em /terms e /privacy e nos links do rodapé. A aceitação é obrigatória nos formulários de inscrição e de competição.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Contactos no cabeçalho (Email / WhatsApp)</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={!!form.contact_email_enabled} onChange={(e) => set("contact_email_enabled", e.target.checked)} data-testid="contact-email-enabled" />
            Mostrar botão de email no cabeçalho
          </label>
          <label className="block text-sm">Email de contacto (PT)
            <input type="email" value={form.contact_email || ""} onChange={(e) => set("contact_email", e.target.value)}
              placeholder="contacto@exemplo.pt"
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-email-input"/>
          </label>
          <label className="block text-sm">Contact email (EN)
            <input type="email" value={form.contact_email_en || ""} onChange={(e) => set("contact_email_en", e.target.value)}
              placeholder="contact@example.com"
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-email-en-input"/>
          </label>
          <label className="flex items-center gap-2 text-sm mt-3">
            <input type="checkbox" checked={!!form.contact_whatsapp_enabled} onChange={(e) => set("contact_whatsapp_enabled", e.target.checked)} data-testid="contact-whatsapp-enabled" />
            Mostrar botão de WhatsApp no cabeçalho
          </label>
          <label className="block text-sm">Número WhatsApp PT (formato internacional, ex: 351912345678)
            <input value={form.contact_whatsapp || ""} onChange={(e) => set("contact_whatsapp", e.target.value)}
              placeholder="351912345678"
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-whatsapp-input"/>
          </label>
          <label className="block text-sm">WhatsApp number EN
            <input value={form.contact_whatsapp_en || ""} onChange={(e) => set("contact_whatsapp_en", e.target.value)}
              placeholder="441234567890"
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="contact-whatsapp-en-input"/>
          </label>
          <label className="block text-sm">Mensagem predefinida WhatsApp (PT)
            <input value={form.whatsapp_default_message_pt || ""} onChange={(e) => set("whatsapp_default_message_pt", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/>
          </label>
          <label className="block text-sm">WhatsApp default message (EN)
            <input value={form.whatsapp_default_message_en || ""} onChange={(e) => set("whatsapp_default_message_en", e.target.value)}
              className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/>
          </label>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Rodapé (faixa)</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <label className="block text-sm">Texto (PT)
            <textarea value={form.footer_text_pt || ""} onChange={(e) => set("footer_text_pt", e.target.value)} rows="2" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-pt-input"/>
          </label>
          <label className="block text-sm">Text (EN)
            <textarea value={form.footer_text_en || ""} onChange={(e) => set("footer_text_en", e.target.value)} rows="2" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-en-input"/>
          </label>
          <div className="grid grid-cols-2 gap-3">
            <label className="block text-sm">Fundo da faixa<ColorField value={form.footer_bg_color || "#0B1D3A"} onChange={(e) => set("footer_bg_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/></label>
            <label className="block text-sm">Cor do texto<ColorField value={form.footer_text_color || "#FFFFFF"} onChange={(e) => set("footer_text_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15"/></label>
          </div>
          <div className="pt-3 mt-1 border-t border-[#0B1D3A]/10 grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Email de contacto<input value={form.footer_email || ""} onChange={(e) => set("footer_email", e.target.value)} placeholder="info@eudactica.com" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-email-input"/></label>
            <label className="block text-sm">Telefone<input value={form.footer_phone || ""} onChange={(e) => set("footer_phone", e.target.value)} placeholder="+351 965548578" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-phone-input"/></label>
            <label className="block text-sm">WhatsApp (só dígitos)<input value={form.footer_whatsapp || ""} onChange={(e) => set("footer_whatsapp", e.target.value)} placeholder="351965548578" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-whatsapp-input"/></label>
            <label className="block text-sm">Livro de Reclamações (URL)<input value={form.footer_reclamacoes_url || ""} onChange={(e) => set("footer_reclamacoes_url", e.target.value)} placeholder="https://www.livroreclamacoes.pt/" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-reclamacoes-input"/></label>
            <label className="block text-sm">Instagram (URL)<input value={form.social_instagram || ""} onChange={(e) => set("social_instagram", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="social-instagram-input"/></label>
            <label className="block text-sm">Facebook (URL)<input value={form.social_facebook || ""} onChange={(e) => set("social_facebook", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="social-facebook-input"/></label>
            <label className="block text-sm">YouTube (URL)<input value={form.social_youtube || ""} onChange={(e) => set("social_youtube", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="social-youtube-input"/></label>
          </div>
          <div className="pt-3 mt-1 border-t border-[#0B1D3A]/10 grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Newsletter — Título (PT)<input value={form.newsletter_title_pt || ""} onChange={(e) => set("newsletter_title_pt", e.target.value)} placeholder="Newsletter" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/></label>
            <label className="block text-sm">Newsletter — Title (EN)<input value={form.newsletter_title_en || ""} onChange={(e) => set("newsletter_title_en", e.target.value)} placeholder="Newsletter" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/></label>
            <label className="block text-sm">Newsletter — Subtítulo (PT)<input value={form.newsletter_subtitle_pt || ""} onChange={(e) => set("newsletter_subtitle_pt", e.target.value)} placeholder="Um passo à frente!" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/></label>
            <label className="block text-sm">Newsletter — Subtitle (EN)<input value={form.newsletter_subtitle_en || ""} onChange={(e) => set("newsletter_subtitle_en", e.target.value)} placeholder="One step ahead!" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15"/></label>
          </div>
          <p className="text-xs text-[#0B1D3A]/50">O "Texto" acima aparece como copyright no fundo do rodapé. Os subscritores da newsletter ficam acessíveis em GET /api/admin/newsletter.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Diplomas</h2>
        <BgUploader label="Template do diploma (imagem A4 paisagem)" field="diploma_template_path" ref_={null} />
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <p className="text-sm font-semibold text-[#0B1D3A]">Posicionamento e estilo de cada texto</p>
            <label className="flex items-center gap-2 text-sm">Cor base do texto<ColorField value={form.diploma_text_color || "#0B1D3A"} onChange={(e) => set("diploma_text_color", e.target.value)} className="h-9 w-14 rounded-lg border border-[#0B1D3A]/15"/></label>
          </div>
          <p className="text-xs text-[#0B1D3A]/55">X/Y em fração da página (0–1). X: 0 = esquerda, 0.5 = centro, 1 = direita. Y: 0 = base, 1 = topo. Funciona com ou sem imagem de template.</p>
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="text-left text-[#0B1D3A]/60 border-b border-[#0B1D3A]/10">
                  <th className="py-2 pr-2">Elemento</th>
                  <th className="py-2 px-1">Visível</th>
                  <th className="py-2 px-1">X</th>
                  <th className="py-2 px-1">Y</th>
                  <th className="py-2 px-1">Tam.</th>
                  <th className="py-2 px-1">Fonte</th>
                  <th className="py-2 px-1">Alinh.</th>
                  <th className="py-2 px-1">Cor</th>
                </tr>
              </thead>
              <tbody>
                {DIPLOMA_ELEMENTS.map(([key, label]) => (
                  <tr key={key} className="border-b border-[#0B1D3A]/5" data-testid={`diploma-el-${key}`}>
                    <td className="py-1.5 pr-2 font-medium text-[#0B1D3A] whitespace-nowrap">{label}</td>
                    <td className="py-1.5 px-1 text-center"><input type="checkbox" checked={!!getL(key, "visible")} onChange={(e) => setL(key, "visible", e.target.checked)} data-testid={`diploma-${key}-visible`}/></td>
                    <td className="py-1.5 px-1"><input type="number" step="0.01" min="0" max="1" value={getL(key, "x")} onChange={(e) => setL(key, "x", parseFloat(e.target.value))} className="w-16 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-x`}/></td>
                    <td className="py-1.5 px-1"><input type="number" step="0.01" min="0" max="1" value={getL(key, "y")} onChange={(e) => setL(key, "y", parseFloat(e.target.value))} className="w-16 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-y`}/></td>
                    <td className="py-1.5 px-1"><input type="number" min="6" max="120" value={getL(key, "size")} onChange={(e) => setL(key, "size", parseInt(e.target.value) || 12)} className="w-14 px-2 py-1 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-size`}/></td>
                    <td className="py-1.5 px-1">
                      <select value={getL(key, "font")} onChange={(e) => setL(key, "font", e.target.value)} className="px-1.5 py-1 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`diploma-${key}-font`}>
                        <option value="regular">Normal</option>
                        <option value="bold">Negrito</option>
                        <option value="italic">Itálico</option>
                      </select>
                    </td>
                    <td className="py-1.5 px-1">
                      <select value={getL(key, "align")} onChange={(e) => setL(key, "align", e.target.value)} className="px-1.5 py-1 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`diploma-${key}-align`}>
                        <option value="left">Esq.</option>
                        <option value="center">Centro</option>
                        <option value="right">Dir.</option>
                      </select>
                    </td>
                    <td className="py-1.5 px-1"><ColorField value={getL(key, "color") || (form.diploma_text_color || "#0B1D3A")} onChange={(e) => setL(key, "color", e.target.value)} className="h-7 w-10 rounded border border-[#0B1D3A]/15" data-testid={`diploma-${key}-color`}/></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-xs text-[#0B1D3A]/60">Textos do diploma (usados no modelo automático quando <b>não</b> há imagem de template carregada):</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Título (PT)<input value={form.diploma_title_pt || ""} onChange={(e) => set("diploma_title_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-title-pt"/></label>
            <label className="block text-sm">Title (EN)<input value={form.diploma_title_en || ""} onChange={(e) => set("diploma_title_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-title-en"/></label>
            <label className="block text-sm">Subtítulo (PT)<input value={form.diploma_subtitle_pt || ""} onChange={(e) => set("diploma_subtitle_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-subtitle-pt"/></label>
            <label className="block text-sm">Subtitle (EN)<input value={form.diploma_subtitle_en || ""} onChange={(e) => set("diploma_subtitle_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-subtitle-en"/></label>
            <label className="block text-sm">Rodapé (PT)<input value={form.diploma_footer_pt || ""} onChange={(e) => set("diploma_footer_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-footer-pt"/></label>
            <label className="block text-sm">Footer (EN)<input value={form.diploma_footer_en || ""} onChange={(e) => set("diploma_footer_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-footer-en"/></label>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Texto do diploma (PT) — surge centrado, por baixo da escola
              <textarea value={form.diploma_message_pt || ""} onChange={(e) => set("diploma_message_pt", e.target.value)} rows="3" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-message-pt" placeholder="Ex.: Um especial agradecimento pela participação no concurso de Natal."/></label>
            <label className="block text-sm">Diploma text (EN) — appears centered, below the school
              <textarea value={form.diploma_message_en || ""} onChange={(e) => set("diploma_message_en", e.target.value)} rows="3" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="diploma-message-en" placeholder="E.g.: A special thank you for taking part in the Christmas contest."/></label>
          </div>
          <p className="text-xs text-[#0B1D3A]/60">Pré-visualiza um diploma em <code>/api/diploma/&lt;participation_id&gt;?lang=pt</code>. Para enviar a todos os participantes de um concurso, usa o botão "Enviar diplomas" na página de Resultados.</p>
          <div className="flex flex-wrap gap-3 pt-1">
            <button type="button" onClick={() => window.open(`${backendUrl}/api/diploma/preview?lang=pt`, "_blank", "noopener")} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#FF6B6B] text-white font-bold text-sm" data-testid="diploma-preview-pt-btn">
              <Eye size={15}/> Pré-visualizar diploma (PT)
            </button>
            <button type="button" onClick={() => window.open(`${backendUrl}/api/diploma/preview?lang=en`, "_blank", "noopener")} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#005F73] text-white font-bold text-sm" data-testid="diploma-preview-en-btn">
              <Eye size={15}/> Preview diploma (EN)
            </button>
          </div>
          <p className="text-[11px] text-[#0B1D3A]/45">Guarda as alterações antes de pré-visualizar para veres os textos atualizados.</p>
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Autorização Parental (disponível para download — já não é anexada ao email)</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <PdfUploader label="PDF Autorização Parental (PT)" field="parental_auth_pdf_pt" testId="parental-pdf-pt" />
          <PdfUploader label="Parental Authorization PDF (EN)" field="parental_auth_pdf_en" testId="parental-pdf-en" />
        </div>

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-4">Pagamento & Resultados</h2>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <p className="text-xs text-[#0B1D3A]/60">Valor de inscrição <b>por aluno</b> usado quando o concurso não tem preço próprio definido. O total = valor por aluno × nº de alunos.</p>
          <div className="grid grid-cols-2 gap-3 max-w-md">
            <label className="block text-sm">Valor por aluno (EUR €)
              <input type="number" step="0.01" min="0" value={form.enrollment_price_eur ?? 0.50} onChange={(e) => set("enrollment_price_eur", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="enrollment-price-eur"/>
            </label>
            <label className="block text-sm">Valor por aluno (GBP £)
              <input type="number" step="0.01" min="0" value={form.enrollment_price_gbp ?? 0.40} onChange={(e) => set("enrollment_price_gbp", parseFloat(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="enrollment-price-gbp"/>
            </label>
          </div>
          <p className="text-xs text-[#0B1D3A]/60 pt-2">Instruções/dados de pagamento incluídos no email de confirmação de inscrição (ex.: titular, IBAN, banco, referência).</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="block text-sm">Dados de pagamento (PT)
              <textarea rows="5" value={form.payment_instructions_pt || ""} onChange={(e) => set("payment_instructions_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="payment-instructions-pt"/>
            </label>
            <label className="block text-sm">Payment details (EN)
              <textarea rows="5" value={form.payment_instructions_en || ""} onChange={(e) => set("payment_instructions_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="payment-instructions-en"/>
            </label>
          </div>
          <label className="block text-sm max-w-xs">Nº de alunos mostrados nos resultados (0 = todos)
            <input type="number" min="0" value={form.results_show_count ?? 10} onChange={(e) => set("results_show_count", parseInt(e.target.value) || 0)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="results-show-count"/>
          </label>
        </div>

        <button onClick={save} className="inline-flex items-center gap-2 px-5 py-2.5 rounded-lg bg-[#0B1D3A] text-white font-bold">
          <Save size={16}/> Guardar
        </button>
      </div>
    </div>
  );
}
