import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { RefreshCw, CheckCircle2, XCircle, Mail } from "lucide-react";

const CONTEXT_LABELS = {
  bo_credentials: "Credenciais (backoffice)",
  credential_single: "Credencial individual",
  credential_bulk: "Credenciais em lote",
  enrollment_confirmation: "Confirmação de inscrição",
  enrollment_credentials: "Credenciais da inscrição",
};

export default function AdminEmails() {
  const [data, setData] = useState({ items: [], total: 0, failed: 0 });
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/email-logs");
      setData(data);
    } catch (e) { toast.error("Erro ao carregar registos"); }
    setLoading(false);
  };
  useEffect(() => { load(); }, []);

  return (
    <div data-testid="admin-emails-page">
      <div className="flex items-center justify-between mb-6 flex-wrap gap-3">
        <div>
          <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A]">Registo de Emails</h1>
          <p className="text-sm text-[#0B1D3A]/60 mt-1">Auditoria de todos os envios — sucesso e falhas.</p>
        </div>
        <button onClick={load} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0B1D3A] text-white font-semibold" data-testid="emails-refresh-btn">
          <RefreshCw size={16} className={loading ? "animate-spin" : ""} /> Atualizar
        </button>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <p className="text-xs text-[#0B1D3A]/60 uppercase font-bold">Total</p>
          <p className="font-fredoka text-3xl font-bold text-[#0B1D3A]" data-testid="emails-total">{data.total}</p>
        </div>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <p className="text-xs text-[#0B1D3A]/60 uppercase font-bold">Enviados</p>
          <p className="font-fredoka text-3xl font-bold text-[#2D9C5A]">{data.total - data.failed}</p>
        </div>
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5">
          <p className="text-xs text-[#0B1D3A]/60 uppercase font-bold">Falhas</p>
          <p className="font-fredoka text-3xl font-bold text-[#E63946]" data-testid="emails-failed">{data.failed}</p>
        </div>
      </div>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="text-left px-4 py-3">Estado</th>
              <th className="text-left px-4 py-3">Data</th>
              <th className="text-left px-4 py-3">Para</th>
              <th className="text-left px-4 py-3">Tipo</th>
              <th className="text-left px-4 py-3">Assunto</th>
              <th className="text-left px-4 py-3">Erro</th>
            </tr>
          </thead>
          <tbody>
            {data.items.map((e, i) => (
              <tr key={e.id} className="border-t border-[#0B1D3A]/5" data-testid={`email-row-${i}`}>
                <td className="px-4 py-3">
                  {e.ok
                    ? <span className="inline-flex items-center gap-1 text-xs text-[#2D9C5A] font-semibold"><CheckCircle2 size={14}/> OK</span>
                    : <span className="inline-flex items-center gap-1 text-xs text-[#E63946] font-semibold"><XCircle size={14}/> Falha</span>}
                </td>
                <td className="px-4 py-3 text-[#0B1D3A]/60 whitespace-nowrap">{(e.created_at || "").slice(0, 19).replace("T", " ")}</td>
                <td className="px-4 py-3">{e.to}{e.cc ? <span className="text-[#0B1D3A]/40"> (cc {e.cc})</span> : null}</td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{CONTEXT_LABELS[e.context] || e.context || "—"}</td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{e.subject}</td>
                <td className="px-4 py-3 text-[#E63946] text-xs max-w-xs truncate" title={e.error}>{e.error || ""}</td>
              </tr>
            ))}
            {data.items.length === 0 && <tr><td colSpan="6" className="px-4 py-8 text-center text-[#0B1D3A]/50"><Mail size={24} className="mx-auto mb-2 opacity-40"/>Sem registos de email ainda.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
