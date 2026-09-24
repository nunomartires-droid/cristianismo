import React, { useEffect, useState, useMemo } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { FileSpreadsheet, CheckCircle2, Mail, Trash2, Search } from "lucide-react";

export default function AdminEnrollments() {
  const [items, setItems] = useState([]);
  const [selected, setSelected] = useState(() => new Set());
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const terms = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (terms.length === 0) return items;
    return items.filter((e) => {
      const hay = [
        e.code, e.teacher_name, e.teacher_email, e.school, e.class_name,
        e.quiz_name_pt, e.num_students, (e.created_at || "").slice(0, 10),
        e.payment_confirmed ? "confirmado" : "pendente",
        e.credentials_sent ? "enviado" : "",
      ].map((v) => String(v ?? "").toLowerCase()).join(" ");
      return terms.every((t) => hay.includes(t));
    });
  }, [items, query]);

  const toggleOne = (id) => setSelected((prev) => {
    const n = new Set(prev);
    n.has(id) ? n.delete(id) : n.add(id);
    return n;
  });
  const allSelected = filtered.length > 0 && filtered.every((e) => selected.has(e.id));
  const toggleAll = () => setSelected(allSelected ? new Set() : new Set(filtered.map((e) => e.id)));

  const load = async () => {
    const { data: enr } = await api.get("/admin/enrollments");
    setItems(enr || []);
    setSelected(new Set());
  };
  useEffect(() => { load(); }, []);

  const confirmPayment = async (id) => {
    if (!window.confirm("Confirmar que o pagamento desta inscrição foi recebido? As credenciais serão enviadas automaticamente por email.")) return;
    try {
      const { data } = await api.post(`/admin/enrollments/${id}/confirm-payment`);
      if (data.credentials_sent) toast.success(`Pagamento confirmado. Credenciais enviadas (${data.credentials_count ?? ""}).`);
      else if (data.credentials_error) toast.error(`Pagamento confirmado, mas falhou o envio das credenciais: ${data.credentials_error}`);
      else toast.success("Pagamento confirmado.");
    } catch (err) {
      toast.error(err.response?.data?.detail || "Erro");
    }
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

  return (
    <div data-testid="admin-enrollments-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 mb-6">
        <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A]">Inscrições de Turmas</h1>
        <div className="flex flex-wrap gap-3">
          <button onClick={exportExcel} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#2D9C5A] text-white font-semibold" data-testid="enroll-export-btn"><FileSpreadsheet size={16} /> Exportar Excel</button>
          <button onClick={removeSelected} disabled={selected.size === 0} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-red-500 text-white font-semibold disabled:opacity-40" data-testid="enroll-delete-selected-btn"><Trash2 size={16} /> Eliminar selecionadas{selected.size > 0 ? ` (${selected.size})` : ""}</button>
          <button onClick={removeAllEnrollments} disabled={items.length === 0} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-red-600 text-white font-semibold disabled:opacity-40" data-testid="enroll-delete-all-btn"><Trash2 size={16} /> Eliminar todas</button>
        </div>
      </div>

      <div className="relative mb-4 max-w-md">
        <Search size={18} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#0B1D3A]/40" />
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Pesquisar por código, professor, email, escola, turma, concurso..."
          className="w-full pl-10 pr-10 py-2.5 rounded-lg border border-[#0B1D3A]/15 focus:border-[#005F73] outline-none text-sm"
          data-testid="enroll-search-input"
        />
        {query && (
          <button onClick={() => setQuery("")} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#0B1D3A]/40 hover:text-[#0B1D3A] text-lg leading-none" data-testid="enroll-search-clear">×</button>
        )}
      </div>
      {query && <p className="text-xs text-[#0B1D3A]/50 mb-3" data-testid="enroll-search-count">{filtered.length} de {items.length} inscrição(ões)</p>}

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
              <th className="text-left px-4 py-3">Código</th>
              <th className="text-left px-4 py-3">Pagamento</th>
              <th className="text-left px-4 py-3">Envio</th>
              <th className="text-right px-4 py-3">Ações</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((e) => (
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
                <td className="px-4 py-3 font-mono text-[#005F73] font-semibold whitespace-nowrap" data-testid={`enroll-code2-${e.id}`}>{e.code || "—"}</td>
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
            {filtered.length === 0 && <tr><td colSpan="13" className="px-4 py-8 text-center text-[#0B1D3A]/50">{items.length === 0 ? "Sem inscrições ainda." : "Nenhuma inscrição corresponde à pesquisa."}</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
