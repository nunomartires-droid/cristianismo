import React, { useEffect, useState, useCallback } from "react";
import { useParams, useSearchParams } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import api from "../lib/api";
import { toast } from "sonner";
import { CreditCard, CheckCircle2, Loader2, Banknote, Clock } from "lucide-react";

const SOON = ["PayPal", "MB WAY", "Multibanco", "PIX"];

export default function EnrollPayment() {
  const { id } = useParams();
  const { lang } = useApp();
  const pt = lang === "pt";
  const tr = (a, b) => (pt ? a : b);
  const [searchParams] = useSearchParams();
  const sessionId = searchParams.get("session_id");

  const [info, setInfo] = useState(null);
  const [currency, setCurrency] = useState("eur");
  const [paying, setPaying] = useState(false);
  const [phase, setPhase] = useState(sessionId ? "verifying" : "options"); // options | verifying | paid | failed
  const [showTransfer, setShowTransfer] = useState(false);

  const loadInfo = useCallback(async () => {
    const { data } = await api.get(`/enrollment/${id}/payment-info`);
    setInfo(data);
    setCurrency(data.amount_eur > 0 ? "eur" : "gbp");
    return data;
  }, [id]);

  useEffect(() => {
    loadInfo().catch(() => setInfo(false));
  }, [loadInfo]);

  // Poll payment status when returning from Stripe
  useEffect(() => {
    if (!sessionId) return;
    let attempts = 0;
    let active = true;
    const poll = async () => {
      try {
        const { data } = await api.get(`/payments/status/${sessionId}`);
        if (!active) return;
        if (data.payment_status === "paid") { setPhase("paid"); loadInfo(); return; }
        if (data.status === "expired") { setPhase("failed"); return; }
      } catch (_) {}
      attempts += 1;
      if (attempts < 8 && active) setTimeout(poll, 2000);
      else if (active) setPhase("failed");
    };
    poll();
    return () => { active = false; };
  }, [sessionId, loadInfo]);

  const payStripe = async () => {
    setPaying(true);
    try {
      const { data } = await api.post(`/payments/enrollment/${id}/checkout`, {
        origin_url: window.location.origin, currency, lang,
      });
      window.location.href = data.url;
    } catch (err) {
      toast.error(err.response?.data?.detail || tr("Erro ao iniciar pagamento", "Could not start payment"));
      setPaying(false);
    }
  };

  if (info === null) {
    return <div className="min-h-[50vh] flex items-center justify-center"><Loader2 className="animate-spin text-[#FF6B6B]" size={32} /></div>;
  }
  if (info === false) {
    return <div className="text-center pt-20 font-fredoka text-2xl text-[#0B1D3A]" data-testid="enroll-payment-notfound">{tr("Inscrição não encontrada.", "Enrollment not found.")}</div>;
  }

  const quizName = pt ? info.quiz_name_pt : info.quiz_name_en;
  const amount = currency === "gbp" ? info.amount_gbp : info.amount_eur;
  const amountLabel = currency === "gbp" ? `£${(amount || 0).toFixed(2)}` : `${(amount || 0).toFixed(2)} €`;
  const instructions = (pt ? info.payment_instructions_pt : info.payment_instructions_en) || info.payment_instructions_pt;

  if (phase === "paid" || info.credentials_sent) {
    return (
      <div className="max-w-2xl mx-auto px-6 pt-16 pb-20 text-center" data-testid="enroll-payment-success">
        <CheckCircle2 size={72} className="text-[#2D9C5A] mx-auto mb-4" />
        <h1 className="font-fredoka text-4xl font-bold text-[#0B1D3A] mb-3">{tr("Pagamento confirmado!", "Payment confirmed!")}</h1>
        <p className="font-nunito text-lg text-[#0B1D3A]/70">
          {tr(
            "Obrigado! As credenciais dos alunos foram enviadas para o teu email.",
            "Thank you! The students' credentials have been emailed to you."
          )}
        </p>
      </div>
    );
  }

  if (phase === "verifying") {
    return (
      <div className="max-w-2xl mx-auto px-6 pt-20 pb-20 text-center" data-testid="enroll-payment-verifying">
        <Loader2 className="animate-spin text-[#FF6B6B] mx-auto mb-4" size={40} />
        <h1 className="font-fredoka text-3xl font-bold text-[#0B1D3A]">{tr("A confirmar o pagamento...", "Confirming your payment...")}</h1>
        <p className="font-nunito text-[#0B1D3A]/60 mt-2">{tr("Aguarda um momento, por favor.", "Please wait a moment.")}</p>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto px-6 md:px-10 pt-10 pb-20" data-testid="enroll-payment-page">
      <h1 className="font-fredoka text-4xl font-bold text-[#0B1D3A] mb-2 text-center">{tr("Pagamento da inscrição", "Enrollment payment")}</h1>
      <p className="text-center font-nunito text-[#0B1D3A]/60 mb-6">{quizName} · {info.class_name} · {info.num_students} {tr("alunos", "students")}</p>

      {phase === "failed" && (
        <div className="rounded-2xl bg-red-50 border border-red-200 px-4 py-3 text-center mb-5" data-testid="enroll-payment-failed">
          <span className="font-nunito font-semibold text-red-600">{tr("O pagamento não foi concluído. Tenta novamente.", "Payment was not completed. Please try again.")}</span>
        </div>
      )}

      <div className="rounded-3xl bg-white p-6 md:p-8 border border-[#0B1D3A]/5 shadow-[0_12px_40px_-10px_rgba(11,29,58,0.1)] space-y-5">
        {info.amount_eur > 0 && info.amount_gbp > 0 && (
          <div className="flex items-center justify-center gap-2" data-testid="enroll-currency-toggle">
            {["eur", "gbp"].map((c) => (
              <button key={c} onClick={() => setCurrency(c)}
                className={`px-4 py-1.5 rounded-full font-fredoka font-bold text-sm transition-colors ${currency === c ? "bg-[#0B1D3A] text-white" : "bg-[#0B1D3A]/5 text-[#0B1D3A]"}`}
                data-testid={`enroll-currency-${c}`}>
                {c === "eur" ? "EUR €" : "GBP £"}
              </button>
            ))}
          </div>
        )}

        <div className="rounded-2xl bg-[#FFF6E5] border border-[#FFD93D] px-4 py-4 text-center" data-testid="enroll-payment-amount">
          <span className="block text-sm text-[#0B1D3A]/60 font-nunito">{tr("Total a pagar", "Total to pay")}</span>
          <span className="font-fredoka font-bold text-3xl text-[#0B1D3A]">{amountLabel}</span>
        </div>

        <button onClick={payStripe} disabled={paying || amount <= 0}
          className="w-full inline-flex items-center justify-center gap-2 px-6 py-4 rounded-2xl bg-[#635BFF] hover:bg-[#5147e6] text-white font-fredoka font-bold text-lg transition-colors disabled:opacity-60"
          data-testid="pay-stripe-btn">
          {paying ? <Loader2 size={18} className="animate-spin" /> : <CreditCard size={18} />}
          {tr("Pagar com cartão · Apple Pay · Google Pay", "Pay by card · Apple Pay · Google Pay")}
        </button>

        <div className="grid grid-cols-2 gap-3">
          {SOON.map((m) => (
            <button key={m} disabled
              className="inline-flex items-center justify-center gap-1.5 px-4 py-3 rounded-2xl border-2 border-dashed border-[#0B1D3A]/15 text-[#0B1D3A]/40 font-fredoka font-bold text-sm cursor-not-allowed"
              data-testid={`pay-soon-${m.replace(/\s/g, "").toLowerCase()}`}>
              <Clock size={14} /> {m} <span className="text-[10px] font-nunito">({tr("em breve", "soon")})</span>
            </button>
          ))}
        </div>

        <div className="border-t border-[#0B1D3A]/10 pt-4">
          <button onClick={() => setShowTransfer((s) => !s)}
            className="w-full inline-flex items-center justify-center gap-2 px-6 py-3 rounded-2xl border-2 border-[#0B1D3A]/15 text-[#0B1D3A] font-fredoka font-bold hover:bg-[#0B1D3A]/5 transition-colors"
            data-testid="pay-transfer-btn">
            <Banknote size={18} /> {tr("Pagar por transferência", "Pay by bank transfer")}
          </button>
          {showTransfer && (
            <div className="mt-3 rounded-2xl bg-[#F8FAFC] border border-[#0B1D3A]/10 px-4 py-3" data-testid="enroll-transfer-instructions">
              {instructions ? (
                <p className="font-nunito text-sm text-[#0B1D3A]/80 whitespace-pre-wrap">{instructions}</p>
              ) : (
                <p className="font-nunito text-sm text-[#0B1D3A]/60">{tr("Contacta-nos para os dados de transferência.", "Contact us for transfer details.")}</p>
              )}
              <p className="font-nunito text-xs text-[#0B1D3A]/50 mt-3">
                {tr(
                  "Indica o código da inscrição na transferência: ",
                  "Include the enrollment code in your transfer: "
                )}<strong>{info.code}</strong>. {tr("As credenciais são enviadas após confirmarmos o pagamento.", "Credentials are sent once we confirm the payment.")}
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
