import React, { useEffect, useState, useRef } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { Plus, Trash2, Edit, Save, X, FileText, Upload, ExternalLink, GraduationCap, Trophy, Users, BookOpen, Medal, Award, Download, Eye } from "lucide-react";
import ClayCard, { BUTTON_COLORS, BUTTON_FORMATS, BUTTON_EFFECTS } from "../../components/ClayCard";
import { BUTTON_ICON_OPTIONS, getButtonIcon } from "../../lib/buttonIcons";

const COLORS = Object.entries(BUTTON_COLORS).map(([v, c]) => ({ v, label: c.label }));

const FIXED_LABELS = {
  train: "Aluno — Treinar",
  compete: "Aluno — Competir",
  enroll: "Professor — Inscrever turma",
  rules: "Professor — Regras",
  results: "Resultados",
  student_diploma: "Aluno — Diploma",
  teacher_diploma: "Professor — Diplomas",
};

const FIXED_META = {
  train: { icon: GraduationCap, sub_pt: "Pratica quizzes para te divertires", sub_en: "Practice quizzes for fun" },
  compete: { icon: Trophy, sub_pt: "Entra com a tua credencial", sub_en: "Log in with your credential" },
  enroll: { icon: Users, sub_pt: "Inscreve a turma no concurso", sub_en: "Enroll your class in the contest" },
  rules: { icon: BookOpen, sub_pt: "Lê as regras do concurso", sub_en: "Read the contest rules" },
  results: { icon: Medal, sub_pt: "Vê o ranking dos melhores", sub_en: "See the top rankings" },
  student_diploma: { icon: Award, sub_pt: "Entra com a tua credencial", sub_en: "Log in with your credential" },
  teacher_diploma: { icon: Download, sub_pt: "Indica o teu email", sub_en: "Enter your email" },
};

const EXTRA_COLORS = ["coral", "teal", "gold", "pine", "midnight"];

function HomePreview({ fixedRows, customItems }) {
  const [lang, setLang] = useState("pt");
  const visibleFixed = (fixedRows || [])
    .filter((b) => b.active !== false && b.visible !== false && FIXED_META[b.key])
    .slice()
    .sort((a, b) => (a.order || 0) - (b.order || 0));
  const visibleCustom = (customItems || [])
    .filter((b) => b.active !== false)
    .slice()
    .sort((a, b) => (a.order || 0) - (b.order || 0));

  return (
    <div className="rounded-2xl border border-[#0B1D3A]/10 mb-8 overflow-hidden" data-testid="home-buttons-preview">
      <div className="flex items-center justify-between px-4 py-3 bg-[#0B1D3A] text-white">
        <span className="font-outfit font-bold flex items-center gap-2"><Eye size={16} /> Pré-visualização ao vivo</span>
        <div className="inline-flex rounded-full bg-white/15 p-0.5 text-xs font-semibold">
          <button onClick={() => setLang("pt")} className={`px-3 py-1 rounded-full ${lang === "pt" ? "bg-white text-[#0B1D3A]" : "text-white"}`} data-testid="preview-lang-pt">PT</button>
          <button onClick={() => setLang("en")} className={`px-3 py-1 rounded-full ${lang === "en" ? "bg-white text-[#0B1D3A]" : "text-white"}`} data-testid="preview-lang-en">EN</button>
        </div>
      </div>
      <div className="bg-[#FDFBF7] p-5">
        <p className="text-xs text-[#0B1D3A]/55 mb-4">Reflete a ordem, cor e visibilidade atuais. Botões fixos requerem "Guardar" para atualizar; os adicionais atualizam ao gravar.</p>
        <div className="flex flex-wrap justify-center gap-4">
          {visibleFixed.map((b) => (
            <div key={b.key} className="w-full sm:w-[calc(50%-0.5rem)] lg:w-[calc(33.333%-0.7rem)]">
              <ClayCard color={b.color} format={b.format} effect={b.effect} icon={getButtonIcon(b.icon, FIXED_META[b.key].icon)} title={lang === "pt" ? b.label_pt : b.label_en} subtitle={lang === "pt" ? (b.subtitle_pt || FIXED_META[b.key].sub_pt) : (b.subtitle_en || FIXED_META[b.key].sub_en)} onClick={() => {}} />
            </div>
          ))}
          {visibleCustom.map((b, i) => (
            <div key={b.id || `c${i}`} className="w-full sm:w-[calc(50%-0.5rem)] lg:w-[calc(33.333%-0.7rem)]">
              <ClayCard
                color={b.color || EXTRA_COLORS[i % EXTRA_COLORS.length]}
                format={b.format}
                effect={b.effect}
                icon={getButtonIcon(b.icon, FileText)}
                title={lang === "pt" ? b.label_pt : b.label_en}
                subtitle={(lang === "pt" ? b.subtitle_pt : b.subtitle_en) || (b.content_type === "pdf" ? (lang === "pt" ? "Abrir documento PDF" : "Open PDF document") : (lang === "pt" ? "Ver informação" : "View information"))}
                onClick={() => {}}
              />
            </div>
          ))}
          {visibleFixed.length === 0 && visibleCustom.length === 0 && (
            <p className="text-sm text-[#0B1D3A]/50 py-6">Nenhum botão visível de momento.</p>
          )}
        </div>
      </div>
    </div>
  );
}

function FixedButtons({ rows, setRows, reload }) {
  const change = (i, k, v) => setRows((r) => r.map((row, idx) => (idx === i ? { ...row, [k]: v } : row)));
  const save = async (row) => {
    try {
      await api.put(`/admin/home-fixed-buttons/${row.key}`, {
        label_pt: row.label_pt, label_en: row.label_en,
        subtitle_pt: row.subtitle_pt ?? "", subtitle_en: row.subtitle_en ?? "",
        color: row.color, format: row.format || "clay", effect: row.effect || "lift", icon: row.icon || "",
        active: row.active, visible: row.visible, order: row.order,
      });
      toast.success("Botão fixo guardado");
      reload();
    } catch (e) { toast.error("Erro ao guardar"); }
  };
  return (
    <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-x-auto mb-8" data-testid="fixed-buttons-section">
      <div className="px-4 pt-4">
        <h2 className="font-outfit font-bold text-[#0B1D3A]">Botões fixos</h2>
        <p className="text-xs text-[#0B1D3A]/55 mb-3">Botões principais do site. Podes mudar o texto, a cor, a ordem e ocultá-los — a ação mantém-se.</p>
      </div>
      <table className="w-full text-sm">
        <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
          <tr>
            <th className="text-left px-3 py-3">Botão</th>
            <th className="text-left px-3 py-3">Texto (PT)</th>
            <th className="text-left px-3 py-3">Texto (EN)</th>
            <th className="text-left px-3 py-3">Subtítulo (PT)</th>
            <th className="text-left px-3 py-3">Subtítulo (EN)</th>
            <th className="text-left px-3 py-3">Cor</th>
            <th className="text-left px-3 py-3">Formato</th>
            <th className="text-left px-3 py-3">Efeito</th>
            <th className="text-left px-3 py-3">Ícone</th>
            <th className="text-left px-3 py-3">Ordem</th>
            <th className="text-left px-3 py-3">Ativo</th>
            <th className="text-left px-3 py-3">Visível</th>
            <th className="text-right px-3 py-3"></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((b, i) => (
            <tr key={b.key} className="border-t border-[#0B1D3A]/5" data-testid={`fixed-row-${b.key}`}>
              <td className="px-3 py-2 font-semibold text-[#0B1D3A] whitespace-nowrap">{FIXED_LABELS[b.key] || b.key}</td>
              <td className="px-3 py-2"><input value={b.label_pt} onChange={(e) => change(i, "label_pt", e.target.value)} className="w-44 px-2 py-1.5 rounded border border-[#0B1D3A]/15" data-testid={`fixed-${b.key}-label-pt`} /></td>
              <td className="px-3 py-2"><input value={b.label_en} onChange={(e) => change(i, "label_en", e.target.value)} className="w-44 px-2 py-1.5 rounded border border-[#0B1D3A]/15" /></td>
              <td className="px-3 py-2"><input value={b.subtitle_pt || ""} onChange={(e) => change(i, "subtitle_pt", e.target.value)} className="w-44 px-2 py-1.5 rounded border border-[#0B1D3A]/15" data-testid={`fixed-${b.key}-subtitle-pt`} /></td>
              <td className="px-3 py-2"><input value={b.subtitle_en || ""} onChange={(e) => change(i, "subtitle_en", e.target.value)} className="w-44 px-2 py-1.5 rounded border border-[#0B1D3A]/15" /></td>
              <td className="px-3 py-2">
                <select value={b.color} onChange={(e) => change(i, "color", e.target.value)} className="px-2 py-1.5 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`fixed-${b.key}-color`}>
                  {COLORS.map((c) => <option key={c.v} value={c.v}>{c.label}</option>)}
                </select>
              </td>
              <td className="px-3 py-2">
                <select value={b.format || "clay"} onChange={(e) => change(i, "format", e.target.value)} className="px-2 py-1.5 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`fixed-${b.key}-format`}>
                  {BUTTON_FORMATS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </td>
              <td className="px-3 py-2">
                <select value={b.effect || "lift"} onChange={(e) => change(i, "effect", e.target.value)} className="px-2 py-1.5 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`fixed-${b.key}-effect`}>
                  {BUTTON_EFFECTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </td>
              <td className="px-3 py-2">
                <select value={b.icon || ""} onChange={(e) => change(i, "icon", e.target.value)} className="px-2 py-1.5 rounded border border-[#0B1D3A]/15 bg-white" data-testid={`fixed-${b.key}-icon`}>
                  <option value="">Predefinido</option>
                  {BUTTON_ICON_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
                </select>
              </td>
              <td className="px-3 py-2"><input type="number" value={b.order} onChange={(e) => change(i, "order", parseInt(e.target.value) || 0)} className="w-16 px-2 py-1.5 rounded border border-[#0B1D3A]/15" /></td>
              <td className="px-3 py-2 text-center"><input type="checkbox" checked={!!b.active} onChange={(e) => change(i, "active", e.target.checked)} data-testid={`fixed-${b.key}-active`} /></td>
              <td className="px-3 py-2 text-center"><input type="checkbox" checked={!!b.visible} onChange={(e) => change(i, "visible", e.target.checked)} data-testid={`fixed-${b.key}-visible`} /></td>
              <td className="px-3 py-2 text-right"><button onClick={() => save(b)} className="inline-flex items-center gap-1 px-3 py-1.5 rounded-md bg-[#005F73] text-white text-xs font-semibold" data-testid={`fixed-${b.key}-save`}><Save size={13} /> Guardar</button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const EMPTY = {
  label_pt: "", label_en: "", subtitle_pt: "", subtitle_en: "", content_type: "text",
  content_pt: "", content_en: "", pdf_path: "", color: "coral", format: "clay", effect: "lift", icon: "", active: true, visible: true, order: 0,
};

export default function AdminHomeButtons() {
  const [items, setItems] = useState([]);
  const [fixedRows, setFixedRows] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef(null);
  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  const load = async () => {
    const { data } = await api.get("/admin/home-buttons");
    setItems(data || []);
  };
  const loadFixed = async () => {
    const { data } = await api.get("/home-fixed-buttons");
    setFixedRows(data || []);
  };
  useEffect(() => { load(); loadFixed(); }, []);

  const reset = () => { setForm(EMPTY); setEditingId(null); if (fileRef.current) fileRef.current.value = ""; };

  const uploadPdf = async (file) => {
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const { data } = await api.post("/admin/upload", fd, { headers: { "Content-Type": "multipart/form-data" } });
      setForm((f) => ({ ...f, pdf_path: data.path }));
      toast.success("PDF carregado");
    } catch (e) {
      toast.error(e.response?.data?.detail || "Upload falhou");
    } finally { setUploading(false); }
  };

  const submit = async (e) => {
    e.preventDefault();
    if (!form.label_pt.trim() || !form.label_en.trim()) { toast.error("Preenche o texto do botão (PT e EN)"); return; }
    if (form.content_type === "pdf" && !form.pdf_path) { toast.error("Carrega um PDF"); return; }
    if (form.content_type === "text" && !form.content_pt.trim()) { toast.error("Preenche o conteúdo de texto (PT)"); return; }
    try {
      if (editingId) { await api.put(`/admin/home-buttons/${editingId}`, form); toast.success("Botão atualizado"); }
      else { await api.post("/admin/home-buttons", form); toast.success("Botão criado"); }
      reset();
      load();
    } catch (e) { toast.error(e.response?.data?.detail || "Erro"); }
  };

  const edit = (b) => { setEditingId(b.id); setForm({ ...EMPTY, ...b }); };
  const remove = async (id) => { if (!window.confirm("Eliminar este botão?")) return; await api.delete(`/admin/home-buttons/${id}`); load(); };
  const toggleActive = async (b) => { await api.put(`/admin/home-buttons/${b.id}`, { active: !b.active }); load(); };

  const set = (k, v) => setForm({ ...form, [k]: v });
  const inputCls = "w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15";

  return (
    <div data-testid="admin-home-buttons-page">
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-1">Botões do Ecrã Principal</h1>
      <p className="text-sm text-[#0B1D3A]/55 mb-6">Gere aqui todos os botões da página inicial — fixos e adicionais.</p>

      <HomePreview fixedRows={fixedRows} customItems={items} />

      <FixedButtons rows={fixedRows} setRows={setFixedRows} reload={loadFixed} />

      <h2 className="font-outfit font-bold text-[#0B1D3A] mb-1">Botões adicionais</h2>
      <p className="text-sm text-[#0B1D3A]/55 mb-4">Botões personalizados que podem abrir um texto ou um documento PDF.</p>

      <form onSubmit={submit} className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-6 space-y-4" data-testid="home-button-form">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm font-semibold">Texto do botão (PT)
            <input value={form.label_pt} onChange={(e) => set("label_pt", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-label-pt" placeholder="Sou professor e quero a autorização parental" />
          </label>
          <label className="text-sm font-semibold">Button text (EN)
            <input value={form.label_en} onChange={(e) => set("label_en", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-label-en" />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm font-semibold">Subtítulo (PT)
            <input value={form.subtitle_pt} onChange={(e) => set("subtitle_pt", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-subtitle-pt" placeholder="Ex.: Abrir documento PDF" />
          </label>
          <label className="text-sm font-semibold">Subtitle (EN)
            <input value={form.subtitle_en} onChange={(e) => set("subtitle_en", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-subtitle-en" placeholder="E.g.: Open PDF document" />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
          <label className="text-sm font-semibold">Tipo de conteúdo
            <select value={form.content_type} onChange={(e) => set("content_type", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-content-type">
              <option value="text">Texto personalizado</option>
              <option value="pdf">Documento PDF</option>
            </select>
          </label>
          <label className="text-sm font-semibold">Cor
            <select value={form.color} onChange={(e) => set("color", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-color">
              {COLORS.map((c) => <option key={c.v} value={c.v}>{c.label}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold">Ordem
            <input type="number" value={form.order} onChange={(e) => set("order", parseInt(e.target.value) || 0)} className={`${inputCls} mt-1`} data-testid="hb-order" />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
          <label className="text-sm font-semibold">Formato
            <select value={form.format} onChange={(e) => set("format", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-format">
              {BUTTON_FORMATS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold">Efeito
            <select value={form.effect} onChange={(e) => set("effect", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-effect">
              {BUTTON_EFFECTS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <label className="text-sm font-semibold">Ícone
            <select value={form.icon || ""} onChange={(e) => set("icon", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-icon">
              <option value="">Documento (predefinido)</option>
              {BUTTON_ICON_OPTIONS.map((f) => <option key={f.v} value={f.v}>{f.label}</option>)}
            </select>
          </label>
          <div className="flex items-center gap-4 pb-2">
            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={!!form.active} onChange={(e) => set("active", e.target.checked)} data-testid="hb-active" /> Ativo
            </label>
            <label className="flex items-center gap-2 text-sm font-semibold">
              <input type="checkbox" checked={!!form.visible} onChange={(e) => set("visible", e.target.checked)} data-testid="hb-visible" /> Visível
            </label>
          </div>
        </div>

        {form.content_type === "text" ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label className="text-sm font-semibold">Conteúdo (PT)
              <textarea rows="5" value={form.content_pt} onChange={(e) => set("content_pt", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-content-pt" />
            </label>
            <label className="text-sm font-semibold">Content (EN)
              <textarea rows="5" value={form.content_en} onChange={(e) => set("content_en", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-content-en" />
            </label>
          </div>
        ) : (
          <div>
            <label className="block text-sm font-semibold mb-2">Documento PDF</label>
            <div className="flex items-center gap-4">
              <input type="file" ref={fileRef} accept="application/pdf" onChange={(e) => e.target.files?.[0] && uploadPdf(e.target.files[0])} className="text-sm" data-testid="hb-pdf-input" />
              {uploading && <span className="text-sm text-[#0B1D3A]/60">A carregar...</span>}
              {form.pdf_path && (
                <a href={`${backendUrl}/api/files/${form.pdf_path}`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-sm text-[#005F73] underline"><FileText size={14} /> Ver PDF</a>
              )}
            </div>
          </div>
        )}

        <div className="flex gap-2">
          <button type="submit" className="bg-[#0B1D3A] text-white rounded-lg font-bold inline-flex items-center gap-2 px-5 py-2.5" data-testid="hb-submit-btn">
            {editingId ? <Save size={16} /> : <Plus size={16} />} {editingId ? "Atualizar botão" : "Adicionar botão"}
          </button>
          {editingId && <button type="button" onClick={reset} className="inline-flex items-center gap-1 px-4 py-2.5 rounded-lg bg-[#0B1D3A]/5 text-[#0B1D3A]"><X size={16} /> Cancelar</button>}
        </div>
      </form>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="text-left px-4 py-3">Ordem</th>
              <th className="text-left px-4 py-3">Texto (PT)</th>
              <th className="text-left px-4 py-3">Tipo</th>
              <th className="text-left px-4 py-3">Ativo</th>
              <th className="text-right px-4 py-3">Ações</th>
            </tr>
          </thead>
          <tbody>
            {items.map((b) => (
              <tr key={b.id} className="border-t border-[#0B1D3A]/5" data-testid={`hb-row-${b.id}`}>
                <td className="px-4 py-3 font-bold">{b.order}</td>
                <td className="px-4 py-3">{b.label_pt}</td>
                <td className="px-4 py-3">
                  {b.content_type === "pdf"
                    ? <a href={`${backendUrl}/api/files/${b.pdf_path}`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[#005F73]"><FileText size={14} /> PDF <ExternalLink size={12} /></a>
                    : <span className="inline-flex items-center gap-1 text-[#0B1D3A]/70"><FileText size={14} /> Texto</span>}
                </td>
                <td className="px-4 py-3">
                  <button onClick={() => toggleActive(b)} data-testid={`hb-toggle-${b.id}`} className={`text-xs px-2 py-1 rounded-full font-semibold ${b.active ? "bg-[#2D9C5A]/15 text-[#2D9C5A]" : "bg-[#0B1D3A]/10 text-[#0B1D3A]/50"}`}>
                    {b.active ? "Ativo" : "Inativo"}
                  </button>
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex gap-2">
                    <button onClick={() => edit(b)} className="px-2 py-1.5 rounded-md bg-[#0B1D3A]/5" data-testid={`hb-edit-${b.id}`}><Edit size={14} /></button>
                    <button onClick={() => remove(b.id)} className="px-2 py-1.5 rounded-md bg-red-50 text-red-600" data-testid={`hb-delete-${b.id}`}><Trash2 size={14} /></button>
                  </div>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan="5" className="px-4 py-8 text-center text-[#0B1D3A]/50">Sem botões personalizados ainda.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
