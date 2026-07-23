import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { FileSpreadsheet, CheckCircle2, Mail, Trash2, Plus, Settings as Cog, Save } from "lucide-react";

const EMPTY_FIELD = { key: "", label_pt: "", label_en: "", type: "text", required: false };

export default function AdminEnrollments() {
  const [items, setItems] = useState([]);
  const [extraFields, setExtraFields] = useState([]);
  const [showConfig, setShowConfig] = useState(false);
  const [newField, setNewField] = useState(EMPTY_FIELD);
  const [selected, setSelected] = useState(() => new Set());

  const toggleOne = (id) => setSelected((prev) => {
    const n = new Set(prev);
    n.has(id) ? n.delete(id) : n.add(id);
    return n;
  });
  const allSelected = items.length > 0 && selected.size === items.length;
  const toggleAll = () => setSelected(allSelected ? new Set() : new Set(items.map((e) => e.id)));

  const load = async () => {
    const [{ data: enr }, { data: cfg }] = await Promise.all([
      api.get("/admin/enrollments"),
      api.get("/admin/enrollment/config"),
    ]);
    setItems(enr || []);
    setExtraFields(cfg.extra_fields || []);
    setSelected(new Set());
  };
  useEffect(() => { load(); }, []);

  const confirmPayment = async (id) => {
    if (!window.confirm("Confirmar que o pagamento desta inscrição foi recebido?")) return;
    await api.post(`/admin/enrollments/${id}/confirm-payment`);
    toast.success("Pagamento confirmado");
    load();
  };

  const sendCreds = async (e) => {
    const lang = window.confirm("OK = enviar versão PT, Cancelar = enviar versão EN") ? "pt" : "en";
    toast.message("A enviar...");
    try {
      const { data } = await api.post(`/admin/enrollments/${e.id}/send-credentials`, null, { params: { lang } });
      if (data.ok) toast.success(`Credenciais enviadas (${data.count}) para ${e.teacher_email}`);
      else toast.error("Falha no envio");
      load();
    } catch (err) { toast.error(err.response?.data?.detail || "Erro"); }
  };

  const removeEnrollment = async (id) => {
    if (!window.confirm("Eliminar esta inscrição e as credenciais associadas?")) return;
    await api.delete(`/admin/enrollments/${id}`);
    load();
  };

  const removeAllEnrollments = async () => {
    if (items.length === 0) return;
    if (!window.confirm(`Eliminar TODAS as ${items.length} inscrições, juntamente com as credenciais e resultados associados? Esta ação é irreversível.`)) return;
    if (!window.confirm("Tem mesmo a certeza? Confirme novamente para eliminar todas as inscrições.")) return;
    try {
      const { data } = await api.delete("/admin/enrollments");
      toast.success(`${data.deleted} inscrição(ões) eliminada(s)`);
      load();
    } catch (e) { toast.error("Erro ao eliminar"); }
  };

  const removeSelected = async () => {
    const ids = [...selected];
    if (ids.length === 0) return;
    if (!window.confirm(`Eliminar ${ids.length} inscrição(ões) selecionada(s), com as credenciais e resultados associados?`)) return;
    try {
      const { data } = await api.post("/admin/enrollments/delete-bulk", { ids });
      toast.success(`${data.deleted} inscrição(ões) eliminada(s)`);
      load();
    } catch (e) { toast.error("Erro ao eliminar"); }
  };

  const exportExcel = async () => {
    try {
      const res = await api.get("/admin/enrollments/export", { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url; a.download = "inscricoes.xlsx"; a.click();
      URL.revokeObjectURL(url);
    } catch (e) { toast.error("Erro ao exportar"); }
  };

  const saveConfig = async (fields) => {
    await api.put("/admin/enrollment/config", { extra_fields: fields });
    setExtraFields(fields);
    toast.success("Formulário atualizado");
  };

  const addField = () => {
    if (!newField.key.trim() || !newField.label_pt.trim()) { toast.error("Preenche a chave e a etiqueta PT"); return; }
    const key = newField.key.trim().toLowerCase().replace(/[^a-z0-9_]/g, "_");
    if (extraFields.some((f) => f.key === key)) { toast.error("Já existe um campo com essa chave"); return; }
    saveConfig([...extraFields, { ...newField, key }]);
    setNewField(EMPTY_FIELD);
  };

  const removeField = (key) => saveConfig(extraFields.filter((f) => f.key !== key));

  return (
    <div data-testid="admin-enrollments-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-6">
        <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A]">Inscrições de Turmas</h1>
        <div className="flex flex-wrap gap-3">
          <button onClick={() => setShowConfig((s) => !s)} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0B1D3A]/5 text-[#0B1D3A] font-semibold" data-testid="enroll-config-toggle"><Cog size={16} /> Configurar formulário</button>
          <button onClick={exportExcel} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2D9C5A] text-white font-semibold" data-testid="enroll-export-btn"><FileSpreadsheet size={16} /> Exportar Excel</button>
          <button onClick={removeSelected} disabled={selected.size === 0} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-red-500 text-white font-semibold disabled:opacity-40" data-testid="enroll-delete-selected-btn"><Trash2 size={16} /> Eliminar selecionadas{selected.size > 0 ? ` (${selected.size})` : ""}</button>
          <button onClick={removeAllEnrollments} disabled={items.length === 0} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-red-600 text-white font-semibold disabled:opacity-40" data-testid="enroll-delete-all-btn"><Trash2 size={16} /> Eliminar todas</button>
        </div>
      </div>

      {showConfig && (
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 mb-6" data-testid="enroll-config-panel">
          <h2 className="font-outfit font-bold text-[#0B1D3A] mb-1">Campos extra do formulário</h2>
          <p className="text-xs text-[#0B1D3A]/55 mb-4">Os campos fixos (professor, email, escola, turma, nº de alunos) estão sempre presentes. Aqui podes adicionar campos personalizados.</p>
          <div className="space-y-2 mb-4">
            {extraFields.map((f) => (
              <div key={f.key} className="flex items-center gap-3 text-sm bg-[#F8FAFC] rounded-lg px-3 py-2">
                <span className="font-mono text-[#005F73]">{f.key}</span>
                <span className="flex-1">{f.label_pt} / {f.label_en} <span className="text-[#0B1D3A]/40">({f.type}{f.required ? ", obrigatório" : ""})</span></span>
                <button onClick={() => removeField(f.key)} className="text-red-600" data-testid={`enroll-field-remove-${f.key}`}><Trash2 size={14} /></button>
              </div>
            ))}
            {extraFields.length === 0 && <p className="text-sm text-[#0B1D3A]/50">Sem campos extra.</p>}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-6 gap-2 items-end border-t border-[#0B1D3A]/5 pt-4">
            <input placeholder="chave (ex: morada)" value={newField.key} onChange={(e) => setNewField({ ...newField, key: e.target.value })} className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="enroll-newfield-key" />
            <input placeholder="Etiqueta PT" value={newField.label_pt} onChange={(e) => setNewField({ ...newField, label_pt: e.target.value })} className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="enroll-newfield-pt" />
            <input placeholder="Label EN" value={newField.label_en} onChange={(e) => setNewField({ ...newField, label_en: e.target.value })} className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="enroll-newfield-en" />
            <select value={newField.type} onChange={(e) => setNewField({ ...newField, type: e.target.value })} className="px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="enroll-newfield-type">
              <option value="text">Texto</option>
              <option value="textarea">Texto longo</option>
              <option value="email">Email</option>
              <option value="number">Número</option>
            </select>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={newField.required} onChange={(e) => setNewField({ ...newField, required: e.target.checked })} /> Obrigatório</label>
            <button onClick={addField} className="inline-flex items-center justify-center gap-1 px-3 py-2 rounded-lg bg-[#0B1D3A] text-white font-semibold text-sm" data-testid="enroll-newfield-add"><Plus size={14} /> Adicionar</button>
          </div>
        </div>
      )}

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="px-4 py-3 w-10"><input type="checkbox" checked={allSelected} onChange={toggleAll} data-testid="enroll-select-all" className="cursor-pointer" /></th>
              <th className="text-left px-4 py-3">Código</th>
              <th className="text-left px-4 py-3">Data</th>
              <th className="text-left px-4 py-3">Professor</th>
              <th className="text-left px-4 py-3">Email</th>
              <th className="text-left px-4 py-3">Escola</th>
              <th className="text-left px-4 py-3">Turma</th>
              <th className="text-right px-4 py-3">Alunos</th>
              <th className="text-left px-4 py-3">Concurso</th>
              <th className="text-left px-4 py-3">Pagamento</th>
              <th className="text-left px-4 py-3">Envio</th>
              <th className="text-right px-4 py-3">Ações</th>
            </tr>
          </thead>
          <tbody>
            {items.map((e) => (
              <tr key={e.id} className="border-t border-[#0B1D3A]/5" data-testid={`enroll-row-${e.id}`}>
                <td className="px-4 py-3"><input type="checkbox" checked={selected.has(e.id)} onChange={() => toggleOne(e.id)} data-testid={`enroll-select-${e.id}`} className="cursor-pointer" /></td>
                <td className="px-4 py-3 font-mono text-[#005F73] font-semibold whitespace-nowrap" data-testid={`enroll-code-${e.id}`}>{e.code || "—"}</td>
                <td className="px-4 py-3 text-[#0B1D3A]/60 whitespace-nowrap">{(e.created_at || "").slice(0, 10)}</td>
                <td className="px-4 py-3 font-medium">{e.teacher_name}</td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{e.teacher_email}</td>
                <td className="px-4 py-3">{e.school}</td>
                <td className="px-4 py-3">{e.class_name}</td>
                <td className="px-4 py-3 text-right font-bold">{e.num_students}</td>
                <td className="px-4 py-3">{e.quiz_name_pt}</td>
                <td className="px-4 py-3">
                  {e.payment_confirmed
                    ? <span className="text-xs px-2 py-1 rounded-full bg-[#2D9C5A]/15 text-[#2D9C5A] font-semibold">Confirmado</span>
                    : <span className="text-xs px-2 py-1 rounded-full bg-[#FFC107]/20 text-[#856404] font-semibold">Pendente</span>}
                </td>
                <td className="px-4 py-3">
                  {e.credentials_sent
                    ? <span className="text-xs px-2 py-1 rounded-full bg-[#005F73]/15 text-[#005F73] font-semibold">Enviado</span>
                    : <span className="text-xs text-[#0B1D3A]/40">—</span>}
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex gap-2 items-center">
                    {!e.payment_confirmed && (
                      <button onClick={() => confirmPayment(e.id)} className="inline-flex items-center gap-1 text-xs px-2 py-1.5 rounded-md bg-[#2D9C5A]/10 text-[#2D9C5A] hover:bg-[#2D9C5A]/20 font-semibold" data-testid={`enroll-confirm-${e.id}`}><CheckCircle2 size={14} /> Confirmar pagamento</button>
                    )}
                    <button onClick={() => sendCreds(e)} disabled={!e.payment_confirmed} title={e.payment_confirmed ? "Enviar credenciais" : "Confirme o pagamento primeiro"} className="inline-flex items-center gap-1 text-xs px-2 py-1.5 rounded-md bg-[#005F73]/10 text-[#005F73] hover:bg-[#005F73]/20 font-semibold disabled:opacity-40 disabled:cursor-not-allowed" data-testid={`enroll-send-${e.id}`}><Mail size={14} /> Enviar credenciais</button>
                    <button onClick={() => removeEnrollment(e.id)} className="text-red-600" data-testid={`enroll-delete-${e.id}`}><Trash2 size={14} /></button>
                  </div>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan="12" className="px-4 py-8 text-center text-[#0B1D3A]/50">Sem inscrições ainda.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
