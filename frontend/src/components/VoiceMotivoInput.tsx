import { useCallback, useRef, useState } from "react";
import { transcribirVozMotivo } from "../api";

type Props = {
  onText: (text: string) => void;
  lang?: "es" | "en";
  disabled?: boolean;
};

export default function VoiceMotivoInput({
  onText,
  lang = "es",
  disabled = false,
}: Props) {
  const [recording, setRecording] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const mediaRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);

  const labels = {
    es: {
      record: "Dictar motivo",
      stop: "Transcribir…",
      recording: "Grabando… suelta para enviar",
      hint: "Speechmatics — español",
    },
    en: {
      record: "Dictate reason",
      stop: "Transcribing…",
      recording: "Recording… release to send",
      hint: "Speechmatics — Spanish",
    },
  };
  const t = labels[lang];

  const stopRecording = useCallback(async () => {
    const rec = mediaRef.current;
    if (!rec || rec.state === "inactive") return;
    rec.stop();
    setRecording(false);
  }, []);

  const startRecording = useCallback(async () => {
    setError(null);
    if (!navigator.mediaDevices?.getUserMedia) {
      setError(lang === "es" ? "Micrófono no disponible" : "Microphone unavailable");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mime =
        MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
          ? "audio/webm;codecs=opus"
          : "audio/webm";
      const rec = new MediaRecorder(stream, { mimeType: mime });
      chunksRef.current = [];
      rec.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      rec.onstop = async () => {
        stream.getTracks().forEach((tr) => tr.stop());
        const blob = new Blob(chunksRef.current, { type: mime });
        if (blob.size < 500) {
          setError(lang === "es" ? "Audio muy corto" : "Audio too short");
          return;
        }
        setProcessing(true);
        try {
          const { texto } = await transcribirVozMotivo(blob, "motivo.webm");
          if (texto?.trim()) onText(texto.trim());
        } catch (err) {
          setError(err instanceof Error ? err.message : "Error de voz");
        } finally {
          setProcessing(false);
        }
      };
      mediaRef.current = rec;
      rec.start();
      setRecording(true);
    } catch {
      setError(lang === "es" ? "Permiso de micrófono denegado" : "Microphone permission denied");
    }
  }, [lang, onText]);

  const handlePointerDown = () => {
    if (disabled || processing) return;
    void startRecording();
  };

  const handlePointerUp = () => {
    if (recording) void stopRecording();
  };

  return (
    <div className="space-y-1.5">
      <button
        type="button"
        disabled={disabled || processing}
        onPointerDown={handlePointerDown}
        onPointerUp={handlePointerUp}
        onPointerLeave={handlePointerUp}
        className={`inline-flex items-center gap-2 rounded-lg border px-3 py-1.5 text-[10px] font-bold uppercase tracking-wide transition ${
          recording
            ? "border-rose-500/50 bg-rose-500/20 text-rose-200 animate-pulse"
            : processing
              ? "border-slate-500/40 bg-slate-800 text-slate-400"
              : "border-violet-500/40 bg-violet-500/10 text-violet-200 hover:bg-violet-500/20"
        }`}
      >
        <span>{recording ? "⏺" : "🎙️"}</span>
        {processing ? t.stop : recording ? t.recording : t.record}
      </button>
      <p className="text-[9px] text-slate-500">{t.hint}</p>
      {error && (
        <p className="text-[9px] text-rose-400">{error}</p>
      )}
    </div>
  );
}
