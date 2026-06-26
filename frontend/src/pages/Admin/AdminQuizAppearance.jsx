import React, { useEffect, useState } from "react";
import api from "../../lib/api";
import { useApp } from "../../contexts/AppContext";
import { toast } from "sonner";
import { Save, Image as ImageIcon } from "lucide-react";

const clamp = (v, min, max) => Math.min(max, Math.max(min, Number(v) || min));

const SAMPLE = {
  question: "O Pai Natal somou as idades dos seus dois elfos mais novos e obteve 12. Quantos anos passaram?",
  options: ["2 anos", "4 anos", "6 anos", "8 anos"],
};

function Slider({ label, value, min, max, step = 1, suffix, onChange, testId }) {
  return (
    <label className="block">
      <div className="flex items-center justify-between text-sm font-semibold text-[#0B1D3A]">
        <span>{label}</span>
        <span className="tabular-nums text-[#005F73]">{value}{suffix}</span>
      </div>
      <input
        type="range" min={min} max={max} step={step} value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full mt-2 accent-[#005F73]" data-testid={testId}
      />
      <div className="flex justify-between text-[10px] text-[#0B1D3A]/40 mt-0.5">
        <span>{min}{suffix}</span><span>{max}{suffix}</span>
      </div>
    </label>
  );
}

export default function AdminQuizAppearance() {
  const { settings, refreshSettings } = useApp();
  const [imageWidth, setImageWidth] = useState(70);
  const [questionPx, setQuestionPx] = useState(22);
  const [answerPx, setAnswerPx] = useState(16);
  const [aspect, setAspect] = useState("auto");
  const [fit, setFit] = useState("contain");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!settings) return;
    setImageWidth(clamp(settings.quiz_image_width_pct ?? 70, 20, 100));
    setQuestionPx(clamp(settings.quiz_question_text_px ?? 22, 12, 48));
    setAnswerPx(clamp(settings.quiz_answer_text_px ?? 16, 12, 36));
    setAspect(settings.quiz_image_aspect || "auto");
    setFit(settings.quiz_image_fit === "cover" ? "cover" : "contain");
  }, [settings]);

  const save = async () => {
    setSaving(true);
    try {
      await api.put("/admin/settings_x", {
        quiz_image_width_pct: imageWidth,
        quiz_question_text_px: questionPx,
        quiz_answer_text_px: answerPx,
        quiz_image_aspect: aspect,
        quiz_image_fit: fit,
      });
      await refreshSettings();
      toast.success("Aparência do quiz guardada");
    } catch (e) {
      toast.error("Erro ao guardar");
    } finally {
      setSaving(false);
    }
  };

  const fixedAspect = aspect !== "auto";
  const previewAspect = fixedAspect ? aspect.replace("/", " / ") : "4 / 3";

  return (
    <div className="space-y-6" data-testid="admin-quiz-appearance">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-outfit font-bold text-2xl text-[#0B1D3A]">Aparência do Quiz</h1>
          <p className="text-sm text-[#0B1D3A]/55 mt-1">
            Tamanho da imagem, do texto da pergunta e dos botões de resposta no ecrã de jogo. Aplica-se a todos os quizzes.
          </p>
        </div>
        <button
          onClick={save} disabled={saving}
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-[#005F73] hover:bg-[#0a4f5e] text-white font-bold text-sm transition-colors disabled:opacity-60 shrink-0"
          data-testid="quiz-appearance-save"
        >
          <Save size={16} /> {saving ? "A guardar..." : "Guardar"}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[320px_1fr] gap-6">
        {/* Controls */}
        <div className="rounded-2xl bg-white p-5 border border-[#0B1D3A]/5 space-y-6 h-fit">
          <Slider label="Tamanho da imagem" value={imageWidth} min={20} max={100} suffix="%"
            onChange={(v) => setImageWidth(clamp(v, 20, 100))} testId="slider-image-width" />

          <label className="block">
            <span className="text-sm font-semibold text-[#0B1D3A]">Proporção da janela da imagem</span>
            <select value={aspect} onChange={(e) => setAspect(e.target.value)}
              className="w-full mt-1.5 px-3 py-2 rounded-lg border border-[#0B1D3A]/15 text-sm" data-testid="select-image-aspect">
              <option value="auto">Automática (proporção original)</option>
              <option value="1/1">Quadrada (1:1)</option>
              <option value="4/3">Paisagem (4:3)</option>
              <option value="16/9">Panorâmica (16:9)</option>
              <option value="3/4">Retrato (3:4)</option>
            </select>
          </label>

          {fixedAspect && (
            <div data-testid="image-fit-wrap">
              <span className="text-sm font-semibold text-[#0B1D3A]">Ajuste dentro da janela</span>
              <div className="flex gap-2 mt-1.5">
                {[["contain", "Conter (sem cortar)"], ["cover", "Cobrir (preenche/corta)"]].map(([val, lbl]) => (
                  <button key={val} type="button" onClick={() => setFit(val)} data-testid={`fit-${val}`}
                    className={`flex-1 px-3 py-2 rounded-lg text-xs font-semibold border transition-colors ${fit === val ? "bg-[#005F73] text-white border-[#005F73]" : "bg-white text-[#0B1D3A] border-[#0B1D3A]/15 hover:border-[#005F73]"}`}>
                    {lbl}
                  </button>
                ))}
              </div>
            </div>
          )}

          <Slider label="Tamanho do texto da pergunta" value={questionPx} min={12} max={48} suffix="px"
            onChange={(v) => setQuestionPx(clamp(v, 12, 48))} testId="slider-question-px" />
          <Slider label="Tamanho do texto das respostas" value={answerPx} min={12} max={36} suffix="px"
            onChange={(v) => setAnswerPx(clamp(v, 12, 36))} testId="slider-answer-px" />
          <button
            onClick={() => { setImageWidth(70); setQuestionPx(22); setAnswerPx(16); setAspect("auto"); setFit("contain"); }}
            className="text-xs font-semibold text-[#005F73] hover:underline" data-testid="quiz-appearance-reset"
          >
            Repor valores recomendados
          </button>
        </div>

        {/* Live preview */}
        <div className="rounded-2xl bg-[#FDFBF7] p-4 sm:p-6 border border-[#0B1D3A]/10 overflow-hidden" data-testid="quiz-appearance-preview">
          <div className="font-nunito text-xs font-bold text-[#0B1D3A]/40 mb-3 text-center uppercase tracking-wide">
            Pré-visualização
          </div>
          <div className="font-nunito text-sm font-bold text-[#0B1D3A]/50 mb-3 text-center">Pergunta 1 de 5</div>

          <div className="mx-auto rounded-3xl overflow-hidden bg-white shadow-[0_12px_40px_-10px_rgba(11,29,58,0.15)] border border-[#0B1D3A]/5 mb-6 flex items-center justify-center"
            style={{ width: `${imageWidth}%`, maxWidth: "100%", aspectRatio: previewAspect }} data-testid="preview-image-box">
            <div className="flex flex-col items-center text-[#0B1D3A]/30">
              <ImageIcon size={48} />
              <span className="text-xs font-bold mt-2">Imagem da pergunta{fixedAspect ? ` · ${aspect.replace("/", ":")} · ${fit === "cover" ? "cobrir" : "conter"}` : " · proporção original"}</span>
            </div>
          </div>

          <h2 className="font-fredoka font-bold text-[#0B1D3A] mb-6 text-center leading-snug"
            style={{ fontSize: `${questionPx}px` }} data-testid="preview-question-text">
            {SAMPLE.question}
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {SAMPLE.options.map((opt, i) => (
              <div key={i}
                style={{ fontSize: `${answerPx}px` }}
                className="rounded-2xl border-2 border-[#0B1D3A]/10 bg-white px-5 py-4 text-left font-fredoka font-semibold text-[#0B1D3A] shadow-[0_4px_0_rgba(11,29,58,0.08)]"
                data-testid={`preview-answer-${i}`}
              >
                <span className="inline-flex h-8 w-8 items-center justify-center rounded-full font-bold mr-3 bg-[#FFD93D] text-[#0B1D3A]">
                  {String.fromCharCode(65 + i)}
                </span>
                {opt}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
