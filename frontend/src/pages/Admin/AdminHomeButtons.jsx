import React, { useEffect, useState, useRef } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { Plus, Trash2, Edit, Save, X, FileText, Upload, ExternalLink } from "lucide-react";

const EMPTY = {
  label_pt: "", label_en: "", content_type: "text",
  content_pt: "", content_en: "", pdf_path: "", active: true, order: 0,
};

export default function AdminHomeButtons() {
  const [items, setItems] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [editingId, setEditingId] = useState(null);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef(null);
  const backendUrl = process.env.REACT_APP_BACKEND_URL;

  const load = async () => {
    const { data } = await api.get("/admin/home-buttons");
    setItems(data || []);
  };
  useEffect(() => { load(); }, []);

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
      <p className="text-sm text-[#0B1D3A]/55 mb-6">Botões adicionais que aparecem na página inicial. Podem abrir um texto personalizado ou um documento PDF.</p>

      <form onSubmit={submit} className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-6 space-y-4" data-testid="home-button-form">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <label className="text-sm font-semibold">Texto do botão (PT)
            <input value={form.label_pt} onChange={(e) => set("label_pt", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-label-pt" placeholder="Sou professor e quero a autorização parental" />
          </label>
          <label className="text-sm font-semibold">Button text (EN)
            <input value={form.label_en} onChange={(e) => set("label_en", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-label-en" />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
          <label className="text-sm font-semibold">Tipo de conteúdo
            <select value={form.content_type} onChange={(e) => set("content_type", e.target.value)} className={`${inputCls} mt-1`} data-testid="hb-content-type">
              <option value="text">Texto personalizado</option>
              <option value="pdf">Documento PDF</option>
            </select>
          </label>
          <label className="text-sm font-semibold">Ordem
            <input type="number" value={form.order} onChange={(e) => set("order", parseInt(e.target.value) || 0)} className={`${inputCls} mt-1`} data-testid="hb-order" />
          </label>
          <label className="flex items-center gap-2 text-sm font-semibold pb-2">
            <input type="checkbox" checked={!!form.active} onChange={(e) => set("active", e.target.checked)} data-testid="hb-active" /> Ativo
          </label>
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
