import React from "react";
import { useNavigate } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import ClayCard from "../components/ClayCard";
import { GraduationCap, Trophy, Users, BookOpen, Medal, Sparkles } from "lucide-react";

export default function Home() {
  const navigate = useNavigate();
  const { t, lang } = useApp();

  const ctas = [
    { key: "home_cta_train", to: "/train", color: "coral", icon: GraduationCap, testId: "student-train-cta", sub: lang === "pt" ? "Pratica quizzes para te divertires" : "Practice quizzes for fun" },
    { key: "home_cta_compete", to: "/compete", color: "teal", icon: Trophy, testId: "student-compete-cta", sub: lang === "pt" ? "Entra com a tua credencial" : "Log in with your credential" },
    { key: "home_cta_enroll", to: "/enroll", color: "pine", icon: Users, testId: "teacher-enroll-cta", sub: lang === "pt" ? "Inscreve a turma no concurso" : "Enroll your class in the contest" },
    { key: "home_cta_rules", to: "/rules", color: "gold", icon: BookOpen, testId: "teacher-rules-cta", sub: lang === "pt" ? "Lê as regras do concurso" : "Read the contest rules" },
    { key: "home_cta_results", to: "/results", color: "midnight", icon: Medal, testId: "view-results-cta", sub: lang === "pt" ? "Vê o ranking dos melhores" : "See the top rankings" },
  ];

  return (
    <div className="relative px-6 md:px-10 pt-10 pb-10 max-w-7xl mx-auto" data-testid="home-page">
      <div className="text-center mb-12 md:mb-16">
        <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-[#FFD93D]/40 border border-[#FFD93D] text-[#0B1D3A] font-nunito font-bold text-sm">
          <Sparkles size={16} /> {lang === "pt" ? "Edição 2026" : "2026 Edition"}
        </span>
        <h1 className="font-fredoka text-4xl sm:text-5xl lg:text-6xl font-bold mt-5 tracking-tight text-[#0B1D3A]">
          {t("app_name", lang === "pt" ? "NATALMÁTICO" : "X-MATHS Challenge")}
        </h1>
        <p className="font-nunito text-base md:text-lg mt-3 text-[#0B1D3A]/70 max-w-2xl mx-auto">
          {t("tagline")}
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5 md:gap-7">
        {ctas.map((c) => (
          <ClayCard
            key={c.key}
            color={c.color}
            icon={c.icon}
            title={t(c.key)}
            subtitle={c.sub}
            onClick={() => navigate(c.to)}
            testId={c.testId}
          />
        ))}
      </div>
    </div>
  );
}
