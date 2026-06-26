import React, { useEffect, useState, useRef } from "react";
import api from "../../lib/api";
import { useApp } from "../../contexts/AppContext";
import { toast } from "sonner";
import { Save, Image as ImageIcon, Eye, Music, Volume2, Languages } from "lucide-react";
import CornerLaptopEditor from "../../components/CornerLaptopEditor";
import HeroLogoEditor from "../../components/HeroLogoEditor";
import PromoCardEditor from "../../components/PromoCardEditor";
import ColorField from "../../components/ColorField";
import { ColorSelect } from "../../components/ClayCard";
import { FONT_OPTIONS } from "../../lib/fontOptions";
import AdminBackgroundSection from "../../components/admin/AdminBackgroundSection";
import AdminPromoCard1Section from "../../components/admin/AdminPromoCard1Section";
import AdminCountdownSection from "../../components/admin/AdminCountdownSection";
import AdminContentSection from "../../components/admin/AdminContentSection";

const NEW_OVERLAY = { enabled: true, image_path: "", image_path_en: "", fit: "cover", position: "center", blend: "normal", blur: 0, opacity: 100, zoom: 1, ken_burns: false, parallax: false, anim_mode: "static", delay: 0, fade: 1, visible: 3, interval: 3 };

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
  qr:       { x: 0.86, y: 0.20, size: 92, visible: true },
};

export default function AdminSettings({ variant = "base" }) {
  const { settings, refreshSettings } = useApp();
  const [form, setForm] = useState(settings);
  const [previewLang, setPreviewLang] = useState("pt");
  const [syncing, setSyncing] = useState(false);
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

  const syncEn = async () => {
    if (!window.confirm("Traduzir e copiar TODA a configuração da Home PT para EN?\n\nIsto substitui os textos EN existentes (o logótipo EN é mantido, imagens/música são copiadas e os links mantêm-se). Pode demorar cerca de 30 segundos.")) return;
    setSyncing(true);
    try {
      const { data } = await api.post("/admin/i18n/sync-pt-to-en");
      toast.success(`EN sincronizado: ${data.translated_fields} campos + ${data.translated_texts} textos + ${data.side_buttons} botões`);
      await refreshSettings();
      if (!isX) { const r = await api.get("/admin/settings/base"); setForm(r.data); dirty.current = new Set(); }
    } catch (e) { toast.error("Falha na sincronização EN"); }
    finally { setSyncing(false); }
  };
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
  const cl = form.corner_laptop || {};
  const setCL = (key, val) => { dirty.current.add("corner_laptop"); setForm((f) => ({ ...f, corner_laptop: { ...(f.corner_laptop || {}), [key]: val } })); };
  const uploadCL = async (file, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setCL(key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
  const pc2 = form.promo_card_2 || {};
  const setPC2 = (key, val) => { dirty.current.add("promo_card_2"); setForm((f) => ({ ...f, promo_card_2: { ...(f.promo_card_2 || {}), [key]: val } })); };
  const uploadPC2 = async (file, key) => { try { const fd = new FormData(); fd.append("file", file); const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } }); setPC2(key, data.path); toast.success("Imagem carregada"); } catch (e) { toast.error("Upload falhou"); } };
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

      <div className="rounded-2xl bg-[#2D6A4F]/[0.07] border border-[#2D6A4F]/25 px-4 py-3 mb-6 max-w-2xl" data-testid="i18n-sync-box">
        <button onClick={syncEn} disabled={syncing} data-testid="i18n-sync-btn"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2D6A4F] hover:bg-[#245a42] text-white font-bold transition-colors disabled:opacity-60">
          <Languages size={16} /> {syncing ? "A traduzir PT → EN..." : "Sincronizar EN a partir do PT (traduzir com IA)"}
        </button>
        <p className="text-xs text-[#0B1D3A]/55 mt-2">Copia toda a Home PT para EN e traduz os textos com IA (botões, badge, contagem, rodapé, etc.). <b>Mantém o logótipo EN</b> e os links; copia imagens/música. <b>Substitui</b> os textos EN existentes.</p>
      </div>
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
            <AdminBackgroundSection
              form={form} set={set} applyBgMode={applyBgMode} backendUrl={backendUrl} ptRef={ptRef} enRef={enRef}
              overlays={overlays} setOverlay={setOverlay} addOverlay={addOverlay} removeOverlay={removeOverlay}
              dupOverlay={dupOverlay} moveOverlay={moveOverlay} uploadOverlay={uploadOverlay}
              Toggle={Toggle} BgUploader={BgUploader} />
            <AdminPromoCard1Section
              pc={pc} setPC={setPC} uploadPC={uploadPC} previewLang={previewLang} setPreviewLang={setPreviewLang} backendUrl={backendUrl} />

            <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Caixa inferior (sobre a imagem de fundo)</h2>
            <p className="text-xs text-[#0B1D3A]/50 -mt-2">2ª caixa, centrada ao fundo da imagem de fundo. Mesmas opções do Cartão promocional. Por defeito é branca com texto escuro.</p>
            <PromoCardEditor pc={pc2} setPC={setPC2} uploadPC={uploadPC2} backendUrl={backendUrl} />

            <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Logótipo principal + Badge (zona central)</h2>
            <p className="text-xs text-[#0B1D3A]/50 -mt-2">Carrega a imagem do logótipo (PT/EN) e configura o badge (texto editável, cores, efeitos e tempo de entrada).</p>
            <HeroLogoEditor hl={hl} setHL={setHL} uploadHL={uploadHL} backendUrl={backendUrl} />
          </div>
        )}

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Portátil + Etiqueta (canto inferior direito)</h2>
        <p className="text-xs text-[#0B1D3A]/50 -mt-2">Portátil em CSS com imagem/gradiente no ecrã e balão editável (ex.: "Experimenta o jogo!"). Fica fixo no canto inferior direito.</p>
        <CornerLaptopEditor cl={cl} setCL={setCL} uploadCL={uploadCL} backendUrl={backendUrl} />

        <AdminCountdownSection form={form} set={set} previewLang={previewLang} setPreviewLang={setPreviewLang} />

        <h2 className="font-outfit font-bold text-[#0B1D3A]/70 mt-6">Rodapé & Newsletter</h2>
        <p className="text-xs text-[#0B1D3A]/50 -mt-2">Contactos, redes sociais, newsletter, botão de subscrição e links legais do rodapé.</p>

        {/* Contactos + redes sociais */}
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <p className="text-sm font-semibold text-[#0B1D3A]/80">Contactos e redes sociais</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-sm">Email
              <input value={form.footer_email || ""} onChange={(e) => set("footer_email", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-email-input" />
            </label>
            <label className="block text-sm">Telefone
              <input value={form.footer_phone || ""} onChange={(e) => set("footer_phone", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-phone-input" />
            </label>
            <label className="block text-sm">WhatsApp (só dígitos)
              <input value={form.footer_whatsapp || ""} onChange={(e) => set("footer_whatsapp", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-whatsapp-input" />
            </label>
            <label className="block text-sm">Cor de fundo do rodapé
              <ColorField value={form.footer_bg_color || "#0B1D3A"} onChange={(e) => set("footer_bg_color", e.target.value)} className="w-full mt-1 h-10 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-bg-color" />
            </label>
            <label className="block text-sm">Instagram (URL)
              <input value={form.social_instagram || ""} onChange={(e) => set("social_instagram", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-instagram-input" />
            </label>
            <label className="block text-sm">Facebook (URL)
              <input value={form.social_facebook || ""} onChange={(e) => set("social_facebook", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-facebook-input" />
            </label>
            <label className="block text-sm">YouTube (URL)
              <input value={form.social_youtube || ""} onChange={(e) => set("social_youtube", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-youtube-input" />
            </label>
          </div>
          <label className="block text-sm">Copyright (PT)
            <input value={form.footer_text_pt || ""} onChange={(e) => set("footer_text_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-copyright-pt" />
          </label>
          <label className="block text-sm">Copyright (EN)
            <input value={form.footer_text_en || ""} onChange={(e) => set("footer_text_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-copyright-en" />
          </label>
        </div>

        {/* Newsletter + botão Subscrever */}
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <p className="text-sm font-semibold text-[#0B1D3A]/80">Newsletter e botão "Subscrever"</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <label className="block text-sm">Título (PT)
              <input value={form.newsletter_title_pt || ""} onChange={(e) => set("newsletter_title_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="newsletter-title-pt" />
            </label>
            <label className="block text-sm">Title (EN)
              <input value={form.newsletter_title_en || ""} onChange={(e) => set("newsletter_title_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="newsletter-title-en" />
            </label>
            <label className="block text-sm">Subtítulo (PT)
              <input value={form.newsletter_subtitle_pt || ""} onChange={(e) => set("newsletter_subtitle_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="newsletter-subtitle-pt" />
            </label>
            <label className="block text-sm">Subtitle (EN)
              <input value={form.newsletter_subtitle_en || ""} onChange={(e) => set("newsletter_subtitle_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="newsletter-subtitle-en" />
            </label>
            <label className="block text-sm">Texto do botão (PT)
              <input value={form.footer_subscribe_label_pt ?? "SUBSCREVER"} onChange={(e) => set("footer_subscribe_label_pt", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-subscribe-label-pt" />
            </label>
            <label className="block text-sm">Button text (EN)
              <input value={form.footer_subscribe_label_en ?? "SUBSCRIBE"} onChange={(e) => set("footer_subscribe_label_en", e.target.value)} className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="footer-subscribe-label-en" />
            </label>
          </div>
          <label className="block text-sm">Cor do botão "Subscrever"
            <ColorSelect value={form.footer_subscribe_color || "gold"} onChange={(v) => set("footer_subscribe_color", v)}
              testId="footer-subscribe-color" className="w-full mt-1 px-3 py-2 rounded-lg border border-[#0B1D3A]/15" />
          </label>
          <p className="text-xs text-[#0B1D3A]/50">O botão herda o formato/efeito/tipo de letra global dos botões da Home (Definições X), mantendo esta cor.</p>
        </div>

        {/* Links legais */}
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-3">
          <p className="text-sm font-semibold text-[#0B1D3A]/80">Links legais (rodapé inferior)</p>
          {[
            ["footer_terms_enabled", "footer_terms_url", "Termos e Condições", "/terms", "footer-terms"],
            ["footer_privacy_enabled", "footer_privacy_url", "Política de Privacidade", "/privacy", "footer-privacy"],
            ["footer_reclamacoes_enabled", "footer_reclamacoes_url", "Livro de Reclamações", "https://www.livroreclamacoes.pt/", "footer-reclamacoes"],
          ].map(([enField, urlField, label, ph, tid]) => (
            <div key={enField} className="flex items-center gap-3 rounded-xl border border-[#0B1D3A]/10 p-3">
              <button type="button" onClick={() => set(enField, form[enField] === false)} data-testid={`${tid}-toggle`}
                className={`w-12 h-7 rounded-full transition shrink-0 ${form[enField] !== false ? "bg-[#005F73]" : "bg-[#0B1D3A]/15"} relative`}>
                <span className={`absolute top-1 ${form[enField] !== false ? "left-6" : "left-1"} w-5 h-5 rounded-full bg-white transition-all`} />
              </button>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold text-[#0B1D3A]">{label}</p>
                <input value={form[urlField] ?? ph} onChange={(e) => set(urlField, e.target.value)} placeholder={ph}
                  className="w-full mt-1 px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 font-mono text-xs" data-testid={`${tid}-url`} />
              </div>
            </div>
          ))}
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

      <AdminContentSection
        form={form} set={set} save={save} getL={getL} setL={setL}
        BgUploader={BgUploader} PdfUploader={PdfUploader} backendUrl={backendUrl} />
    </div>
  );
}
