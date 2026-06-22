import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../lib/api";
import { useApp } from "../contexts/AppContext";
import ClayCard from "./ClayCard";
import { getButtonIcon } from "../lib/buttonIcons";

const sortByOrder = (a, b) => (a.order || 0) - (b.order || 0);

export default function SideButtons() {
  const navigate = useNavigate();
  const { lang } = useApp();
  const [buttons, setButtons] = useState([]);

  useEffect(() => {
    api.get("/side-buttons").then((r) => setButtons(r.data || [])).catch(() => {});
  }, []);

  const go = (b) => {
    const url = (b.link_url || "").trim();
    if (!url) return;
    if (b.link_type === "external") {
      window.open(url, "_blank", "noopener");
    } else {
      navigate(url.startsWith("/") ? url : `/${url}`);
    }
  };

  const alunos = buttons.filter((b) => b.group === "alunos").sort(sortByOrder);
  const docentes = buttons.filter((b) => b.group === "docentes").sort(sortByOrder);

  if (buttons.length === 0) return null;

  const renderBtn = (b) => (
    <ClayCard
      key={b.id}
      color={b.color}
      format={b.format}
      effect={b.effect}
      size={b.size || "sm"}
      icon={getButtonIcon(b.icon, null)}
      title={lang === "pt" ? b.label_pt : b.label_en}
      subtitle={lang === "pt" ? b.subtitle_pt : b.subtitle_en}
      onClick={() => go(b)}
      className="w-full"
      testId={`side-btn-${b.id}`}
    />
  );

  return (
    <>
      {/* Desktop: floating corner columns */}
      {alunos.length > 0 && (
        <div className="hidden lg:flex flex-col gap-3 absolute top-2 left-0 w-60 xl:w-64 z-20" data-testid="side-buttons-alunos">
          {alunos.map(renderBtn)}
        </div>
      )}
      {docentes.length > 0 && (
        <div className="hidden lg:flex flex-col gap-3 absolute top-2 right-0 w-60 xl:w-64 z-20" data-testid="side-buttons-docentes">
          {docentes.map(renderBtn)}
        </div>
      )}

      {/* Mobile/tablet: stacked below content (Alunos first, then Docentes) */}
      <div className="lg:hidden mt-10 space-y-6" data-testid="side-buttons-mobile">
        {alunos.length > 0 && (
          <div className="space-y-3">
            {alunos.map(renderBtn)}
          </div>
        )}
        {docentes.length > 0 && (
          <div className="space-y-3">
            {docentes.map(renderBtn)}
          </div>
        )}
      </div>
    </>
  );
}
