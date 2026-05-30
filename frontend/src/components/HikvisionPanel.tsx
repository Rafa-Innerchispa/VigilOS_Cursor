import { useCallback, useEffect, useState } from "react";
import {
  BRIDGE_URL,
  fetchBridgeHealth,
  fetchHikSnapshots,
  snapImageSrc,
  type BridgeHealth,
  type HikSnapshots,
} from "../lib/hikvisionBridge";

type Props = {
  pollMs?: number;
  compact?: boolean;
  /** Solo cámara LPR (garita / placa, p. ej. 192.168.1.10) */
  lprOnly?: boolean;
  /** Botón para usar la última captura LPR en el formulario de garita */
  onCaptureLpr?: (dataUrl: string) => void;
};

export default function HikvisionPanel({
  pollMs = 5000,
  compact = false,
  lprOnly = false,
  onCaptureLpr,
}: Props) {
  const [snaps, setSnaps] = useState<HikSnapshots | null>(null);
  const [health, setHealth] = useState<BridgeHealth | null>(null);
  const [loading, setLoading] = useState(false);
  const [bridgeOk, setBridgeOk] = useState<boolean | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    const h = await fetchBridgeHealth();
    setHealth(h);
    setBridgeOk(!!h?.status);
    const { data, error } = await fetchHikSnapshots();
    setSnaps(data);
    setFetchError(error ?? null);
    setLoading(false);
  }, []);

  useEffect(() => {
    void refresh();
    const id = setInterval(() => void refresh(), pollMs);
    return () => clearInterval(id);
  }, [refresh, pollMs]);

  const camIp = health?.config?.hik_cam_ip ?? "—";
  const doorIp = health?.config?.hik_door_ip ?? "—";

  const renderCam = (
    label: string,
    snap: HikSnapshots["lpr"],
    ip: string,
  ) => {
    const src = snapImageSrc(snap);
    const mock = snap?.mock === true;
    return (
      <div className="space-y-1.5">
        <div className="flex justify-between items-center text-[10px] text-slate-400">
          <span>{label}</span>
          <span className="text-[9px] font-mono bg-slate-950 px-1 py-0.5 rounded">{ip}</span>
        </div>
        <div className="relative aspect-video rounded-xl overflow-hidden border border-white/10 bg-black">
          {src ? (
            <img src={src} alt={label} className="w-full h-full object-cover" />
          ) : (
            <div className="absolute inset-0 flex flex-col items-center justify-center text-[10px] text-slate-500 p-2 text-center">
              <p>Sin imagen</p>
              <p className="text-[9px] text-slate-600 mt-1">Bridge: {BRIDGE_URL}</p>
            </div>
          )}
          {mock && src && (
            <span className="absolute top-1 right-1 text-[8px] bg-amber-600/90 text-white px-1.5 py-0.5 rounded font-bold">
              SIN SEÑAL
            </span>
          )}
          {!mock && src && (
            <span className="absolute top-1 right-1 text-[8px] bg-emerald-600/90 text-white px-1.5 py-0.5 rounded font-bold">
              EN VIVO
            </span>
          )}
        </div>
      </div>
    );
  };

  return (
    <div
      className={`rounded-2xl border border-white/10 bg-slate-900 ${compact ? "p-3 space-y-2" : "p-5 space-y-4"}`}
    >
      <div className="flex items-center justify-between border-b border-white/5 pb-2">
        <h2 className="text-xs font-bold uppercase tracking-wider text-sky-400">
          Cámaras Hikvision
        </h2>
        <button
          type="button"
          onClick={() => void refresh()}
          disabled={loading}
          className="text-[10px] text-sky-400 border border-sky-400/20 bg-sky-400/5 px-2 py-1 rounded hover:bg-sky-400/10"
        >
          {loading ? "…" : "↻"}
        </button>
      </div>
      <p className="text-[9px] text-slate-500">
        Bridge {bridgeOk ? "conectado" : "offline"} · {BRIDGE_URL}
        {bridgeOk === false && " — ejecute iniciar_vigilos_cursor.bat o scripts\\run_bridge_cursor.bat"}
      </p>
      {fetchError && (
        <p className="text-[9px] text-amber-400/90 bg-amber-500/10 border border-amber-500/20 rounded-lg px-2 py-1.5">
          Snapshots: {fetchError}
        </p>
      )}
      {bridgeOk && snaps?.lpr?.mock && snaps?.puerta?.mock && (
        <p className="text-[9px] text-amber-300/90">
          Bridge activo pero sin video Hikvision — revise HIK_CAM_IP, HIK_DOOR_IP, HIK_USER y HIK_PASS en .env
        </p>
      )}
      <div className={compact ? "space-y-2" : "space-y-4"}>
        {renderCam(
          lprOnly ? "Placa · LPR (192.168.1.10)" : "Garita LPR",
          snaps?.lpr,
          camIp,
        )}
        {!lprOnly && renderCam("Lobby / Puerta", snaps?.puerta, doorIp)}
      </div>
      {onCaptureLpr && (
        <button
          type="button"
          disabled={!snapImageSrc(snaps?.lpr)}
          onClick={() => {
            const src = snapImageSrc(snaps?.lpr);
            if (src) onCaptureLpr(src);
          }}
          className="w-full rounded-xl bg-teal-600 hover:bg-teal-500 disabled:opacity-40 py-2.5 text-xs font-bold text-white"
        >
          Registrar foto de placa desde cámara Hikvision
        </button>
      )}
    </div>
  );
}
