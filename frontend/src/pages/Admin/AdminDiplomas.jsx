import React, { useEffect, useMemo, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { ArrowLeft, Save, Upload, Copy, Eye, Zap } from "lucide-react";
import { Link } from "react-router-dom";

const TIERS = [
  { key: "diamond", label: "Diamond", color: "#3B82F6", desc: "Top 15% (mais rápidos)" },
  { key: "sapphire", label: "Sapphire", color: "#1E40AF", desc: "15–30%" },
  { key: "amethyst", label: "Amethyst", color: "#A855F7", desc: "30–50%" },
  { key: "quartz", label: "Quartz", color: "#CA8A04", desc: "> 50%" },
];
const LANGS = [
  { key: "pt", label: "PT-PT", flag: "🇵🇹" },
  { key: "br", label: "PT-BR", flag: "🇧🇷" },
  { key: "en", label: "EN", flag: "🇬🇧" },
];
const VARS = [
  "{nome}", "{escola}", "{quiz}", "{tempo_feito}", "{ranking}",
  "{tempo_medio_dos_partipantes}", "{total_participantes}",
];

const FIELD_COUNT = 6;


function PrerenderButton() {
  // Fire-and-forget: ask the backend to warm the diploma cache in the
  // background. We poll the /status endpoint every 2 s and show progress so
  // the admin knows when it's safe to publish diplomas to the public.
  const [job, setJob] = useState(null);
  const [polling, setPolling] = useState(false);
  useEffect(() => {
    if (!polling) return;
    let stop = false;
    const tick = async () => {
      try {
        const r = await api.get("/admin/diplomas-v2/prerender/status");
        if (!stop) setJob(r.data);
        if (r.data?.state !== "running") { stop = true; setPolling(false); }
      } catch (_) { stop = true; setPolling(false); }
      if (!stop) setTimeout(tick, 2000);
    };
    tick();
    return () => { stop = true; };
  }, [polling]);
  const start = async () => {
    if (!window.confirm("Pré-gerar todos os diplomas em segundo plano?\n\nCorre em paralelo com o site mas num pool controlado para não afetar os quizzes. Faz isto fora de horários de prova.")) return;
    try {
      const r = await api.post("/admin/diplomas-v2/prerender", {});
      setJob(r.data);
      setPolling(true);
      toast.success("Pré-geração iniciada em segundo plano.");
    } catch (e) {
      toast.error(e.response?.data?.detail || "Erro a iniciar pré-geração");
    }
  };
  const isRunning = job?.state === "running";
  const pct = job?.total ? Math.round(100 * (job.done || 0) / job.total) : 0;
  return (
    <button
      onClick={start}
      disabled={isRunning}
      className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-[#FFB703]/15 hover:bg-[#FFB703]/30 border border-[#FFB703]/40 text-[#0B1D3A] text-sm font-semibold disabled:opacity-60"
      data-testid="dv2-prerender-btn"
      title="Gera todos os PDFs em cache para que os downloads sejam quase instantâneos"
    >
      <Zap size={15} />
      {isRunning
        ? `A pré-gerar ${job.done || 0}/${job.total || "?"} (${pct}%)`
        : job?.state === "done"
          ? `Pré-geração concluída (${job.done}/${job.total})`
          : "Pré-gerar diplomas"}
    </button>
  );
}

function FieldEditor({ field, onChange, fonts, idx }) {
  const upd = (k, v) => onChange({ ...field, [k]: v });
  return (
    <div className="rounded-xl border border-[#0B1D3A]/10 bg-white p-3 space-y-2" data-testid={`dv2-field-${idx}`}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-bold text-[#0B1D3A]/70">Campo {idx + 1}</span>
        <span className="text-[10px] text-[#0B1D3A]/40">vazio = não aparece</span>
      </div>
      <textarea
        value={field.text || ""}
        onChange={(e) => upd("text", e.target.value)}
        rows={2}
        placeholder={`Ex.: Parabéns {nome}! (deixa vazio para não aparecer)`}
        className="w-full px-2 py-1.5 rounded-lg border border-[#0B1D3A]/15 text-sm font-mono"
        data-testid={`dv2-field-${idx}-text`}
      />
      <div className="grid grid-cols-3 gap-2 text-xs">
        <label className="flex flex-col">Fonte
          <select value={field.font || "helvetica"} onChange={(e) => upd("font", e.target.value)}
            className="mt-1 px-2 py-1 rounded-md border border-[#0B1D3A]/15" data-testid={`dv2-field-${idx}-font`}>
            {fonts.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
          </select>
        </label>
        <label className="flex flex-col">Tamanho
          <input type="number" min="6" max="200" value={field.size || 20}
            onChange={(e) => upd("size", parseInt(e.target.value) || 20)}
            className="mt-1 px-2 py-1 rounded-md border border-[#0B1D3A]/15" data-testid={`dv2-field-${idx}-size`} />
        </label>
        <label className="flex flex-col">Cor
          <input type="color" value={field.color || "#0B1D3A"}
            onChange={(e) => upd("color", e.target.value)}
            className="mt-1 h-7 w-full rounded-md border border-[#0B1D3A]/15" data-testid={`dv2-field-${idx}-color`} />
        </label>
      </div>
      <div className="grid grid-cols-3 gap-2 text-xs">
        <label className="flex flex-col">X (-100 … 100)
          <input type="number" min="-100" max="100" value={field.x ?? 0}
            onChange={(e) => upd("x", parseFloat(e.target.value) || 0)}
            className="mt-1 px-2 py-1 rounded-md border border-[#0B1D3A]/15" data-testid={`dv2-field-${idx}-x`} />
        </label>
        <label className="flex flex-col">Y (-100 … 100)
          <input type="number" min="-100" max="100" value={field.y ?? 0}
            onChange={(e) => upd("y", parseFloat(e.target.value) || 0)}
            className="mt-1 px-2 py-1 rounded-md border border-[#0B1D3A]/15" data-testid={`dv2-field-${idx}-y`} />
        </label>
        <label className="flex flex-col">Alinhamento
          <select value={field.align || "center"} onChange={(e) => upd("align", e.target.value)}
            className="mt-1 px-2 py-1 rounded-md border border-[#0B1D3A]/15" data-testid={`dv2-field-${idx}-align`}>
            <option value="left">Esquerda</option>
            <option value="center">Centro</option>
            <option value="right">Direita</option>
          </select>
        </label>
      </div>
    </div>
  );
}

export default function AdminDiplomas() {
  const [cfg, setCfg] = useState(null);
  const [fonts, setFonts] = useState([]);
  const [activeTier, setActiveTier] = useState("diamond");
  const [activeLang, setActiveLang] = useState("pt");
  const [saving, setSaving] = useState(false);

  const load = async () => {
    try {
      const [cRes, fRes] = await Promise.all([
        api.get("/admin/diplomas-v2"),
        api.get("/diploma-v2/fonts"),
      ]);
      setCfg(cRes.data);
      setFonts(fRes.data.fonts || []);
    } catch (e) {
      toast.error("Erro a carregar configuração");
    }
  };
  useEffect(() => { load(); }, []);

  const tierLang = cfg?.tiers?.[activeTier]?.[activeLang] || null;
  const setTierLang = (upd) => {
    setCfg({
      ...cfg,
      tiers: {
        ...cfg.tiers,
        [activeTier]: {
          ...cfg.tiers[activeTier],
          [activeLang]: { ...tierLang, ...upd },
        },
      },
    });
  };
  const setField = (idx, newField) => {
    const fields = [...(tierLang.fields || [])];
    fields[idx] = newField;
    setTierLang({ fields });
  };

  const copyFromDiamond = () => {
    if (activeTier === "diamond") return;
    if (!window.confirm(`Copiar os campos, fontes, tamanhos e cores do Diamond (${LANGS.find(l => l.key === activeLang).label}) para ${TIERS.find(t => t.key === activeTier).label} (${LANGS.find(l => l.key === activeLang).label})?\n\nO caminho da imagem do template NÃO é copiado.`)) return;
    const src = cfg.tiers.diamond[activeLang];
    setTierLang({ fields: JSON.parse(JSON.stringify(src.fields || [])) });
  };

  const copyFromPtPt = () => {
    // Replicate everything from PT-PT into the current language. Deep-cloned so
    // later edits in PT-BR/EN don't accidentally mutate the PT-PT source.
    // Users can run this again at any time to re-sync from the latest PT-PT.
    if (activeLang === "pt") return;
    const sourceLabel = "PT-PT";
    const targetLabel = LANGS.find(l => l.key === activeLang)?.label || activeLang;
    const msg = `Replicar todas as definições de ${sourceLabel} para ${targetLabel} neste tier?\n\n• Imagem do diploma\n• Imagem da assinatura + posição/efeitos\n• Todos os campos (textos, fontes, tamanhos, cores, posições)\n\nQualquer alteração anterior em ${targetLabel} será substituída. Pode voltar a carregar este botão para sincronizar de novo.`;
    if (!window.confirm(msg)) return;
    const src = cfg?.tiers?.[activeTier]?.pt;
    if (!src) { toast.error("Sem definições PT-PT para copiar"); return; }
    setCfg({
      ...cfg,
      tiers: {
        ...cfg.tiers,
        [activeTier]: {
          ...cfg.tiers[activeTier],
          [activeLang]: JSON.parse(JSON.stringify(src)),
        },
      },
    });
    toast.success(`Definições copiadas de PT-PT para ${targetLabel}. Clique em "Guardar" para aplicar.`);
  };

  const save = async () => {
    setSaving(true);
    try {
      await api.put("/admin/diplomas-v2", cfg);
      toast.success("Diplomas guardados");
    } catch (e) { toast.error("Erro ao gravar"); }
    finally { setSaving(false); }
  };

  const uploadTemplate = async (ev) => {
    const file = ev.target.files && ev.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("tier", activeTier);
    fd.append("lang", activeLang);
    fd.append("file", file);
    try {
      const { data } = await api.post("/admin/diplomas-v2/upload-template", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setTierLang({ template_path: data.path });
      toast.success("Imagem carregada");
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Erro ao carregar");
    } finally { ev.target.value = ""; }
  };

  const uploadOverlay = async (ev) => {
    const file = ev.target.files && ev.target.files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("tier", activeTier);
    fd.append("lang", activeLang);
    fd.append("file", file);
    try {
      const { data } = await api.post("/admin/diplomas-v2/upload-overlay", fd, { headers: { "Content-Type": "multipart/form-data" } });
      const current = tierLang.overlay || { x: 0, y: -30, width: 25, opacity: 1, brightness: 1, contrast: 1, saturation: 1, grayscale: false };
      setTierLang({ overlay: { ...current, path: data.path } });
      toast.success("Imagem de assinatura carregada");
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Erro ao carregar");
    } finally { ev.target.value = ""; }
  };

  const setOverlay = (patch) => {
    const current = tierLang.overlay || { path: "", x: 0, y: -30, width: 25, opacity: 1, brightness: 1, contrast: 1, saturation: 1, grayscale: false };
    setTierLang({ overlay: { ...current, ...patch } });
  };

  // Last-click timestamp so we rate-limit the Preview button. The PDF
  // render is CPU-bound (~2s); allowing bursts of clicks just wastes server
  // CPU and inflates p95. Collapse to one render per 3s.
  const previewClickRef = React.useRef(0);
  const preview = () => {
    const now = Date.now();
    if (now - previewClickRef.current < 3000) {
      toast.info("Aguarde alguns segundos entre pré-visualizações");
      return;
    }
    previewClickRef.current = now;
    const base = process.env.REACT_APP_BACKEND_URL;
    window.open(`${base}/api/admin/diplomas-v2/preview?tier=${activeTier}&lang=${activeLang}`, "_blank");
  };

  if (!cfg) return <div className="p-10 text-center text-[#0B1D3A]/60">A carregar…</div>;

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-6xl mx-auto">
      <div className="flex items-center justify-between flex-wrap gap-3 mb-6">
        <div className="flex items-center gap-3">
          <Link to="/admin" className="inline-flex items-center gap-1 text-[#0B1D3A]/60 hover:text-[#0B1D3A] text-sm"><ArrowLeft size={16} /> Admin</Link>
          <h1 className="font-outfit text-2xl font-extrabold text-[#0B1D3A]">Diplomas</h1>
        </div>
        <div className="flex items-center gap-2">
          <PrerenderButton />
          <button onClick={preview} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-[#0B1D3A]/5 hover:bg-[#0B1D3A]/10 text-sm font-semibold" data-testid="dv2-preview-btn"><Eye size={15} /> Pré-visualizar</button>
          <button onClick={save} disabled={saving} className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-[#2D9C5A] text-white font-bold text-sm disabled:opacity-60" data-testid="dv2-save-btn"><Save size={15} /> {saving ? "A guardar…" : "Guardar"}</button>
        </div>
      </div>

      <label className="flex items-center gap-2 mb-6 cursor-pointer select-none" data-testid="dv2-enabled">
        <input type="checkbox" checked={cfg.enabled !== false} onChange={(e) => setCfg({ ...cfg, enabled: e.target.checked })} className="h-4 w-4 accent-[#2D9C5A]" />
        <span className="text-sm font-semibold text-[#0B1D3A]">Diplomas ativos</span>
        <span className="text-xs text-[#0B1D3A]/50">(aplica-se a todos os modelos — Diamond, Sapphire, Amethyst, Quartz)</span>
      </label>

      <div className="bg-[#FFF6E5] border border-[#FFD93D] rounded-xl p-3 mb-6 text-xs text-[#0B1D3A]/80">
        <p className="font-semibold mb-1">Variáveis disponíveis (copia e cola nos campos):</p>
        <div className="flex flex-wrap gap-1.5">
          {VARS.map(v => (
            <button key={v} type="button"
              onClick={() => { navigator.clipboard.writeText(v); toast.success(`${v} copiado`); }}
              className="px-2 py-0.5 rounded-md bg-white border border-[#FFD93D] font-mono hover:bg-[#FFD93D]/20">
              {v}
            </button>
          ))}
        </div>
      </div>

      {/* Tier tabs */}
      <div className="flex gap-1 mb-3 overflow-x-auto" data-testid="dv2-tier-tabs">
        {TIERS.map(t => (
          <button key={t.key} onClick={() => setActiveTier(t.key)}
            className={`px-4 py-2 rounded-lg text-sm font-bold whitespace-nowrap ${activeTier === t.key ? "text-white" : "bg-[#0B1D3A]/5 text-[#0B1D3A]/70 hover:bg-[#0B1D3A]/10"}`}
            style={activeTier === t.key ? { backgroundColor: t.color } : {}}
            data-testid={`dv2-tier-${t.key}`}>
            TIPO {TIERS.findIndex(x => x.key === t.key) + 1} — {t.label}
            <span className="block text-[10px] opacity-80 font-normal">{t.desc}</span>
          </button>
        ))}
      </div>

      {/* Language tabs */}
      <div className="flex gap-1 mb-4 items-center flex-wrap" data-testid="dv2-lang-tabs">
        {LANGS.map(l => (
          <button key={l.key} onClick={() => setActiveLang(l.key)}
            className={`px-3 py-1.5 rounded-md text-xs font-bold ${activeLang === l.key ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/5 text-[#0B1D3A]/70 hover:bg-[#0B1D3A]/10"}`}
            data-testid={`dv2-lang-${l.key}`}>
            {l.flag} {l.label}
          </button>
        ))}
        {activeLang !== "pt" && (
          <button
            type="button"
            onClick={copyFromPtPt}
            className="ml-auto inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-bold bg-[#FFB703]/15 text-[#0B1D3A] hover:bg-[#FFB703]/30 border border-[#FFB703]/40"
            data-testid="dv2-copy-from-pt"
            title={`Copia a imagem, assinatura e campos do tier atual de PT-PT para ${LANGS.find(l => l.key === activeLang)?.label || activeLang}. Pode voltar a carregar para sincronizar.`}
          >
            <Copy size={12} /> Copiar de PT-PT
          </button>
        )}
      </div>

      {/* Template image */}
      <div className="rounded-xl border border-[#0B1D3A]/10 bg-white p-4 mb-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div>
            <h3 className="font-semibold text-sm text-[#0B1D3A]">Imagem do template</h3>
            <p className="text-xs text-[#0B1D3A]/50 mt-0.5">PNG, JPG ou WEBP. A4 horizontal recomendado (3508×2480 px).</p>
          </div>
          <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#005F73] text-white text-sm font-bold cursor-pointer hover:bg-[#005F73]/90" data-testid="dv2-upload-template">
            <Upload size={14} /> Carregar imagem
            <input type="file" accept="image/png,image/jpeg,image/webp" onChange={uploadTemplate} className="hidden" />
          </label>
        </div>
        {tierLang?.template_path && (
          <div className="mt-3 flex items-center gap-2 text-xs text-[#0B1D3A]/60">
            <span className="font-mono truncate">{tierLang.template_path}</span>
            <button onClick={() => setTierLang({ template_path: "" })} className="text-[#C1121F] hover:underline" data-testid="dv2-clear-template">remover</button>
          </div>
        )}
      </div>

      {/* Overlay image (coordinator signature / seal) */}
      {(() => {
        const ov = tierLang?.overlay || { path: "", x: 0, y: -30, width: 25, opacity: 1, brightness: 1, contrast: 1, saturation: 1, grayscale: false };
        const backendUrl = process.env.REACT_APP_BACKEND_URL;
        return (
          <div className="rounded-xl border border-[#0B1D3A]/10 bg-white p-4 mb-4" data-testid="dv2-overlay-panel">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <h3 className="font-semibold text-sm text-[#0B1D3A]">Imagem de assinatura / selo</h3>
                <p className="text-xs text-[#0B1D3A]/50 mt-0.5">PNG (ideal com fundo transparente) para se colocar sobre o diploma — ex.: na zona de "X-Maths Coordinator" / "Coordenação NATALMÁTICO".</p>
              </div>
              <label className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#7C3AED] text-white text-sm font-bold cursor-pointer hover:bg-[#7C3AED]/90" data-testid="dv2-upload-overlay">
                <Upload size={14} /> Carregar imagem
                <input type="file" accept="image/png,image/jpeg,image/webp" onChange={uploadOverlay} className="hidden" />
              </label>
            </div>
            {ov.path && (
              <div className="mt-3 flex items-center gap-3">
                <img src={`${backendUrl}/api/files/${ov.path}`} alt="overlay" className="h-16 max-w-[160px] object-contain rounded-md border border-[#0B1D3A]/10 bg-[repeating-conic-gradient(#e5e7eb_0_90deg,#fff_0_180deg)_0_0/16px_16px]" data-testid="dv2-overlay-preview-img" />
                <div className="flex-1 text-xs text-[#0B1D3A]/60 font-mono truncate">{ov.path}</div>
                <button onClick={() => setOverlay({ path: "" })} className="text-xs text-[#C1121F] hover:underline" data-testid="dv2-overlay-clear">remover</button>
              </div>
            )}
            {ov.path && (
              <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <label className="flex flex-col gap-1">
                  <span className="font-semibold text-[#0B1D3A]">Posição X (–100 … 100) <span className="text-[#0B1D3A]/50 font-normal">{ov.x}</span></span>
                  <input type="range" min="-100" max="100" step="1" value={ov.x} onChange={(e) => setOverlay({ x: parseFloat(e.target.value) })} className="accent-[#7C3AED]" data-testid="dv2-overlay-x" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-semibold text-[#0B1D3A]">Posição Y (–100 … 100) <span className="text-[#0B1D3A]/50 font-normal">{ov.y}</span></span>
                  <input type="range" min="-100" max="100" step="1" value={ov.y} onChange={(e) => setOverlay({ y: parseFloat(e.target.value) })} className="accent-[#7C3AED]" data-testid="dv2-overlay-y" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-semibold text-[#0B1D3A]">Largura (% da página) <span className="text-[#0B1D3A]/50 font-normal">{ov.width}%</span></span>
                  <input type="range" min="1" max="100" step="1" value={ov.width} onChange={(e) => setOverlay({ width: parseFloat(e.target.value) })} className="accent-[#7C3AED]" data-testid="dv2-overlay-width" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-semibold text-[#0B1D3A]">Opacidade <span className="text-[#0B1D3A]/50 font-normal">{Math.round((ov.opacity ?? 1) * 100)}%</span></span>
                  <input type="range" min="0" max="1" step="0.05" value={ov.opacity ?? 1} onChange={(e) => setOverlay({ opacity: parseFloat(e.target.value) })} className="accent-[#7C3AED]" data-testid="dv2-overlay-opacity" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-semibold text-[#0B1D3A]">Brilho <span className="text-[#0B1D3A]/50 font-normal">{(ov.brightness ?? 1).toFixed(2)}×</span></span>
                  <input type="range" min="0" max="3" step="0.05" value={ov.brightness ?? 1} onChange={(e) => setOverlay({ brightness: parseFloat(e.target.value) })} className="accent-[#7C3AED]" data-testid="dv2-overlay-brightness" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-semibold text-[#0B1D3A]">Contraste <span className="text-[#0B1D3A]/50 font-normal">{(ov.contrast ?? 1).toFixed(2)}×</span></span>
                  <input type="range" min="0" max="3" step="0.05" value={ov.contrast ?? 1} onChange={(e) => setOverlay({ contrast: parseFloat(e.target.value) })} className="accent-[#7C3AED]" data-testid="dv2-overlay-contrast" />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-semibold text-[#0B1D3A]">Saturação <span className="text-[#0B1D3A]/50 font-normal">{(ov.saturation ?? 1).toFixed(2)}×</span> <span className="text-[10px] text-[#0B1D3A]/40">(0 = cinzentos)</span></span>
                  <input type="range" min="0" max="3" step="0.05" value={ov.saturation ?? 1} onChange={(e) => setOverlay({ saturation: parseFloat(e.target.value) })} className="accent-[#7C3AED]" data-testid="dv2-overlay-saturation" />
                </label>
                <label className="flex items-center gap-2 mt-2">
                  <input type="checkbox" checked={!!ov.grayscale} onChange={(e) => setOverlay({ grayscale: e.target.checked })} className="h-4 w-4 accent-[#7C3AED]" data-testid="dv2-overlay-grayscale" />
                  <span className="font-semibold text-[#0B1D3A]">Converter a preto-e-branco</span>
                </label>
              </div>
            )}
          </div>
        );
      })()}

      {/* Copy from Diamond */}
      {activeTier !== "diamond" && (
        <button onClick={copyFromDiamond}
          className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-[#3B82F6]/10 text-[#3B82F6] font-bold text-sm hover:bg-[#3B82F6]/20 mb-4"
          data-testid="dv2-copy-diamond">
          <Copy size={14} /> Usar textos/fontes/cores do Diamond ({LANGS.find(l => l.key === activeLang).label})
        </button>
      )}

      {/* Fields */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {tierLang && Array.from({ length: FIELD_COUNT }).map((_, i) => (
          <FieldEditor key={i} idx={i} field={tierLang.fields?.[i] || {}} fonts={fonts}
            onChange={(f) => setField(i, f)} />
        ))}
      </div>

      <div className="mt-8 flex justify-end">
        <button onClick={save} disabled={saving} className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-lg bg-[#2D9C5A] text-white font-bold text-sm disabled:opacity-60" data-testid="dv2-save-bottom"><Save size={15} /> {saving ? "A guardar…" : "Guardar"}</button>
      </div>
    </div>
  );
}
