import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import api from "../lib/api";
import ClayCard from "../components/ClayCard";
import ChristmasBackdrop from "../components/ChristmasBackdrop";
import StylizedLogo from "../components/StylizedLogo";
import Countdown from "../components/Countdown";
import { GraduationCap, Trophy, Users, BookOpen, Medal, Sparkles, FileText, X, Award, Download } from "lucide-react";
import DiplomaFetchModal from "../components/DiplomaFetchModal";

const EXTRA_COLORS = ["coral", "teal", "gold", "pine", "midnight"];

export default function Home() {
  const navigate = useNavigate();
  const { t, lang, settings } = useApp();
  const backendUrl = process.env.REACT_APP_BACKEND_URL;
  const [customButtons, setCustomButtons] = useState([]);
  const [textModal, setTextModal] = useState(null);
  const [diplomaMode, setDiplomaMode] = useState(null);

  useEffect(() => {
    api.get("/home-buttons").then((r) => setCustomButtons(r.data || [])).catch(() => {});
  }, []);

  const onCustomClick = (b) => {
    if (b.content_type === "pdf" && b.pdf_path) {
      window.open(`${backendUrl}/api/files/${b.pdf_path}`, "_blank", "noopener");
    } else {
      setTextModal({
        title: lang === "pt" ? b.label_pt : b.label_en,
        content: lang === "pt" ? b.content_pt : b.content_en,
      });
    }
  };

  const bgPath = lang === "en" ? (settings.background_image_path_en || settings.background_image_path) : settings.background_image_path;
  const bgUrl = bgPath ? `${backendUrl}/api/files/${bgPath}` : null;

  const logoPath = lang === "en" ? settings.logo_image_path_en : settings.logo_image_path_pt;
  const logoUrl = logoPath ? `${backendUrl}/api/files/${logoPath}` : null;

  const showLogo = settings.show_logo_image !== false && logoUrl;
  const showText = settings.show_logo_text !== false;
  const position = settings.countdown_position || "below_tagline";

  const ctas = [
    { key: "home_cta_train", to: "/train", color: "coral", icon: GraduationCap, testId: "student-train-cta", sub: lang === "pt" ? "Pratica quizzes para te divertires" : "Practice quizzes for fun" },
    { key: "home_cta_compete", to: "/compete", color: "teal", icon: Trophy, testId: "student-compete-cta", sub: lang === "pt" ? "Entra com a tua credencial" : "Log in with your credential" },
    { key: "home_cta_enroll", to: "/enroll", color: "pine", icon: Users, testId: "teacher-enroll-cta", sub: lang === "pt" ? "Inscreve a turma no concurso" : "Enroll your class in the contest" },
    { key: "home_cta_rules", to: "/rules", color: "gold", icon: BookOpen, testId: "teacher-rules-cta", sub: lang === "pt" ? "Lê as regras do concurso" : "Read the contest rules" },
    { key: "home_cta_results", to: "/results", color: "midnight", icon: Medal, testId: "view-results-cta", sub: lang === "pt" ? "Vê o ranking dos melhores" : "See the top rankings" },
  ];

  const diplomaCtas = [
    {
      key: "home_cta_student_diploma",
      label: t("home_cta_student_diploma", lang === "pt" ? "Sou aluno e quero o meu diploma" : "I am a student and want my diploma"),
      color: "gold", icon: Award, testId: "student-diploma-cta",
      sub: lang === "pt" ? "Entra com a tua credencial" : "Log in with your credential",
      mode: "student",
    },
    {
      key: "home_cta_teacher_diploma",
      label: t("home_cta_teacher_diploma", lang === "pt" ? "Sou professor e quero os diplomas dos meus alunos" : "I am a teacher and want my students' diplomas"),
      color: "pine", icon: Download, testId: "teacher-diploma-cta",
      sub: lang === "pt" ? "Indica o teu email" : "Enter your email",
      mode: "teacher",
    },
  ];

  const cd = <Countdown />;

  return (
    <div className="relative px-6 md:px-10 pt-10 pb-10 max-w-7xl mx-auto" data-testid="home-page">
      <ChristmasBackdrop bgUrl={bgUrl} gradient={settings.background_gradient} customGradient={settings.background_gradient_custom} />

      <div className="text-center mb-10 md:mb-14 relative">
        {position === "below_badge" ? (
          <div className="flex flex-col items-center gap-4">
            <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-[#FFD93D]/70 border border-[#FFD93D] text-[#0B1D3A] font-nunito font-bold text-sm shadow-sm">
              <Sparkles size={16} /> {t("edition_badge", lang === "pt" ? "Edição 2026" : "2026 Edition")}
            </span>
            {cd}
          </div>
        ) : (
          <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-[#FFD93D]/70 border border-[#FFD93D] text-[#0B1D3A] font-nunito font-bold text-sm shadow-sm">
            <Sparkles size={16} /> {t("edition_badge", lang === "pt" ? "Edição 2026" : "2026 Edition")}
          </span>
        )}

        {showLogo && (
          <div className="mt-5 mb-2 flex justify-center">
            <img src={logoUrl} alt="" className="h-20 md:h-28" />
          </div>
        )}
        {showText && (
          <div className={`${showLogo ? "mt-2" : "mt-5"} mb-2 flex justify-center`}>
            <StylizedLogo lang={lang} text={t("app_name", lang === "pt" ? "NATALMÁTICO" : "X-MATHS Challenge")} size="lg" />
          </div>
        )}

        {position === "below_logo" && cd}

        <p className="font-nunito text-base md:text-lg mt-2 text-[#0B1D3A]/80 max-w-2xl mx-auto">
          {t("tagline")}
        </p>

        {position === "below_tagline" && cd}
      </div>

      <div className="flex flex-wrap justify-center gap-5 md:gap-7">
        {ctas.map((c) => (
          <div key={c.key} className="w-full sm:w-[calc(50%-1rem)] lg:w-[calc(33.333%-1.2rem)]">
            <ClayCard color={c.color} icon={c.icon} title={t(c.key)} subtitle={c.sub} onClick={() => navigate(c.to)} testId={c.testId} />
          </div>
        ))}
        {customButtons.map((b, i) => (
          <div key={b.id} className="w-full sm:w-[calc(50%-1rem)] lg:w-[calc(33.333%-1.2rem)]">
            <ClayCard
              color={EXTRA_COLORS[i % EXTRA_COLORS.length]}
              icon={FileText}
              title={lang === "pt" ? b.label_pt : b.label_en}
              subtitle={b.content_type === "pdf" ? (lang === "pt" ? "Abrir documento PDF" : "Open PDF document") : (lang === "pt" ? "Ver informação" : "View information")}
              onClick={() => onCustomClick(b)}
              testId={`home-custom-btn-${b.id}`}
            />
          </div>
        ))}
        {diplomaCtas.map((c) => (
          <div key={c.key} className="w-full sm:w-[calc(50%-1rem)] lg:w-[calc(33.333%-1.2rem)]">
            <ClayCard color={c.color} icon={c.icon} title={c.label} subtitle={c.sub} onClick={() => setDiplomaMode(c.mode)} testId={c.testId} />
          </div>
        ))}
      </div>

      {position === "below_buttons" && <div className="mt-10 text-center">{cd}</div>}
      {position === "below_lang" && (
        <div className="absolute top-20 right-6 md:right-10 z-30">{cd}</div>
      )}
      {position === "below_logo_corner" && (
        <div className="absolute top-20 left-6 md:left-10 z-30">{cd}</div>
      )}

      {textModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0B1D3A]/60 backdrop-blur-sm px-4" data-testid="home-text-modal" onClick={() => setTextModal(null)}>
          <div className="bg-white rounded-3xl p-6 md:p-8 max-w-2xl w-full max-h-[80vh] overflow-y-auto shadow-2xl relative" onClick={(e) => e.stopPropagation()}>
            <button onClick={() => setTextModal(null)} data-testid="home-text-modal-close" className="absolute top-4 right-4 inline-flex h-9 w-9 items-center justify-center rounded-full bg-[#0B1D3A]/5 hover:bg-[#0B1D3A]/10 text-[#0B1D3A]"><X size={18} /></button>
            <div className="flex items-center gap-3 mb-4 pr-10">
              <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-[#FF6B6B] text-white"><FileText size={20} /></span>
              <h2 className="font-fredoka text-2xl font-bold text-[#0B1D3A]">{textModal.title}</h2>
            </div>
            <p className="font-nunito text-[#0B1D3A]/80 whitespace-pre-wrap leading-relaxed">{textModal.content}</p>
          </div>
        </div>
      )}
      {diplomaMode && (
        <DiplomaFetchModal mode={diplomaMode} lang={lang} onClose={() => setDiplomaMode(null)} />
      )}
    </div>
  );
}
