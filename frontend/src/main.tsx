import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";
import { checkHealth, crearVisita } from "./api";

// Integración con el Agentic Web (Google I/O 2026): Registro de herramientas WebMCP
if ("modelContext" in navigator) {
  const modelContext = (navigator as any).modelContext;

  // Registrar herramienta para verificar la salud del sistema
  modelContext.registerTool({
    name: "checkVigilOSHealth",
    description: "Verifica el estado de salud del backend y servicios de VigilOS",
    inputSchema: {
      type: "object",
      properties: {},
    },
    execute: async () => {
      try {
        const { ok, data } = await checkHealth();
        return {
          content: [
            {
              type: "text",
              text: JSON.stringify({
                status: ok ? "online" : "offline",
                details: data || "No hay detalles",
              }),
            },
          ],
        };
      } catch (err: any) {
        return {
          content: [{ type: "text", text: `Error: ${err.message}` }],
        };
      }
    },
  });

  // Registrar herramienta para crear una visita
  modelContext.registerTool({
    name: "createVigilOSVisit",
    description: "Registra y evalúa el riesgo de una nueva visita en VigilOS",
    inputSchema: {
      type: "object",
      properties: {
        empresa_proveedor: {
          type: "string",
          description: "Nombre de la empresa o proveedor",
        },
        nombre_visitante: {
          type: "string",
          description: "Nombre completo del visitante (opcional)",
        },
        cedula: {
          type: "string",
          description: "Número de cédula/ID (opcional)",
        },
        torre: {
          type: "string",
          description: "Torre de destino (opcional)",
        },
        departamento: {
          type: "string",
          description: "Departamento de destino (opcional)",
        },
        placa: {
          type: "string",
          description: "Placa del vehículo (opcional)",
        },
        motivo_visita: {
          type: "string",
          description: "Motivo de la visita (opcional)",
        },
      },
      required: ["empresa_proveedor"],
    },
    execute: async (args: any) => {
      try {
        const result = await crearVisita(args);
        return {
          content: [{ type: "text", text: JSON.stringify(result) }],
        };
      } catch (err: any) {
        return {
          content: [{ type: "text", text: `Error: ${err.message}` }],
        };
      }
    },
  });
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
