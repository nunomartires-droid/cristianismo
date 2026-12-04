import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { HeartPulse } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "../ui/dialog";

const STATUS = { abandoned: "Desistência", timed_out: "Tempo esgotado", completed: "Concluído", not_played: "Não concluído" };
const fmtDate = (iso) => (iso ? new Date(iso).toLocaleString("pt-PT") : "");

export const SecondLifeBadge = ({ testId }) => (
  <span className="ml-1.5 inline-flex items-center gap-1 rounded-full bg-[#7C3AED]/10 text-[#6D28D9] px-2 py-0.5 text-[10px] font-bold uppercase" data-testid={testId}>
    <HeartPulse size={11} /> 2ª vida
  </span>
);

export default function SecondLifeDialog({ target, onClose, onDone }) {
  const [quizzes, setQuizzes] = useState([]);
  const [selected, setSelected] = useState("");
  const [info, setInfo] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!target) return;
    setSelected(""); setInfo(null);
    api.get("/admin/quizzes").then(({ data }) => setQuizzes((data || []).filter((q) => q.type === "second_life")));
    api.get("/admin/second-life/history", { params: { quiz_id: target.quizId, username: target.username } })
      .then(({ data }) => setInfo(data)).catch(() => setInfo({ history: [] }));
  }, [target]);

  const assign = async () => {
    if (!selected) { toast.error("Escolha um quiz Segunda Vida"); return; }
    const qn = quizzes.find((q) => q.id === selected)?.name_pt || "";
    if (!window.confirm(`Atribuir a Segunda Vida "${qn}" a ${target.name || target.username}?\n\nA tentativa atual fica arquivada e as credenciais ficam livres para jogar este quiz.`)) return;
    setBusy(true);
    try {
      await api.post("/admin/second-life/assign", { quiz_id: target.quizId, username: target.username, second_life_quiz_id: selected });
      toast.success("Segunda Vida atribuída. As credenciais estão livres e o professor recebe um email.");
      onDone?.(); onClose();
    } catch (e) { toast.error(e.response?.data?.detail || "Erro ao atribuir"); }
    finally { setBusy(false); }
  };

  const history = info?.history || [];
  return (
    <Dialog open={!!target} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="bg-white max-w-lg" data-testid="second-life-dialog">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-[#0B1D3A]"><HeartPulse size={18} className="text-[#7C3AED]" /> Atribuir Segunda Vida</DialogTitle>
          <DialogDescription>
            {target?.name || "—"} <span className="font-mono">({target?.username})</span>
          </DialogDescription>
        </DialogHeader>

        {history.length > 0 && (
          <div className="rounded-xl border border-[#7C3AED]/20 bg-[#7C3AED]/5 p-3 text-xs space-y-1.5" data-testid="second-life-history">
            <p className="font-bold text-[#6D28D9]">Histórico de Segundas Vidas</p>
            {history.map((h, i) => (
              <div key={i} className="text-[#0B1D3A]/80">
                {fmtDate(h.assigned_at)} — <b>{h.second_life_quiz_name}</b>
                {h.previous?.length > 0 && <> · tentativa anterior: {h.previous.map((p) => STATUS[p.status] + (p.final_seconds != null && p.status === "completed" ? ` (${p.final_seconds.toFixed(1)}s)` : "")).join(", ")}</>}
              </div>
            ))}
            {info?.current && (
              <div className="pt-1 text-[#0B1D3A]">Resultado atual: <b>{info.current.abandoned ? "Desistência" : info.current.timed_out ? "Tempo esgotado" : info.current.final_seconds != null ? `${info.current.final_seconds.toFixed(1)}s` : "por jogar"}</b></div>
            )}
          </div>
        )}

        {quizzes.length === 0 ? (
          <p className="text-sm text-[#E63946]" data-testid="second-life-none">Não existem quizzes do tipo Segunda Vida. Crie um no separador Quizzes.</p>
        ) : (
          <label className="text-sm font-semibold text-[#0B1D3A]">Quiz Segunda Vida
            <select value={selected} onChange={(e) => setSelected(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-lg border border-[#0B1D3A]/15 text-sm bg-white font-normal" data-testid="second-life-quiz-select">
              <option value="">— escolher —</option>
              {quizzes.map((q) => <option key={q.id} value={q.id}>{q.name_pt || q.name_en}{q.active === false ? " (inativo)" : ""}</option>)}
            </select>
          </label>
        )}
        <p className="text-xs text-[#0B1D3A]/55">O resultado conta para a classificação deste concurso. A tentativa atual fica guardada no histórico.</p>
        <div className="flex justify-end gap-2">
          <button onClick={onClose} className="px-4 py-2 rounded-lg bg-[#0B1D3A]/5 text-sm font-semibold" data-testid="second-life-cancel">Cancelar</button>
          <button onClick={assign} disabled={busy || !selected} className="px-4 py-2 rounded-lg bg-[#7C3AED] text-white text-sm font-bold disabled:opacity-50" data-testid="second-life-confirm">Confirmar</button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
