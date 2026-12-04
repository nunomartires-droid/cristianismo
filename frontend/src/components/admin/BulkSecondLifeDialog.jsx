import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { toast } from "sonner";
import { HeartPulse } from "lucide-react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from "../ui/dialog";

export default function BulkSecondLifeDialog({ open, quizId, rows, onClose, onDone }) {
  const [quizzes, setQuizzes] = useState([]);
  const [selected, setSelected] = useState("");
  const [picked, setPicked] = useState({});
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    setSelected("");
    setPicked(Object.fromEntries(rows.map((r) => [r.username, true])));
    api.get("/admin/quizzes").then(({ data }) => setQuizzes((data || []).filter((q) => q.type === "second_life")));
  }, [open, rows]);

  const usernames = rows.filter((r) => picked[r.username]).map((r) => r.username);

  const confirm = async () => {
    const qn = quizzes.find((q) => q.id === selected)?.name_pt || "";
    if (!window.confirm(`Atribuir a Segunda Vida "${qn}" a ${usernames.length} aluno(s) com Desistência?\n\nAs tentativas atuais ficam arquivadas, as credenciais ficam livres e os professores recebem um email.`)) return;
    setBusy(true);
    try {
      const { data } = await api.post("/admin/second-life/assign-bulk", { quiz_id: quizId, second_life_quiz_id: selected, usernames });
      toast.success(`Segunda Vida atribuída a ${data.assigned} aluno(s). ${data.emails} email(s) a enviar.`);
      onDone?.(); onClose();
    } catch (e) { toast.error(e.response?.data?.detail || "Erro ao atribuir"); }
    finally { setBusy(false); }
  };

  return (
    <Dialog open={open} onOpenChange={(o) => !o && onClose()}>
      <DialogContent className="bg-white max-w-lg" data-testid="bulk-second-life-dialog">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-[#0B1D3A]"><HeartPulse size={18} className="text-[#7C3AED]" /> Segunda vida em massa</DialogTitle>
          <DialogDescription>Alunos com resultado "Desistência" neste concurso ({usernames.length} de {rows.length} selecionados).</DialogDescription>
        </DialogHeader>
        <div className="max-h-56 overflow-y-auto rounded-xl border border-[#0B1D3A]/10 divide-y divide-[#0B1D3A]/5" data-testid="bulk-second-life-list">
          {rows.map((r) => (
            <label key={r.username} className="flex items-center gap-3 px-3 py-2 text-sm cursor-pointer hover:bg-[#7C3AED]/5">
              <input type="checkbox" checked={!!picked[r.username]} onChange={(e) => setPicked((p) => ({ ...p, [r.username]: e.target.checked }))} data-testid={`bulk-sl-check-${r.username}`} />
              <span className="font-medium text-[#0B1D3A]">{r.participant_name || "—"}</span>
              <span className="text-[#0B1D3A]/50 truncate">{r.school}</span>
              <span className="ml-auto font-mono text-xs text-[#0B1D3A]/50">{r.username}</span>
            </label>
          ))}
        </div>
        {quizzes.length === 0 ? (
          <p className="text-sm text-[#E63946]">Não existem quizzes do tipo Segunda Vida. Crie um no separador Quizzes.</p>
        ) : (
          <label className="text-sm font-semibold text-[#0B1D3A]">Quiz Segunda Vida (igual para todos)
            <select value={selected} onChange={(e) => setSelected(e.target.value)} className="w-full mt-1 px-3 py-2.5 rounded-lg border border-[#0B1D3A]/15 text-sm bg-white font-normal" data-testid="bulk-second-life-quiz-select">
              <option value="">— escolher —</option>
              {quizzes.map((q) => <option key={q.id} value={q.id}>{q.name_pt || q.name_en}{q.active === false ? " (inativo)" : ""}</option>)}
            </select>
          </label>
        )}
        <div className="flex justify-end gap-2">
          <button onClick={onClose} className="px-4 py-2 rounded-lg bg-[#0B1D3A]/5 text-sm font-semibold" data-testid="bulk-second-life-cancel">Cancelar</button>
          <button onClick={confirm} disabled={busy || !selected || usernames.length === 0} className="px-4 py-2 rounded-lg bg-[#7C3AED] text-white text-sm font-bold disabled:opacity-50" data-testid="bulk-second-life-confirm">Confirmar</button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
