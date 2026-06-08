import React from "react";

/* Simple, soft Christmas backdrop — gradient + aurora glows only.
   No decorative motifs. Custom background upload overrides this. */
export default function ChristmasBackdrop({ bgUrl }) {
  return (
    <div className="absolute inset-0 -z-10 overflow-hidden pointer-events-none" aria-hidden>
      {bgUrl ? (
        <>
          <img src={bgUrl} alt="" className="absolute inset-0 w-full h-full object-cover" />
          <div className="absolute inset-0 bg-gradient-to-b from-white/65 via-white/45 to-white/75" />
        </>
      ) : (
        <>
          <div className="absolute -top-32 -left-32 w-[640px] h-[640px] rounded-full opacity-40 blur-3xl" style={{ background: "radial-gradient(circle, #FF6B6B 0%, transparent 70%)" }} />
          <div className="absolute -top-24 right-0 w-[560px] h-[560px] rounded-full opacity-30 blur-3xl" style={{ background: "radial-gradient(circle, #005F73 0%, transparent 70%)" }} />
          <div className="absolute bottom-0 left-1/3 w-[480px] h-[480px] rounded-full opacity-30 blur-3xl" style={{ background: "radial-gradient(circle, #FFD93D 0%, transparent 70%)" }} />
        </>
      )}
    </div>
  );
}
