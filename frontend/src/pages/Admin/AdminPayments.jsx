import React, { useEffect, useState, useCallback } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { RefreshCw, CreditCard, Loader2 } from "lucide-react";

const PROVIDER_LABEL = {
  stripe: "Cartão (Stripe)", paypal: "PayPal", mbway: "MB WAY",
  multibanco: "Multibanco", pix: "PIX",
};

const STATUS_STYLE = {
  paid: "bg-[#E7F7EE] text-[#2D9C5A]",
  pending: "bg-[#FFF6E5] text-[#B7791F]",
  failed: "bg-[#FDECEC] text-[#E63946]",
};

export default function AdminPayments() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [filter, setFilter] = useState("all");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/admin/payments");
      setItems(data || []);
    } catch (_) { toast.error("Erro ao carregar pagamentos"); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const sync = async () => {
    setSyncing(true);
    try {
      const { data } = await api.post("/admin/payments/ifthenpay/sync");
      toast.success(`Sincronização concluída: ${data.confirmed} pagamento(s) confirmado(s).`);
      load();
    } catch (_) { toast.error("Erro ao sincronizar"); }
    finally { setSyncing(false); }
  };

  const displayed = items.filter((t) => filter === "all" || t.payment_status === filter);
  const totalPaid = items.filter((t) => t.payment_status === "paid")
    .reduce((s, t) => s + (t.amount || 0), 0);

  const money = (t) => (t.currency === "gbp" ? `£${(t.amount || 0).toFixed(2)}` : `${(t.amount || 0).toFixed(2)} €`);
  const fmtDate = (iso) => { try { return new Date(iso).toLocaleString("pt-PT"); } catch { return iso; } };

  return (
    <div data-testid="admin-payments-page">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <div>
          <h1 className="font-outfit text-2xl font-bold text-[#0B1D3A] flex items-center gap-2"><CreditCard size={22} /> Pagamentos</h1>
          <p className="text-sm text-[#0B1D3A]/60">Total recebido (pago): <strong className="text-[#2D9C5A]">{totalPaid.toFixed(2)} €</strong> · {items.length} transações</p>
        </div>
        <button onClick={sync} disabled={syncing} data-testid="payments-sync-btn"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0B1D3A] text-white font-semibold text-sm disabled:opacity-60">
          {syncing ? <Loader2 size={16} className="animate-spin" /> : <RefreshCw size={16} />} Sincronizar Multibanco/PIX
        </button>
      </div>

      <div className="flex items-center gap-2 mb-4">
        {["all", "paid", "pending", "failed"].map((f) => (
          <button key={f} onClick={() => setFilter(f)} data-testid={`payments-filter-${f}`}
            className={`px-3 py-1.5 rounded-full text-sm font-semibold transition ${filter === f ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/5 text-[#0B1D3A]"}`}>
            {{ all: "Todos", paid: "Pagos", pending: "Pendentes", failed: "Falhados" }[f]}
          </button>
        ))}
      </div>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/60 text-left">
            <tr>
              <th className="px-4 py-3">Data</th>
              <th className="px-4 py-3">Método</th>
              <th className="px-4 py-3">Estado</th>
              <th className="px-4 py-3 text-right">Montante</th>
              <th className="px-4 py-3">Professor</th>
              <th className="px-4 py-3">Turma / Escola</th>
              <th className="px-4 py-3">Concurso</th>
              <th className="px-4 py-3">Ref. / Código</th>
              <th className="px-4 py-3 text-center">Credenciais</th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan="9" className="px-4 py-8 text-center text-[#0B1D3A]/50"><Loader2 className="animate-spin inline" size={20} /></td></tr>}
            {!loading && displayed.map((t) => (
              <tr key={t.id} className="border-t border-[#0B1D3A]/5" data-testid={`payment-row-${t.id}`}>
                <td className="px-4 py-3 text-[#0B1D3A]/70 whitespace-nowrap">{fmtDate(t.created_at)}</td>
                <td className="px-4 py-3 font-medium">{PROVIDER_LABEL[t.provider] || t.provider}</td>
                <td className="px-4 py-3">
                  <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${STATUS_STYLE[t.payment_status] || "bg-gray-100 text-gray-500"}`}>
                    {{ paid: "Pago", pending: "Pendente", failed: "Falhado" }[t.payment_status] || t.payment_status}
                  </span>
                </td>
                <td className="px-4 py-3 text-right font-bold text-[#0B1D3A]">{money(t)}</td>
                <td className="px-4 py-3">{t.teacher_name}<br /><span className="text-xs text-[#0B1D3A]/50">{t.teacher_email}</span></td>
                <td className="px-4 py-3">{t.class_name}<br /><span className="text-xs text-[#0B1D3A]/50">{t.school}</span></td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{t.quiz_name}</td>
                <td className="px-4 py-3 text-[#0B1D3A]/70">{t.entity ? `${t.entity} / ${t.reference}` : t.enrollment_code}</td>
                <td className="px-4 py-3 text-center">{t.credentials_sent ? "✅" : "—"}</td>
              </tr>
            ))}
            {!loading && displayed.length === 0 && <tr><td colSpan="9" className="px-4 py-8 text-center text-[#0B1D3A]/50">Sem pagamentos.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
