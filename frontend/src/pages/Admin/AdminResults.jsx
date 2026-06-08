import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import api from "../../lib/api";
import { ArrowLeft, Download, Award, FileDown } from "lucide-react";

const fmt = (s) => `${(s || 0).toFixed(1)}s`;

export default function AdminResults() {
  const { quizId } = useParams();
  const [items, setItems] = useState([]);

  useEffect(() => {
    api.get(`/admin/quizzes/${quizId}/results`).then((r) => setItems(r.data || []));
  }, [quizId]);

  const exportCSV = () => {
    const headers = ["pos", "name", "school", "email", "resolution", "penalty", "final"];
    const rows = items.map((r, i) => [
      i + 1,
      r.participant_name || "",
      r.school || "",
      r.email || "",
      r.resolution_seconds,
      r.penalty_seconds,
      r.final_seconds,
    ]);
    const csv = [headers, ...rows].map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `results-${quizId}.csv`; a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div data-testid="admin-results-page">
      <Link to="/admin/quizzes" className="inline-flex items-center gap-1 text-sm text-[#0B1D3A]/60 mb-4"><ArrowLeft size={14}/> Voltar</Link>
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-outfit text-3xl font-bold text-[#0B1D3A]">Resultados</h1>
        <button onClick={exportCSV} className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-[#0B1D3A] text-white font-semibold"><Download size={16}/> Exportar CSV</button>
      </div>

      <div className="rounded-2xl bg-white border border-[#0B1D3A]/5 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-[#F8FAFC] text-[#0B1D3A]/70">
            <tr>
              <th className="text-left px-4 py-3">#</th>
              <th className="text-left px-4 py-3">Nome</th>
              <th className="text-left px-4 py-3">Escola</th>
              <th className="text-left px-4 py-3">Email</th>
              <th className="text-right px-4 py-3">Resolução</th>
              <th className="text-right px-4 py-3">Penalizações</th>
              <th className="text-right px-4 py-3">Final</th>
            </tr>
          </thead>
          <tbody>
            {items.map((r, i) => (
              <tr key={r.id} className="border-t border-[#0B1D3A]/5">
                <td className="px-4 py-3 font-bold">{i + 1}</td>
                <td className="px-4 py-3">{r.participant_name}</td>
                <td className="px-4 py-3">{r.school}</td>
                <td className="px-4 py-3">{r.email}</td>
                <td className="px-4 py-3 text-right">{fmt(r.resolution_seconds)}</td>
                <td className="px-4 py-3 text-right">{fmt(r.penalty_seconds)}</td>
                <td className="px-4 py-3 text-right font-bold text-[#005F73]">{fmt(r.final_seconds)}</td>
                <td className="px-4 py-3 text-right">
                  <a href={`${process.env.REACT_APP_BACKEND_URL}/api/diploma/${r.id}?lang=pt`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-md bg-[#FFD93D]/40 text-[#856404] hover:bg-[#FFD93D]/60"><FileDown size={12}/> PDF</a>
                </td>
              </tr>
            ))}
            {items.length === 0 && <tr><td colSpan="8" className="px-4 py-8 text-center text-[#0B1D3A]/50">Sem participações ainda.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
