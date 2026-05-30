export type IntelligenceGatewayMode = "aiml" | "direct";

const STORAGE_KEY = "vigil_intel_gateway";

export function loadIntelligenceGateway(): IntelligenceGatewayMode {
  const v = localStorage.getItem(STORAGE_KEY);
  return v === "direct" ? "direct" : "aiml";
}

export function saveIntelligenceGateway(mode: IntelligenceGatewayMode): void {
  localStorage.setItem(STORAGE_KEY, mode);
}

export function intelligenceGatewayHeader(): Record<string, string> {
  return { "X-Vigil-Inteligencia": loadIntelligenceGateway() };
}

export function gatewayDisplayLabel(mode: IntelligenceGatewayMode): string {
  return mode === "aiml" ? "AI/ML API (api.aimlapi.com)" : "APIs directas (Google/OpenAI)";
}

export function gatewayBadgeFromResponse(gateway?: string | null): IntelligenceGatewayMode {
  return gateway === "direct" ? "direct" : "aiml";
}
