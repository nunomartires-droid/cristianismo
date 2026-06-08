import React from "react";

// Clay-button card. Variants set color tokens. Renders as a button.
export default function ClayCard({
  onClick,
  color = "coral",
  icon: Icon,
  title,
  subtitle,
  className = "",
  testId,
}) {
  const palette = {
    coral: {
      bg: "bg-[#FF6B6B]",
      shadow: "shadow-[0_10px_0_#C92A2A]",
      text: "text-white",
    },
    teal: {
      bg: "bg-[#005F73]",
      shadow: "shadow-[0_10px_0_#003847]",
      text: "text-white",
    },
    gold: {
      bg: "bg-[#FFD93D]",
      shadow: "shadow-[0_10px_0_#B8860B]",
      text: "text-[#0B1D3A]",
    },
    pine: {
      bg: "bg-[#2D6A4F]",
      shadow: "shadow-[0_10px_0_#13402D]",
      text: "text-white",
    },
    midnight: {
      bg: "bg-[#0B1D3A]",
      shadow: "shadow-[0_10px_0_#020610]",
      text: "text-white",
    },
  };
  const p = palette[color] || palette.coral;
  return (
    <button
      onClick={onClick}
      data-testid={testId}
      className={`group relative w-full text-left rounded-3xl ${p.bg} ${p.shadow} ${p.text} px-6 py-7 md:px-8 md:py-8 transition-transform active:translate-y-2 active:shadow-none hover:-translate-y-1 ${className}`}
    >
      <div className="flex items-start gap-4">
        {Icon && (
          <span className="inline-flex h-12 w-12 md:h-14 md:w-14 items-center justify-center rounded-2xl bg-white/20 backdrop-blur-sm">
            <Icon size={28} strokeWidth={2.5} />
          </span>
        )}
        <div className="flex-1">
          <h3 className="font-fredoka text-xl md:text-2xl font-bold leading-snug">{title}</h3>
          {subtitle && (
            <p className="font-nunito text-sm md:text-base mt-1 opacity-90">{subtitle}</p>
          )}
        </div>
      </div>
    </button>
  );
}
