import React from "react";
import { SlidersHorizontal } from "lucide-react";

export default function AdminMainSettings() {
  return (
    <div className="max-w-3xl" data-testid="admin-main-settings">
      <div className="flex items-center gap-3 mb-6">
        <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-[#0B1D3A] text-white">
          <SlidersHorizontal size={22} />
        </span>
        <div>
          <h1 className="font-outfit font-bold text-2xl text-[#0B1D3A]" data-testid="admin-main-settings-title">
            Definições principal
          </h1>
          <p className="text-sm text-[#0B1D3A]/55">Definições gerais do site.</p>
        </div>
      </div>

      <div className="rounded-2xl border border-dashed border-[#0B1D3A]/20 bg-white p-10 text-center" data-testid="admin-main-settings-empty">
        <p className="font-outfit font-semibold text-[#0B1D3A]/70">Separador vazio</p>
        <p className="text-sm text-[#0B1D3A]/50 mt-1">
          As opções serão adicionadas aqui. Indica que definições queres incluir.
        </p>
      </div>
    </div>
  );
}
