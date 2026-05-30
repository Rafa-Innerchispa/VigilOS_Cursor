import { useEffect, useState } from "react";
import {
  gatewayDisplayLabel,
  loadIntelligenceGateway,
  saveIntelligenceGateway,
  type IntelligenceGatewayMode,
} from "../lib/intelligenceGateway";

type Props = {
  compact?: boolean;
};

export default function IntelligenceModeToggle({ compact = false }: Props) {
  const [mode, setMode] = useState<IntelligenceGatewayMode>(() => loadIntelligenceGateway());

  useEffect(() => {
    saveIntelligenceGateway(mode);
  }, [mode]);

  return (
    <div
      className={`rounded-xl border border-white/10 bg-slate-900/80 ${
        compact ? "p-2 space-y-1.5" : "p-3 space-y-2"
      }`}
    >
      <p className={`font-bold uppercase tracking-wider text-indigo-300 ${compact ? "text-[9px]" : "text-[10px]"}`}>
        Gateway de inteligencia
      </p>
      <div className="flex gap-1">
        <button
          type="button"
          onClick={() => setMode("aiml")}
          className={`flex-1 rounded-lg px-2 py-1.5 text-[10px] font-semibold transition ${
            mode === "aiml"
              ? "bg-indigo-600 text-white"
              : "bg-slate-800 text-slate-400 hover:text-white"
          }`}
        >
          AI/ML API
        </button>
        <button
          type="button"
          onClick={() => setMode("direct")}
          className={`flex-1 rounded-lg px-2 py-1.5 text-[10px] font-semibold transition ${
            mode === "direct"
              ? "bg-slate-600 text-white"
              : "bg-slate-800 text-slate-400 hover:text-white"
          }`}
        >
          Directo
        </button>
      </div>
      <p className={`text-slate-500 ${compact ? "text-[8px]" : "text-[9px]"}`}>
        Activo: {gatewayDisplayLabel(mode)}. Verás la fuente en el análisis y en la Risk Card.
      </p>
    </div>
  );
}

export function GatewayUsedBadge({
  gateway,
  fuentes,
}: {
  gateway?: string | null;
  fuentes?: Record<string, string | null | undefined>;
}) {
  const viaAiml = gateway !== "direct";
  return (
    <div className="space-y-1 text-[9px]">
      <span
        className={`inline-block rounded-full border px-2 py-0.5 font-bold uppercase tracking-wide ${
          viaAiml
            ? "border-indigo-400/40 bg-indigo-500/15 text-indigo-300"
            : "border-slate-500/40 bg-slate-500/10 text-slate-400"
        }`}
      >
        {viaAiml ? "Gemini vía AI/ML API" : "Gemini directo (Google)"}
      </span>
      {fuentes?.match_facial && (
        <p className="text-slate-500 font-mono">match: {fuentes.match_facial}</p>
      )}
    </div>
  );
}

/** Trazabilidad: Gemini real vs fallback y OSINT separado de visión. */
export function VisionVerificationPanel({
  verificacion,
  serpFlags,
}: {
  verificacion?: {
    modelo_vision?: string;
    proveedor?: string;
    match_llm_real?: boolean;
    osint_motor?: string;
    osint_resultados_google?: number;
  };
  serpFlags?: string[];
}) {
  if (!verificacion) return null;
  const llmOk = verificacion.match_llm_real !== false;
  return (
    <div className="mt-2 space-y-1 text-[9px] text-slate-500 border-t border-white/10 pt-2">
      <p>
        Modelo: <span className="font-mono text-slate-400">{verificacion.modelo_vision}</span>
        {" · "}
        {verificacion.proveedor}
      </p>
      {llmOk ? (
        <p className="text-emerald-400/90">
          Match facial: respuesta LLM real (no es texto simulado del servidor).
        </p>
      ) : (
        <p className="text-rose-400">
          Match facial: fallback local — Gemini/AIML no respondió; revise AIML_API_KEY o red.
        </p>
      )}
      {serpFlags && serpFlags.length > 0 ? (
        <p className="text-amber-300/90">
          OSINT (Bright Data, no Gemini): {serpFlags.join(", ")}
        </p>
      ) : verificacion.osint_resultados_google ? (
        <p>
          Búsqueda web: {verificacion.osint_resultados_google} resultados Google, sin keywords de
          riesgo.
        </p>
      ) : null}
      {verificacion.osint_motor && (
        <p className="text-slate-600">{verificacion.osint_motor}</p>
      )}
    </div>
  );
}
