import { useState, useEffect } from "react";
import {
  crearVisita,
  API_BASE_URL,
  apiFetch,
  scraperCedula,
  qrImageUrl,
  validarCedulaEcuatoriana,
  cancelarInvitacion,
} from "../api";

interface ResidentPortalProps {
  user: any;
  onLogout: () => void;
}

export default function ResidentPortal({ user, onLogout }: ResidentPortalProps) {
  const [nombreVisitante, setNombreVisitante] = useState("");
  const [cedula, setCedula] = useState("");
  const [correoVisitante, setCorreoVisitante] = useState("");
  const [empresaProveedor, setEmpresaProveedor] = useState("Invitado");
  const [torre, setTorre] = useState(user.torre || "A");
  const [departamento, setDepartamento] = useState(user.departamento || "101");
  const [motivoVisita, setMotivoVisita] = useState("Social");
  const [placa, setPlaca] = useState("");
  const [colorVehiculo, setColorVehiculo] = useState("");
  const [cantidadPersonas, setCantidadPersonas] = useState(1);
  
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [createdVisitaId, setCreatedVisitaId] = useState<string | null>(null);
  const [misInvitaciones, setMisInvitaciones] = useState<any[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  const cargarMisInvitaciones = async () => {
    setLoadingHistory(true);
    try {
      const res = await apiFetch(`${API_BASE_URL}/api/v1/visita/historial`);
      if (res.ok) {
        const data = await res.json();
        // Filtrar por la torre y departamento del residente
        const filtradas = data.filter((v: any) => {
          const det = v.detalle || {};
          if (det.residente_id && user?.id) {
            return det.residente_id === user.id;
          }
          return (
            v.torre?.toLowerCase() === torre.toLowerCase() &&
            v.departamento?.toLowerCase() === departamento.toLowerCase()
          );
        });
        setMisInvitaciones(filtradas);
      }
    } catch (err) {
      console.error("Error al cargar invitaciones:", err);
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    cargarMisInvitaciones();
  }, [torre, departamento]);

  const consultarCedulaInvitado = async () => {
    const ced = cedula.trim();
    if (ced.length < 10) return;
    if (!validarCedulaEcuatoriana(ced)) {
      setError("Cédula ecuatoriana inválida (revise el dígito verificador)");
      return;
    }
    setError(null);
    try {
      const data = await scraperCedula(ced);
      if (data?.visitor_name) {
        setNombreVisitante(data.visitor_name);
      }
    } catch {
      /* nombre manual si falla SRI */
    }
  };

  const handleCrearInvitacion = async (e: React.FormEvent) => {
    e.preventDefault();
    const ced = cedula.trim();
    if (!ced || ced.length < 10) {
      setError("La cédula del visitante es obligatoria (10 dígitos).");
      return;
    }
    if (!validarCedulaEcuatoriana(ced)) {
      setError("Cédula ecuatoriana inválida.");
      return;
    }
    if (!nombreVisitante || !correoVisitante) {
      setError("Complete nombre y correo del visitante (*)");
      return;
    }

    setLoading(true);
    setError(null);
    setSuccessMsg(null);
    setCreatedVisitaId(null);

    try {
      const payload = {
        cedula: ced,
        empresa_proveedor: empresaProveedor || "Invitado",
        nombre_visitante: nombreVisitante,
        torre,
        departamento,
        placa: placa || undefined,
        motivo_visita: motivoVisita,
        color_vehiculo: colorVehiculo || undefined,
        cantidad_personas: cantidadPersonas,
        tipo_visitante: "Invitado",
        estado: "esperado",
        correo_visitante: correoVisitante,
        residente_id: user?.id,
        residente_nombre: user?.nombre_completo,
        residente_email: user?.email,
      };

      const res = await crearVisita(payload);
      const visitaId = res.risk_card?.visita_id;
      if (visitaId) {
        setCreatedVisitaId(visitaId);
        setSuccessMsg("¡Invitación creada con éxito! El visitante recibirá un correo electrónico con su código QR de acceso.");
        setNombreVisitante("");
        setCedula("");
        setCorreoVisitante("");
        setPlaca("");
        setColorVehiculo("");
        setCantidadPersonas(1);
        cargarMisInvitaciones();
      } else {
        throw new Error("No se pudo obtener el ID de la visita creada.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al crear la invitación");
    } finally {
      setLoading(false);
    }
  };

  const getStatusBadgeClass = (estado: string) => {
    switch (estado) {
      case "esperado":
        return "border-sky-500/50 bg-sky-500/10 text-sky-400";
      case "dentro":
        return "border-emerald-500/50 bg-emerald-500/10 text-emerald-400";
      case "salido":
        return "border-white/10 bg-white/5 text-slate-400";
      case "expirado":
      case "cancelado":
        return "border-rose-500/30 bg-rose-500/10 text-rose-400";
      default:
        return "border-slate-500/50 bg-slate-500/10 text-slate-400";
    }
  };

  const getStatusLabel = (estado: string) => {
    switch (estado) {
      case "esperado": return "Esperado (QR Enviado)";
      case "dentro": return "Dentro del Edificio";
      case "salido": return "Salida Registrada";
      case "expirado": return "Expirada";
      case "cancelado": return "Cancelada";
      default: return estado;
    }
  };

  const handleCancelarInvitacion = async (visitaId: string) => {
    if (!confirm("¿Cancelar esta invitación?")) return;
    try {
      await cancelarInvitacion(visitaId);
      cargarMisInvitaciones();
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cancelar");
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col">
      <header className="border-b border-white/10 bg-slate-900/50 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="bg-sky-500/10 border border-sky-500/30 p-2 rounded-xl">
              <span className="text-xl">🏢</span>
            </div>
            <div>
              <p className="text-xs uppercase tracking-widest text-sky-400 font-semibold">Portal de Residentes</p>
              <h1 className="text-lg font-bold text-white">Torres Bellini · VigilOS</h1>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-semibold text-white">{user.nombre_completo}</p>
              <p className="text-xs text-slate-400">Torre {torre} · Depto {departamento}</p>
            </div>
            <button
              onClick={onLogout}
              className="rounded-xl border border-white/10 px-3.5 py-2 text-xs font-bold bg-slate-950 text-slate-300 hover:bg-white/5 hover:text-white transition-all"
            >
              Cerrar Sesión
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-6xl mx-auto w-full p-4 lg:p-6 grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Formulario de Nueva Invitación */}
        <section className="lg:col-span-7 bg-slate-900 border border-white/10 rounded-2xl p-6 flex flex-col gap-6 shadow-xl relative overflow-hidden">
          <div className="absolute top-0 right-0 w-32 h-32 bg-sky-500/5 rounded-full blur-3xl -z-10"></div>
          <div>
            <h2 className="text-xl font-bold text-white flex items-center gap-2">
              <span className="text-sky-400">✉️</span> Enviar Pase de Invitación
            </h2>
            <p className="text-xs text-slate-400 mt-1">
              Completa los datos del visitante para enviarle automáticamente un código QR a su correo y pre-registrarlo en la garita.
            </p>
          </div>

          <form onSubmit={handleCrearInvitacion} className="space-y-4">
            {error && (
              <div className="text-xs p-3.5 rounded-xl border bg-rose-500/10 border-rose-500/30 text-rose-400">
                {error}
              </div>
            )}

            {successMsg && createdVisitaId && (
              <div className="text-xs p-4 rounded-xl border bg-emerald-500/10 border-emerald-500/30 text-emerald-400 flex flex-col items-center gap-3">
                <span className="text-center font-semibold">{successMsg}</span>
                <div className="bg-white p-3 rounded-xl border border-emerald-500/20 flex flex-col items-center">
                  <img
                    src={qrImageUrl(createdVisitaId)}
                    alt="Acceso QR"
                    className="w-36 h-36"
                  />
                  <span className="text-[10px] text-slate-500 mt-1 font-mono">{createdVisitaId}</span>
                </div>
                <p className="text-[10px] text-slate-400 text-center">
                  Puedes copiar o hacer una captura de pantalla de este código QR para enviárselo directamente por WhatsApp.
                </p>
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Nombre Completo del Invitado *</label>
                <input
                  type="text"
                  required
                  value={nombreVisitante}
                  onChange={(e) => setNombreVisitante(e.target.value)}
                  placeholder="Ej. Juan Pérez"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Correo Electrónico *</label>
                <input
                  type="email"
                  required
                  value={correoVisitante}
                  onChange={(e) => setCorreoVisitante(e.target.value)}
                  placeholder="juan.perez@example.com"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Cédula del visitante *</label>
                <input
                  type="text"
                  required
                  value={cedula}
                  onChange={(e) => setCedula(e.target.value.replace(/\D/g, "").slice(0, 13))}
                  onBlur={consultarCedulaInvitado}
                  placeholder="Ej. 0999999999"
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-300 mb-1">Tipo de Visita</label>
                <select
                  value={motivoVisita}
                  onChange={(e) => setMotivoVisita(e.target.value)}
                  className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                >
                  <option value="Social">Social / Familiar</option>
                  <option value="Servicio Técnico">Servicio Técnico</option>
                  <option value="Entrega / Delivery">Entrega / Delivery</option>
                  <option value="Mudanza">Mudanza</option>
                  <option value="Otro">Otro</option>
                </select>
              </div>
            </div>

            <div className="border-t border-white/5 pt-4">
              <h3 className="text-sm font-bold text-white mb-3">Detalle del Vehículo (Si aplica)</h3>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Placa del Carro</label>
                  <input
                    type="text"
                    value={placa}
                    onChange={(e) => setPlaca(e.target.value.toUpperCase())}
                    placeholder="Ej. GBA-1234"
                    className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Color del Vehículo</label>
                  <input
                    type="text"
                    value={colorVehiculo}
                    onChange={(e) => setColorVehiculo(e.target.value)}
                    placeholder="Ej. Gris"
                    className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Cant. Acompañantes</label>
                  <input
                    type="number"
                    min="1"
                    max="10"
                    value={cantidadPersonas}
                    onChange={(e) => setCantidadPersonas(parseInt(e.target.value) || 1)}
                    className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2.5 text-sm outline-none focus:border-sky-500 text-white"
                  />
                </div>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-sky-600 py-3.5 text-sm font-bold hover:bg-sky-500 disabled:opacity-50 transition-colors shadow-lg shadow-sky-600/10 flex items-center justify-center gap-2"
            >
              {loading ? (
                <>
                  <span className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin"></span>
                  Generando invitación...
                </>
              ) : (
                "Generar y Enviar Pase QR"
              )}
            </button>
          </form>
        </section>

        {/* Listado de mis Invitaciones Activas */}
        <section className="lg:col-span-5 bg-slate-900 border border-white/10 rounded-2xl p-6 flex flex-col gap-4 shadow-xl">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold text-white flex items-center gap-2">
              <span className="text-sky-400">📋</span> Mis Invitaciones
            </h2>
            <button
              onClick={cargarMisInvitaciones}
              className="text-xs text-sky-400 hover:underline"
            >
              Recargar
            </button>
          </div>

          <div className="flex-1 overflow-y-auto max-h-[500px] space-y-3 pr-1">
            {loadingHistory ? (
              <p className="text-center text-sm text-slate-400 py-10 animate-pulse">Cargando historial...</p>
            ) : misInvitaciones.length === 0 ? (
              <div className="text-center py-12 border border-dashed border-white/10 rounded-xl bg-slate-950/45">
                <span className="text-3xl block mb-2">📭</span>
                <p className="text-sm text-slate-400">No tienes invitaciones pre-registradas.</p>
              </div>
            ) : (
              misInvitaciones.map((inv: any) => (
                <div key={inv.id} className="bg-slate-950/70 border border-white/5 rounded-xl p-4 space-y-3 hover:border-white/15 transition-all">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <h4 className="text-sm font-bold text-white">{inv.visitor_name}</h4>
                      <p className="text-[11px] text-slate-400 font-mono">{inv.cedula || "Sin cédula registrada"}</p>
                    </div>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold ${getStatusBadgeClass(inv.estado)}`}>
                      {getStatusLabel(inv.estado)}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-2 text-xs text-slate-300 bg-white/5 rounded-lg p-2.5">
                    <div>
                      <span className="text-slate-500 block text-[10px]">Tipo/Motivo:</span>
                      <strong>{inv.motivo_visita || "Social"}</strong>
                    </div>
                    <div>
                      <span className="text-slate-500 block text-[10px]">Vehículo/Placa:</span>
                      <strong>{inv.placa ? `${inv.placa} (${inv.color_vehiculo || 'S/C'})` : "Peatonal"}</strong>
                    </div>
                  </div>

                  {inv.estado === "esperado" && (
                    <div className="flex items-center gap-3 border-t border-white/5 pt-2">
                      <button
                        type="button"
                        onClick={() => {
                          setCreatedVisitaId(inv.id);
                          setSuccessMsg("Código QR recuperado:");
                        }}
                        className="text-[11px] text-sky-400 hover:text-sky-300 font-semibold"
                      >
                        Ver código QR
                      </button>
                      <button
                        type="button"
                        onClick={() => void handleCancelarInvitacion(inv.id)}
                        className="text-[11px] text-rose-400 hover:text-rose-300 font-semibold"
                      >
                        Cancelar invitación
                      </button>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </section>
      </main>
    </div>
  );
}
