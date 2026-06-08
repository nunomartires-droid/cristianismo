import React from "react";
import { useNavigate } from "react-router-dom";
import { useApp } from "../contexts/AppContext";
import ClayCard from "../components/ClayCard";
import ChristmasBackdrop from "../components/ChristmasBackdrop";
import StylizedLogo from "../components/StylizedLogo";
import Countdown from "../components/Countdown";
import { GraduationCap, Trophy, Users, BookOpen, Medal, Sparkles } from "lucide-react";

export default function Home() {
  const navigate = useNavigate();
  const { t, lang, settings } = useApp();
  const backendUrl = process.env.REACT_APP_BACKEND_URL;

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

        {position === "above_logo" && cd}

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
      </div>

      {position === "below_buttons" && <div className="mt-10 text-center">{cd}</div>}
      {position === "below_lang" && (
        <div className="absolute top-20 right-6 md:right-10 z-30">{cd}</div>
      )}
      {position === "below_logo_corner" && (
        <div className="absolute top-20 left-6 md:left-10 z-30">{cd}</div>
      )}
      {position === "bottom_right_fixed" && (
        <div className="absolute bottom-20 right-6 md:right-10 z-30">{cd}</div>
      )}
      {position === "bottom_left_fixed" && (
        <div className="absolute bottom-20 left-6 md:left-10 z-30">{cd}</div>
      )}
    </div>
  );
}
