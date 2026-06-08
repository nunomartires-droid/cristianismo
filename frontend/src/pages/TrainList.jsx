import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../lib/api";
import { useApp } from "../contexts/AppContext";
import { Play } from "lucide-react";

export default function TrainList() {
  const navigate = useNavigate();
  const { t, lang } = useApp();
  const [quizzes, setQuizzes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/quizzes", { params: { type: "training" } }).then((r) => {
      setQuizzes(r.data || []);
      setLoading(false);
    });
  }, []);

  return (
    <div className="max-w-5xl mx-auto px-6 md:px-10 pt-10 pb-20" data-testid="train-list-page">
      <h1 className="font-fredoka text-4xl md:text-5xl font-bold text-[#0B1D3A] mb-8">
        {t("train_title")}
      </h1>

      {loading ? (
        <p className="font-nunito text-[#0B1D3A]/60">{t("loading")}</p>
      ) : quizzes.length === 0 ? (
        <div className="rounded-3xl bg-white p-8 shadow-[0_12px_40px_-10px_rgba(11,29,58,0.1)] border border-[#0B1D3A]/5">
          <p className="font-nunito text-[#0B1D3A]/70">{t("train_empty")}</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {quizzes.map((q) => (
            <button
              key={q.id}
              onClick={() => navigate(`/play/training/${q.id}`)}
              data-testid={`train-quiz-${q.id}`}
              className="group text-left rounded-3xl bg-white p-6 border-2 border-[#0B1D3A]/5 hover:border-[#FF6B6B] hover:-translate-y-1 transition-all shadow-[0_8px_30px_-12px_rgba(11,29,58,0.15)]"
            >
              <div className="flex items-center gap-4">
                <span className="inline-flex h-14 w-14 items-center justify-center rounded-2xl bg-[#FF6B6B] shadow-[0_6px_0_#C92A2A]">
                  <Play className="text-white" strokeWidth={2.5} />
                </span>
                <div>
                  <h3 className="font-fredoka text-2xl font-bold text-[#0B1D3A]">
                    {lang === "pt" ? q.name_pt : q.name_en}
                  </h3>
                  <p className="font-nunito text-sm text-[#0B1D3A]/60 mt-1">
                    {lang === "pt" ? "Toca para começar" : "Tap to start"}
                  </p>
                </div>
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
