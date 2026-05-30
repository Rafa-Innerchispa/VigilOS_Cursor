import { API_BASE_URL } from "../api";

export const BRIDGE_URL =
  import.meta.env.VITE_BRIDGE_URL ?? "http://localhost:8081";

export type HikSnap = {
  fuente?: string;
  ip?: string;
  base64?: string;
  mock?: boolean;
  error?: string;
};

export type HikSnapshots = {
  lpr?: HikSnap;
  puerta?: HikSnap;
};

export type BridgeHealth = {
  status?: string;
  config?: { hik_cam_ip?: string; hik_door_ip?: string };
};

export async function fetchBridgeHealth(): Promise<BridgeHealth | null> {
  try {
    const r = await fetch(`${BRIDGE_URL}/health`, { signal: AbortSignal.timeout(4000) });
    if (!r.ok) return null;
    return (await r.json()) as BridgeHealth;
  } catch {
    return null;
  }
}

export type HikFetchResult = {
  data: HikSnapshots | null;
  error?: string;
  via?: "backend" | "bridge";
};

export async function fetchHikSnapshots(): Promise<HikFetchResult> {
  try {
    const r = await fetch(`${API_BASE_URL}/api/v1/hardware/snapshots`, {
      signal: AbortSignal.timeout(12000),
    });
    if (r.ok) {
      return { data: (await r.json()) as HikSnapshots, via: "backend" };
    }
    const detail = await r.text();
    return {
      data: null,
      via: "backend",
      error: detail.slice(0, 200) || `HTTP ${r.status}`,
    };
  } catch (e) {
    const msg = e instanceof Error ? e.message : "backend no responde";
    try {
      const r = await fetch(`${BRIDGE_URL}/snapshots`, {
        signal: AbortSignal.timeout(8000),
      });
      if (r.ok) {
        return { data: (await r.json()) as HikSnapshots, via: "bridge" };
      }
      return { data: null, via: "bridge", error: `Bridge HTTP ${r.status}` };
    } catch {
      return { data: null, error: `${msg}; bridge en ${BRIDGE_URL} offline` };
    }
  }
}

export function snapImageSrc(snap?: HikSnap): string | null {
  if (!snap?.base64) return null;
  return `data:image/jpeg;base64,${snap.base64}`;
}
