/** Muestra si el reporte vino por AI/ML API o API directa. */
export default function IntelligenceBadge({
  fuente,
  gateway,
}: {
  fuente?: string | null;
  gateway?: string | null;
}) {
  const viaAiml =
    gateway !== "direct" &&
    (fuente === "aiml_api" ||
      (gateway && gateway.includes("aimlapi")) ||
      (fuente && fuente.startsWith("aiml_")));

  const viaDirect = gateway === "direct" || fuente === "openai" || fuente === "gemini_match";

  if (!viaAiml && !viaDirect && !fuente) return null;

  return (
    <div className="flex flex-wrap items-center gap-2 text-[10px]">
      {viaAiml ? (
        <span className="rounded-full border border-indigo-400/40 bg-indigo-500/15 px-2 py-0.5 font-bold text-indigo-300 uppercase tracking-wide">
          Inteligencia vía AI/ML API
        </span>
      ) : (
        <span className="rounded-full border border-slate-500/40 bg-slate-500/10 px-2 py-0.5 text-slate-400 uppercase tracking-wide">
          APIs directas (Google/OpenAI)
        </span>
      )}
      {viaAiml && (
        <span className="text-slate-500 font-mono">api.aimlapi.com</span>
      )}
    </div>
  );
}
