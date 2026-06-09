import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../../lib/api";
import { toast } from "sonner";
import { Plus, Trash2, ArrowLeft, Mail } from "lucide-react";

const fmt = (s) => {
  const m = Math.floor(s / 60);
  const r = (s - m * 60).toFixed(1);
  return m > 0 ? `${m}m ${r}s` : `${r}s`;
};

export default function AdminCredentials() {
  const { quizId } = useParams();
  const [items, setItems] = useState([]);
  const [email, setEmail] = useState("");
  const [bulkEmail, setBulkEmail] = useState("");
  const [bulkCount, setBulkCount] = useState(10);

  const load = async () => {
    const { data } = await api.get(`/admin/quizzes/${quizId}/credentials`);
    setItems(data || []);
  };
  useEffect(() => { load(); }, [quizId]);

  const createOne = async (e) => {
    e.preventDefault();
    try {
      await api.post("/admin/credentials", { quiz_id: quizId, email });
      setEmail("");
      toast.success("Credencial gerada");
      load();
    } catch (err) { toast.error(err.response?.data?.detail || "Erro"); }
  };

  const bulk = async () => {
    if (!bulkEmail.trim() || !bulkEmail.includes("@")) { toast.error("O email do professor é obrigatório"); return; }
    try {
      await api.post("/admin/credentials/bulk", null, { params: { quiz_id: quizId, count: bulkCount, email: bulkEmail.trim() } });
      toast.success(`${bulkCount} credenciais geradas`);
      load();
    } catch (err) { toast.error(err.response?.data?.detail || "Erro"); }
  };

  const remove = async (id) => {
    await api.delete(`/admin/credentials/${id}`);
    load();
  };

  const sendEmail = async (c) => {
    const target = window.prompt("Email destinatário:", c.email || "");
    if (!target) return;
    const lang = window.confirm("OK = enviar versão PT, Cancelar = enviar versão EN") ? "pt" : "en";
    try {
      const { data } = await api.post("/admin/send-credential", {
        credential_id: c.id, email: target, lang,
      });
      if (data.ok) toast.success("Email enviado");
      else toast.error("Falha no envio");
      load();
    } catch (e) { toast.error("Erro"); }
  };

  const sendBulk = async () => {
    const lang = window.confirm("OK = enviar versão PT a todos, Cancelar = enviar versão EN a todos") ? "pt" : "en";
    if (!window.confirm(`Confirmar envio em lote (${lang.toUpperCase()}) para TODAS as credenciais com email preenchido?`)) return;
    toast.message("A enviar... pode demorar alguns segundos");
    try {
      const { data } = await api.post(`/admin/quizzes/${quizId}/send-credentials-bulk`, null, { params: { lang } });
      toast.success(`Enviados: ${data.sent} • Falharam: ${data.failed} • Ignorados (sem email): ${data.skipped_no_email}`);
    } catch (e) { toast.error("Erro no envio em lote"); }
  };

  const removeAll = async () => {
    if (!window.confirm("Eliminar TODAS as credenciais deste quiz?")) return;
    await api.delete(`/admin/quizzes/${quizId}/credentials`);
    load();
  };

  return (
    <div data-testid="admin-credentials-page">
      <Link to="/admin/quizzes" className="inline-flex items-center gap-1 text-sm text-[#0B1D3A]/60 mb-4"><ArrowLeft size={14}/> Voltar</Link>
      <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A] mb-2">Credenciais</h1>
      <p className="text-sm text-[#0B1D3A]/55 mb-6">Os nomes de utilizador têm 8 dígitos numéricos e as palavras-passe 4 dígitos numéricos.</p>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
        <form onSubmit={createOne} className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 flex items-end gap-3">
          <div className="flex-1">
            <label className="block text-sm font-semibold mb-1">Email do professor (obrigatório)</label>
            <input value={email} onChange={(e) => setEmail(e.target.value)} type="email" required placeholder="professor@escola.pt" className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="cred-email-input" />
          </div>
          <button className="bg-[#0B1D3A] text-white rounded-lg font-bold inline-flex items-center gap-2 px-4 py-2" data-testid="cred-generate-btn">
            <Plus size={16}/> Gerar
          </button>
        </form>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <label className="block text-sm font-semibold mb-1">Geração em lote</label>
          <div className="flex items-end gap-3">
            <div className="flex-1">
              <input value={bulkEmail} onChange={(e) => setBulkEmail(e.target.value)} type="email" required placeholder="Email do professor (obrigatório)" className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15 mb-2" data-testid="cred-bulk-email" />
              <input type="number" min="1" max="500" value={bulkCount} onChange={(e) => setBulkCount(parseInt(e.target.value) || 1)} className="w-full px-3 py-2 rounded-lg border border-[#0B1D3A]/15" data-testid="cred-bulk-count" />
            </div>
            <button onClick={bulk} className="bg-[#FF6B6B] text-white rounded-lg font-bold px-4 py-2 whitespace-nowrap" data-testid="cred-bulk-btn">Gerar {bulkCount}</button>
          </div>
        </div>
      </div>

      <div className="flex justify-between mb-3">
        <p className="text-sm text-[#0B1D3A]/60">{items.length} credenciais</p>
        <div className="flex gap-3">
          {items.length > 0 && (
            <button onClick={sendBulk} className="text-xs px-3 py-1.5 rounded-md bg-[#005F73] text-white hover:bg-[#003847] inline-flex items-center gap-1.5 font-semibold" data-testid="cred-bulk-send-btn">
              <Mail size={14}/> Enviar credenciais em lote
            </button>
          )}
          {items.length > 0 && <button onClick={removeAll} className="text-xs text-red-600 hover:underline">Eliminar todas</button>}
        </div>
      </div>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="text-left px-4 py-3 font-semibold">Username</th>
              <th className="text-left px-4 py-3 font-semibold">Password</th>
              <th className="text-left px-4 py-3 font-semibold">Email</th>
              <th className="text-left px-4 py-3 font-semibold">Nome</th>
              <th className="text-left px-4 py-3 font-semibold">Escola</th>
              <th className="text-right px-4 py-3 font-semibold">Tempo</th>
              <th className="text-right px-4 py-3 font-semibold">Erradas</th>
              <th className="text-right px-4 py-3 font-semibold">Certas</th>
              <th className="text-right px-4 py-3"></th>
            </tr>
          </thead>
          <tbody>
            {items.map((c) => (
              <tr key={c.id} className="border-t border-[#0B1D3A]/5" data-testid={`cred-row-${c.id}`}>
                <td className="px-4 py-3 font-mono">{c.username}</td>
                <td className="px-4 py-3 font-mono">{c.password}</td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{c.email || "—"}</td>
                <td className="px-4 py-3">{c.result_name || "—"}</td>
                <td className="px-4 py-3">{c.result_school || "—"}</td>
                <td className="px-4 py-3 text-right font-semibold text-[#005F73]">{c.result_time != null ? fmt(c.result_time) : "—"}</td>
                <td className="px-4 py-3 text-right text-[#E63946] font-semibold">{c.result_time != null ? (c.result_wrong ?? 0) : "—"}</td>
                <td className="px-4 py-3 text-right text-[#2D9C5A] font-semibold">{c.result_time != null ? (c.result_correct ?? 0) : "—"}</td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex gap-2 items-center">
                    <button onClick={() => sendEmail(c)} className="inline-flex items-center gap-1 text-xs px-2 py-1.5 rounded-md bg-[#005F73]/10 text-[#005F73] hover:bg-[#005F73]/20" title="Enviar por email"><Mail size={14}/></button>
                    <button onClick={() => remove(c.id)} className="text-red-600"><Trash2 size={14}/></button>
                  </div>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan="9" className="px-4 py-6 text-center text-[#0B1D3A]/50">Sem credenciais.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
