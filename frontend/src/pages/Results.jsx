import React, { useEffect, useState } from "react";
import api from "../lib/api";
import { useApp } from "../contexts/AppContext";

const fmt = (s) => {
  const m = Math.floor(s / 60);
  const r = (s - m * 60).toFixed(1);
  return m > 0 ? `${m}m ${r}s` : `${r}s`;
};

export default function Results() {
  const { t, lang, settings } = useApp();
  const [quizzes, setQuizzes] = useState([]);
  const [quizId, setQuizId] = useState("");
  const [rankings, setRankings] = useState([]);

  useEffect(() => {
    api.get("/quizzes", { params: { type: "competition" } }).then((r) => {
      setQuizzes(r.data || []);
      if ((r.data || []).length > 0) setQuizId(r.data[0].id);
    });
  }, []);

  useEffect(() => {
    if (!quizId) return;
    api.get(`/rankings/${quizId}`).then((r) => setRankings(r.data || []));
  }, [quizId]);

  return (
    <div className="max-w-4xl mx-auto px-6 md:px-10 pt-10 pb-20" data-testid="results-page">
      <h1 className="font-fredoka text-4xl md:text-5xl font-bold text-[#0B1D3A] mb-6">{t("results_title")}</h1>

      <div className="rounded-3xl bg-white p-6 md:p-8 shadow-[0_12px_40px_-10px_rgba(11,29,58,0.1)] border border-[#0B1D3A]/5">
        <div className="mb-5">
          <label className="block font-nunito font-bold text-sm text-[#0B1D3A] mb-2">{t("results_pick")}</label>
          <select
            value={quizId}
            onChange={(e) => setQuizId(e.target.value)}
            data-testid="results-quiz-select"
            className="w-full px-4 py-3 rounded-2xl border-2 border-[#0B1D3A]/10 focus:border-[#005F73] outline-none font-nunito"
          >
            {quizzes.length === 0 && <option>{lang === "pt" ? "Sem concursos" : "No contests"}</option>}
            {quizzes.map((q) => (
              <option key={q.id} value={q.id}>{lang === "pt" ? q.name_pt : q.name_en}</option>
            ))}
          </select>
        </div>

        {rankings.length === 0 ? (
          <p className="font-nunito text-[#0B1D3A]/70 py-6 text-center">{t("results_empty")}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full font-nunito" data-testid="results-table">
              <thead>
                <tr className="text-left text-[#0B1D3A]/60 text-sm uppercase font-bold border-b border-[#0B1D3A]/10">
                  <th className="py-3">{t("results_pos")}</th>
                  <th className="py-3">{t("results_name")}</th>
                  {settings.show_school_in_ranking && <th className="py-3">{t("results_school")}</th>}
                  <th className="py-3 text-right">{t("results_final_time")}</th>
                </tr>
              </thead>
              <tbody>
                {rankings.map((r) => (
                  <tr key={r.position} className="border-b border-[#0B1D3A]/5 hover:bg-[#FDFBF7]">
                    <td className="py-3 font-fredoka font-bold text-lg text-[#FF6B6B]">{r.position}</td>
                    <td className="py-3 font-fredoka font-bold text-[#0B1D3A]">{r.name}</td>
                    {settings.show_school_in_ranking && <td className="py-3 text-[#0B1D3A]/70">{r.school}</td>}
                    <td className="py-3 text-right font-fredoka font-bold text-[#005F73]">{fmt(r.final_seconds)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
