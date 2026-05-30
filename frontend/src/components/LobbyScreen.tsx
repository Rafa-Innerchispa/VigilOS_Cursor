import { FormEvent, useRef, useState, useEffect } from "react";
import Webcam from "react-webcam";
import {
  API_BASE_URL,
  analizarVisionCompleto,
  AnalisisVisionResponse,
  apiFetch,
  crearVisita,
  decisionBadgeClass,
  getHistorialVisitante,
  getVisitasActivas,
  waitForBackendReady,
  guardarVisitaLocal,
  NuevaVisitaResponse,
  scraperCedula,
  scraperPlaca,
  registrarSalida,
  validarCedulaEcuatoriana,
  getVisitaPorId,
  confirmarIngresoGarita,
  getTriggerWareEstado,
  validarPlacaEcuatoriana,
  getHistorialVehicular,
  verificarPlacaSalida,
  registrarSalidaVehicular,
  buscarInvitacionPorCedula,
  pollTriggerWare,
  probarTriggerWare,
} from "../api";
import { formatFechaGuayaquil } from "../lib/vigilShared";
import { useWebcams } from "../lib/useWebcams";
import { BRIDGE_URL } from "../lib/hikvisionBridge";
import HikvisionPanel from "./HikvisionPanel";
import IntelligenceBadge from "./IntelligenceBadge";
import IntelligenceModeToggle, {
  GatewayUsedBadge,
  VisionVerificationPanel,
} from "./IntelligenceModeToggle";
import VoiceMotivoInput from "./VoiceMotivoInput";
import { Html5QrcodeScanner } from "html5-qrcode";

interface LobbyScreenProps {
  user: any;
  onBack: () => void;
}

const initialForm = {
  cedula: "",
  nombre_visitante: "",
  empresa_proveedor: "",
  torre: "",
  departamento: "",
  placa: "",
  color_vehiculo: "",
  marca_vehiculo: "",
  motivo_visita: "",
};

const translations = {
  es: {
    title: "Garita Vehicular",
    logout: "Cerrar Sesión",
    registerTab: "Ingreso Vehicular",
    activeTab: "Vehículos Dentro",
    expectedTab: "Llegadas Esperadas",
    docType: "Tipo de Documento",
    docPlaceholder: "Número de documento",
    nationality: "Nacionalidad",
    national: "Nacional",
    foreigner: "Extranjero",
    countryOrigin: "País de Origen",
    plateLabel: "Placa del Vehículo",
    documentLabel: "Cédula Conductor",
    nameLabel: "Nombre Conductor",
    companyLabel: "Empresa / Proveedor",
    colorLabel: "Color del Vehículo",
    brandLabel: "Marca del Vehículo",
    occupantsLabel: "Cantidad de Personas (Total)",
    occupantsDesc: "Ocupantes en el auto (conductor + acompañantes)",
    towerLabel: "Torre Destino",
    deptLabel: "Departamento Destino",
    motiveLabel: "Motivo de visita",
    motivePlaceholder: "Describe el motivo de la visita o usa los accesos rápidos...",
    companionsLabel: "Acompañantes en el Vehículo",
    addCompanion: "Agregar Acompañante",
    faceCam: "📷 Cámara Rostro",
    idCam: "🪪 Cámara Cédula",
    captureFace: "Capturar Rostro",
    captureId: "Capturar Cédula",
    analyzeBtn: "Analizar match facial",
    analyzing: "Analizando...",
    needBothPhotos: "Capture rostro y documento antes de analizar",
    matchOk: "Coincidencia facial OK",
    matchFail: "Posible persona distinta",
    riskAnalysisTitle: "Análisis visual (match cédula ↔ rostro)",
    submitBtn: "Registrar ingreso vehicular",
    submitting: "Evaluando riesgo...",
    activeVehiclesTitle: "Vehículos Actualmente Dentro de la Urbanización",
    noActiveVehicles: "No hay vehículos registrados dentro en este momento.",
    expectedVehiclesTitle: "Ingresos Vehiculares Esperados / Pre-Registros",
    noExpectedVehicles: "No hay ingresos esperados en este momento.",
    markExitBtn: "Registrar Salida (Checkout)",
    offlineBanner: "Modo Offline",
    offlineDesc: "Guardando registros localmente. Sincronización automática activa.",
    pendingSync: "registros pendientes de sincronizar",
    invalidChecksum: "Número de cédula inválido (dígito verificador incorrecto)",
    passbackError: "⚠️ El vehículo o conductor ya se encuentra dentro (Anti-passback)",
    searchPlaceholder: "Buscar por placa, cédula o nombre...",
    sriTitle: "Datos SRI / Registro Civil",
    activeStatus: "DENTRO",
    expectedStatus: "ESPERADO",
    networkSuccess: "Sincronizado correctamente.",
    invalidCompanionChecksum: "Cédula de acompañante inválida",
    colorSelector: "Seleccionar Color",
    motiveHelp: "Haz clic para añadir motivos",
    historyTitle: "🕒 Historial Conductor",
    historyHelp: "Auto-completar haciendo clic en una fila",
    vehicleExitTab: "Salida vehicular",
    vehicleHistoryTab: "Historial vehicular",
    vehicleExitTitle: "Autorizar salida de vehículo",
    selectVehicle: "Seleccione vehículo dentro",
    novedadesLabel: "Novedades observadas",
    novedadesPlaceholder: "Choque leve, objeto sospechoso, ocupantes...",
    personasSalida: "Personas que salen",
    capturePlateExit: "Capturar foto placa",
    verifyPlateExit: "Verificar placa (Gemini)",
    authorizeExit: "Autorizar salida",
    preRegCompanions: "Acompañantes ya validados en lobby (registrar datos)",
    garitaModeHint:
      "Garita: solo placa, color y cantidad de ocupantes. Cédula, fotos y riesgo se validan en lobby.",
    partialExitOk: "Salida parcial registrada",
    plateInvalid: "Placa inválida (ej. ABC1234)",
    pedestrianNote: "Sin placa = solo lobby peatonal (no aparece aquí).",
  },
  en: {
    title: "Gate Control",
    logout: "Log Out",
    registerTab: "Vehicle Entry",
    activeTab: "Vehicles Inside",
    expectedTab: "Expected Arrivals",
    docType: "Document Type",
    docPlaceholder: "Document number",
    nationality: "Nationality",
    national: "National",
    foreigner: "Foreigner",
    countryOrigin: "Country of Origin",
    plateLabel: "Vehicle Plate",
    documentLabel: "Driver ID",
    nameLabel: "Driver Name",
    companyLabel: "Company / Provider",
    colorLabel: "Vehicle Color",
    brandLabel: "Vehicle Brand",
    occupantsLabel: "Number of People (Total)",
    occupantsDesc: "Occupants in the car (driver + companions)",
    towerLabel: "Destination Tower",
    deptLabel: "Destination Department",
    motiveLabel: "Reason for visit",
    motivePlaceholder: "Describe the reason for the visit or use quick links...",
    companionsLabel: "Companions in the Vehicle",
    addCompanion: "Add Companion",
    faceCam: "📷 Face Camera",
    idCam: "🪪 ID Camera",
    captureFace: "Capture Face",
    captureId: "Capture ID",
    analyzeBtn: "Analyze facial match",
    analyzing: "Analyzing...",
    needBothPhotos: "Capture face and ID document before analyzing",
    matchOk: "Facial match OK",
    matchFail: "Possible different person",
    riskAnalysisTitle: "Visual analysis (ID ↔ face match)",
    submitBtn: "Register vehicle entry",
    submitting: "Evaluating risk...",
    activeVehiclesTitle: "Vehicles Currently Inside the Complex",
    noActiveVehicles: "No vehicles inside at the moment.",
    expectedVehiclesTitle: "Expected Vehicle Arrivals / Pre-registrations",
    noExpectedVehicles: "No expected arrivals at the moment.",
    markExitBtn: "Register Checkout",
    offlineBanner: "Offline Mode",
    offlineDesc: "Saving records locally. Auto-sync is active.",
    pendingSync: "records pending sync",
    invalidChecksum: "Invalid ID number (incorrect verification digit)",
    passbackError: "⚠️ Driver or vehicle is already inside (Anti-passback)",
    searchPlaceholder: "Search by plate, ID or name...",
    sriTitle: "SRI / Civil Registry Data",
    activeStatus: "INSIDE",
    expectedStatus: "EXPECTED",
    networkSuccess: "Synchronized successfully.",
    invalidCompanionChecksum: "Invalid companion ID number",
    colorSelector: "Select Color",
    motiveHelp: "Click to append reasons",
    historyTitle: "🕒 Driver History",
    historyHelp: "Auto-fill by clicking on a row",
    vehicleExitTab: "Vehicle exit",
    vehicleHistoryTab: "Vehicle history",
    vehicleExitTitle: "Authorize vehicle exit",
    selectVehicle: "Select vehicle inside",
    novedadesLabel: "Observed issues",
    novedadesPlaceholder: "Minor crash, suspicious item, occupants...",
    personasSalida: "People exiting",
    capturePlateExit: "Capture plate photo",
    verifyPlateExit: "Verify plate (Gemini)",
    authorizeExit: "Authorize exit",
    plateInvalid: "Invalid plate (e.g. ABC1234)",
    pedestrianNote: "No plate = lobby only (not listed here).",
  }
};

const coloresVehiculoOpts = [
  { label: "Blanco", class: "bg-white text-black border-slate-300" },
  { label: "Negro", class: "bg-black text-white border-white/20" },
  { label: "Gris", class: "bg-slate-500 text-white border-slate-400" },
  { label: "Rojo", class: "bg-rose-600 text-white border-rose-500" },
  { label: "Azul", class: "bg-blue-600 text-white border-blue-500" },
  { label: "Plateado", class: "bg-zinc-300 text-black border-zinc-400" },
  { label: "Otro", class: "bg-slate-900 text-slate-300 border-white/10" },
];

const motivosPredefinidos = [
  "Entrega / Courier",
  "Visita Social",
  "Mantenimiento Técnico",
  "Huésped Airbnb",
  "Mudanza / Carga",
];

const tipoVisitantesOpts = [
  { label: "Visitante", val: "Visitante" },
  { label: "Proveedor", val: "Proveedor" },
  { label: "Airbnb", val: "Airbnb" },
  { label: "Empleado", val: "Empleado de Servicio" },
  { label: "Residente", val: "Residente" },
];

export default function LobbyScreen({ user, onBack }: LobbyScreenProps) {
  const webcamRostroRef = useRef<Webcam>(null);
  const webcamCedulaRef = useRef<Webcam>(null);
  const webcamPlacaSalidaRef = useRef<Webcam>(null);
  const esGaritaVehicular = String(user?.rol || "").includes("garita");
  const esGaritaSalida = String(user?.rol || "").includes("salida");
  const esGaritaEntrada = esGaritaVehicular && !esGaritaSalida;

  const [lang, setLang] = useState<"es" | "en">("es");
  const t = translations[lang];

  const [activeScreen, setActiveScreen] = useState<
    "registro" | "activos" | "esperados" | "salida" | "historial_vehicular"
  >(esGaritaSalida ? "salida" : esGaritaEntrada ? "registro" : "registro");

  // Offline states
  const [online, setOnline] = useState<boolean>(navigator.onLine);
  const [pendingSync, setPendingSync] = useState<any[]>([]);

  // Main Form state
  const [form, setForm] = useState(initialForm);
  const [tipoDocumento, setTipoDocumento] = useState<string>("Cedula");
  const [nacionalidad, setNacionalidad] = useState<string>("Nacional");
  const [paisOrigen, setPaisOrigen] = useState<string>("Ecuador");
  const [colorVehiculo, setColorVehiculo] = useState<string>("");

  const [fotoRostro, setFotoRostro] = useState<string | null>(null);
  const [fotoCedula, setFotoCedula] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [analizando, setAnalizando] = useState(false);
  const [buscandoCedula, setBuscandoCedula] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [resultado, setResultado] = useState<NuevaVisitaResponse | null>(null);
  const [visionResult, setVisionResult] = useState<AnalisisVisionResponse | null>(null);

  const {
    devices,
    deviceIdRostro,
    setDeviceIdRostro,
    deviceIdCedula,
    setDeviceIdCedula,
    cameraReady,
    cameraError,
    refreshDevices,
    videoConstraintsRostro,
    videoConstraintsCedula,
    samePhysicalCamera,
    showDualPanels,
  } = useWebcams();

  // History, active vehicles, expected arrivals
  const [historialPrevio, setHistorialPrevio] = useState<any[]>([]);
  const [cargandoHistorial, setCargandoHistorial] = useState(false);
  
  const [activeVehicles, setActiveVehicles] = useState<any[]>([]);
  const [cargandoActivos, setCargandoActivos] = useState(false);
  const [expectedArrivals, setExpectedArrivals] = useState<any[]>([]);
  const [historialVehicular, setHistorialVehicular] = useState<any[]>([]);
  const [vehiculoSalidaSel, setVehiculoSalidaSel] = useState<any | null>(null);
  const [novedadesSalida, setNovedadesSalida] = useState("");
  const [personasSalida, setPersonasSalida] = useState(1);
  const [fotoPlacaSalida, setFotoPlacaSalida] = useState<string | null>(null);
  const [fotoPlacaIngreso, setFotoPlacaIngreso] = useState<string | null>(null);
  const [ingresoOkMsg, setIngresoOkMsg] = useState<string | null>(null);
  const [verificacionSalida, setVerificacionSalida] = useState<any | null>(null);
  const [verificandoSalida, setVerificandoSalida] = useState(false);
  const [cargandoEsperados, setCargandoEsperados] = useState(false);
  
  const [searchQuery, setSearchQuery] = useState("");

  // Companions count
  const [numPersonas, setNumPersonas] = useState<number>(1);
  const [acompanantesList, setAcompanantesList] = useState<any[]>([]);
  const [acompanantesPreRegistrados, setAcompanantesPreRegistrados] =
    useState(false);
  const [twLoading, setTwLoading] = useState(false);
  const [twSyncLoading, setTwSyncLoading] = useState(false);
  const [twResult, setTwResult] = useState<any | null>(null);
  const [twNivel, setTwNivel] = useState("ALTO");
  const [salidaOkMsg, setSalidaOkMsg] = useState<string | null>(null);

  // Hikvision live preview state
  const [invitacionAviso, setInvitacionAviso] = useState<string | null>(null);

  const [tipoVisitante, setTipoVisitante] = useState<string>("Visitante");

  // QR Scanning and Discrepancy Verification States
  const scannerRef = useRef<Html5QrcodeScanner | null>(null);
  const [showScanner, setShowScanner] = useState(false);
  const [buscandoVisita, setBuscandoVisita] = useState(false);
  const [visitaRegistradaOriginal, setVisitaRegistradaOriginal] = useState<any | null>(null);
  const [novedadesText, setNovedadesText] = useState("");
  const [buscandoPlaca, setBuscandoPlaca] = useState(false);
  const [placaAviso, setPlacaAviso] = useState<string | null>(null);

  // Auto discrepancy checker
  useEffect(() => {
    if (visitaRegistradaOriginal) {
      let disc = [];
      if (visitaRegistradaOriginal.placa && form.placa && visitaRegistradaOriginal.placa.toUpperCase() !== form.placa.toUpperCase()) {
        disc.push(`Placa discrepante (Registrada: ${visitaRegistradaOriginal.placa}, Observada: ${form.placa})`);
      }
      if (visitaRegistradaOriginal.color_vehiculo && colorVehiculo && visitaRegistradaOriginal.color_vehiculo.toLowerCase() !== colorVehiculo.toLowerCase()) {
        disc.push(`Color discrepante (Registrado: ${visitaRegistradaOriginal.color_vehiculo}, Observado: ${colorVehiculo})`);
      }
      if (visitaRegistradaOriginal.cantidad_personas && visitaRegistradaOriginal.cantidad_personas !== numPersonas) {
        disc.push(`Ocupantes discrepantes (Registrados: ${visitaRegistradaOriginal.cantidad_personas}, Observados: ${numPersonas})`);
      }
      setNovedadesText(disc.join(". "));
    } else {
      setNovedadesText("");
    }
  }, [visitaRegistradaOriginal, form.placa, colorVehiculo, numPersonas]);

  // Scanner initialization
  useEffect(() => {
    if (showScanner) {
      const timer = setTimeout(() => {
        const scanner = new Html5QrcodeScanner(
          "qr-reader",
          { fps: 10, qrbox: { width: 250, height: 250 } },
          false
        );
        scannerRef.current = scanner;
        scanner.render(
          async (decodedText) => {
            try {
              scanner.clear();
            } catch (err) {
              console.error(err);
            }
            scannerRef.current = null;
            setShowScanner(false);
            await handleQrScanned(decodedText);
          },
          () => {}
        );
      }, 200);
      return () => clearTimeout(timer);
    } else {
      if (scannerRef.current) {
        try {
          scannerRef.current.clear();
        } catch (err) {
          console.error(err);
        }
        scannerRef.current = null;
      }
    }
  }, [showScanner]);

  const aplicarVisitaParaVerificacion = (data: any) => {
    setForm({
      cedula: data.cedula || "",
      nombre_visitante: data.visitor_name || "",
      empresa_proveedor: data.empresa_proveedor || "",
      torre: data.torre || "",
      departamento: data.departamento || "",
      placa: data.placa || "",
      color_vehiculo: data.color_vehiculo || "",
      marca_vehiculo: data.marca_vehiculo || "",
      motivo_visita: data.motivo_visita || "",
    });
    if (data.tipo_visitante) setTipoVisitante(data.tipo_visitante);
    if (data.color_vehiculo) setColorVehiculo(data.color_vehiculo);
    if (data.cantidad_personas) setNumPersonas(data.cantidad_personas);
    setFotoRostro(data.foto_rostro || null);
    setFotoCedula(data.foto_cedula || null);
    setVisitaRegistradaOriginal(data);
    setIngresoOkMsg(null);
    setError(null);
  };

  const cargarVisitaParaVerificacion = async (visitaId: string) => {
    setBuscandoVisita(true);
    setError(null);
    try {
      const data = await getVisitaPorId(visitaId);
      if (data.estado === "dentro") {
        setError("Este pase ya fue usado: el vehículo ya está dentro.");
        return;
      }
      if (data.estado !== "esperado") {
        setError(`Pase en estado «${data.estado}»; no se puede verificar en garita.`);
        return;
      }
      aplicarVisitaParaVerificacion(data);
      setActiveScreen("registro");
    } catch (err) {
      setError(
        "Error al cargar pase: " +
          (err instanceof Error ? err.message : "Código no encontrado"),
      );
    } finally {
      setBuscandoVisita(false);
    }
  };

  const handleQrScanned = async (visitaId: string) => {
    await cargarVisitaParaVerificacion(visitaId);
  };

  const consultarPlacaClick = async () => {
    const plc = form.placa.trim().toUpperCase();
    if (!plc || plc.length < 3) return;
    if (!validarPlacaEcuatoriana(plc)) {
      setError(t.plateInvalid);
      return;
    }
    setBuscandoPlaca(true);
    setError(null);
    setPlacaAviso(null);
    try {
      const data = await scraperPlaca(plc);
      if (data?.valida === false) {
        setError(data.error || t.plateInvalid);
        return;
      }
      if (data?.es_demo || data?.mock) {
        setPlacaAviso(
          data.aviso ||
            "Consulta en modo demostración: no son datos oficiales ANT/SRI en vivo.",
        );
      }
      setForm((prev) => ({
        ...prev,
        placa: data.placa || plc,
        nombre_visitante: data.propietario || prev.nombre_visitante || "",
        marca_vehiculo: data.marca
          ? `${data.marca} ${data.modelo || ""}`.trim()
          : prev.marca_vehiculo,
      }));
      if (data.color) setColorVehiculo(data.color);
    } catch (err) {
      console.error(err);
    } finally {
      setBuscandoPlaca(false);
    }
  };

  const verificarPlacaSalidaClick = async () => {
    if (!vehiculoSalidaSel || !fotoPlacaSalida) {
      setError(lang === "es" ? "Seleccione vehículo y capture la placa" : "Select vehicle and capture plate");
      return;
    }
    setVerificandoSalida(true);
    setError(null);
    try {
      const r = await verificarPlacaSalida({
        foto_placa: fotoPlacaSalida,
        placa_registrada: vehiculoSalidaSel.placa,
        color_registrado: vehiculoSalidaSel.color_vehiculo,
      });
      setVerificacionSalida(r);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    } finally {
      setVerificandoSalida(false);
    }
  };

  const autorizarSalidaVehicular = async () => {
    if (!vehiculoSalidaSel) return;
    setLoading(true);
    setError(null);
    try {
      const resp = await registrarSalidaVehicular({
        visita_id: vehiculoSalidaSel.id,
        novedades: novedadesSalida,
        personas_salida: personasSalida,
        foto_placa_salida: esGaritaVehicular ? undefined : fotoPlacaSalida || undefined,
        color_observado: colorVehiculo || vehiculoSalidaSel.color_vehiculo,
        veredicto_visual: esGaritaVehicular ? undefined : verificacionSalida?.resumen,
      });
      setSalidaOkMsg(
        (resp as { message?: string }).message ||
          (resp as { parcial?: boolean }).parcial
          ? t.partialExitOk
          : "Salida registrada",
      );
      setVehiculoSalidaSel(null);
      setNovedadesSalida("");
      setFotoPlacaSalida(null);
      setVerificacionSalida(null);
      cargarListas();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    } finally {
      setLoading(false);
    }
  };

  const enviarIngresoConNovedades = async (motivoPersonalizado: string, nextEstado: string) => {
    setLoading(true);
    setError(null);
    setResultado(null);

    const payload: any = {
      cedula: form.cedula || undefined,
      nombre_visitante: form.nombre_visitante || undefined,
      empresa_proveedor: form.empresa_proveedor || "Invitado",
      torre: form.torre || undefined,
      departamento: form.departamento || undefined,
      placa: form.placa || undefined,
      color_vehiculo: colorVehiculo || undefined,
      marca_vehiculo: form.marca_vehiculo || undefined,
      motivo_visita: motivoPersonalizado,
      foto_rostro: fotoRostro ?? undefined,
      foto_cedula: fotoCedula ?? undefined,
      tipo_visitante: tipoVisitante,
      cantidad_personas: numPersonas,
      acompanantes: acompanantesList.length > 0 ? JSON.stringify(acompanantesList) : undefined,
      tipo_garita: getGateLabel(user.rol),
      usuario_guardia: user.nombre_completo,
      tipo_documento: tipoDocumento,
      nacionalidad: nacionalidad,
      pais_origen: paisOrigen,
      estado: nextEstado,
    };

    try {
      const response = await crearVisita(payload);
      guardarVisitaLocal(response, {
        nombre: form.nombre_visitante || form.empresa_proveedor,
      });
      setResultado(response);
      resetFormFields();
      setVisitaRegistradaOriginal(null);
      setNovedadesText("");
      cargarListas();
    } catch (err: any) {
      setError(err instanceof Error ? err.message : "Error");
    } finally {
      setLoading(false);
    }
  };

  const handleAprobarVerificacion = async () => {
    if (!visitaRegistradaOriginal?.id) {
      setError("Escanee el QR o seleccione un vehículo en «Llegadas esperadas».");
      return;
    }
    setLoading(true);
    setError(null);
    setIngresoOkMsg(null);
    try {
      const r = await confirmarIngresoGarita(visitaRegistradaOriginal.id, {
        placa_observada: form.placa || visitaRegistradaOriginal.placa,
        color_observado: colorVehiculo || visitaRegistradaOriginal.color_vehiculo,
        cantidad_personas_observada: numPersonas,
        novedades: novedadesText || undefined,
        foto_placa_observada: fotoPlacaIngreso || undefined,
        usuario_guardia: user.nombre_completo,
      });
      setIngresoOkMsg(r.message);
      resetFormFields();
      setVisitaRegistradaOriginal(null);
      setNovedadesText("");
      setFotoPlacaIngreso(null);
      cargarListas();
      setActiveScreen("activos");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error al confirmar ingreso");
    } finally {
      setLoading(false);
    }
  };

  const handleSolicitarAutorizacion = async () => {
    alert(`⚠️ INGRESO EN ESPERA: Se ha enviado una solicitud de autorización de ingreso a la Torre ${form.torre} Depto ${form.departamento} debido a discrepancias. Novedad registrada: "${novedadesText || 'Ninguna'}"`);
    await enviarIngresoConNovedades(form.motivo_visita + ` [RECHAZADO/ESCALADO: ${novedadesText}]`, "esperado");
  };

  const getGateLabel = (rol: string) => {
    if (rol === "guardia_garita_entrada") return "Garita de Entrada Vehicular";
    if (rol === "guardia_garita_salida") return "Garita de Salida Vehicular";
    return "Garita Vehicular";
  };

  useEffect(() => {
    const handleOnline = () => {
      setOnline(true);
      syncPendingVisits();
      cargarListas();
    };
    const handleOffline = () => setOnline(false);

    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);

    const saved = localStorage.getItem("vigilos_pending_sync");
    if (saved) {
      try {
        setPendingSync(JSON.parse(saved));
      } catch {
        // ignore
      }
    }

    void (async () => {
      await waitForBackendReady();
      await cargarListas();
    })();
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  // Sync companions list count (solo si lobby ya validó acompañantes en garita)
  useEffect(() => {
    if (esGaritaVehicular && !acompanantesPreRegistrados) {
      if (acompanantesList.length > 0) setAcompanantesList([]);
      return;
    }
    const numAcomp = Math.max(0, numPersonas - 1);
    if (numAcomp > acompanantesList.length) {
      const diff = numAcomp - acompanantesList.length;
      const extra = Array.from({ length: diff }, () => ({
        nombre: "",
        cedula: "",
        tipo_documento: "Cedula",
        nacionalidad: "Nacional",
        pais_origen: "Ecuador"
      }));
      setAcompanantesList([...acompanantesList, ...extra]);
    } else if (numAcomp < acompanantesList.length) {
      setAcompanantesList(acompanantesList.slice(0, numAcomp));
    }
  }, [numPersonas, acompanantesPreRegistrados, esGaritaVehicular]);

  const ejecutarPruebaTriggerWare = async () => {
    const empresa = form.empresa_proveedor.trim() || "Prueba garita";
    setTwLoading(true);
    setError(null);
    try {
      const data = await probarTriggerWare({
        empresa,
        visitante: form.nombre_visitante || "Vehículo garita",
        nivel: twNivel,
        conector_sugerido: "jira_issues",
        cedula: form.cedula || undefined,
        placa: form.placa || undefined,
      });
      setTwResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error TriggerWare");
      setTwResult({ resumen_ui: "Falló la prueba. Revise TRIGGERWARE_TOKEN en .env y reinicie backend." });
    } finally {
      setTwLoading(false);
    }
  };

  const ejecutarSyncTriggerWare = async () => {
    setTwSyncLoading(true);
    setError(null);
    try {
      const data = await pollTriggerWare();
      setTwResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error sincronizando TriggerWare");
      setTwResult({ resumen_ui: "No se pudo conectar con TriggerWare." });
    } finally {
      setTwSyncLoading(false);
    }
  };

  useEffect(() => {
    if (!esGaritaVehicular) return;
    void getTriggerWareEstado()
      .then((est) =>
        setTwResult({
          resumen_ui: est.triggerware_token_configurado
            ? `TriggerWare listo (trigger «${est.trigger_name}»). Use Probar o Sincronizar.`
            : "Sin TRIGGERWARE_TOKEN en .env: configure el token y reinicie el backend.",
          estado: est,
        }),
      )
      .catch(() => undefined);
  }, [esGaritaVehicular]);

  const cargarInvitacionPorCedula = async (cedulaVal: string) => {
    const ced = cedulaVal.trim();
    if (ced.length < 10) return;
    try {
      const r = await buscarInvitacionPorCedula(ced);
      if (r.encontrada && r.visita) {
        const v = r.visita;
        setForm((prev) => ({
          ...prev,
          cedula: v.cedula || ced,
          nombre_visitante: v.visitor_name || prev.nombre_visitante,
          torre: v.torre || prev.torre,
          departamento: v.departamento || prev.departamento,
          placa: v.placa || prev.placa,
          motivo_visita: v.motivo_visita || prev.motivo_visita,
        }));
        if (v.placa) setTieneVehiculo(true);
        setVisitaRegistradaOriginal(v);
        const inv = v.residente_nombre || v.residente_email || "residente";
        setInvitacionAviso(
          `Invitación vigente — ${inv} · Torre ${v.torre || "?"} Depto ${v.departamento || "?"}`,
        );
      } else {
        setInvitacionAviso(null);
      }
    } catch {
      setInvitacionAviso(null);
    }
  };

  const syncPendingVisits = async () => {
    const saved = localStorage.getItem("vigilos_pending_sync");
    if (!saved) return;
    try {
      const list = JSON.parse(saved);
      if (!Array.isArray(list) || list.length === 0) return;
      const remaining = [];
      for (const item of list) {
        try {
          await crearVisita(item.payload);
        } catch {
          remaining.push(item);
        }
      }
      localStorage.setItem("vigilos_pending_sync", JSON.stringify(remaining));
      setPendingSync(remaining);
      cargarListas();
    } catch (e) {
      console.error(e);
    }
  };

  const cargarListas = async () => {
    setCargandoActivos(true);
    setCargandoEsperados(true);
    try {
      const tienePlaca = (v: any) =>
        Boolean(v.placa && String(v.placa).trim().length >= 3);

      const [dentro, esperados] = await Promise.all([
        getVisitasActivas("dentro"),
        getVisitasActivas("esperado"),
      ]);
      // Mostrar todos los «dentro»; la tabla prioriza vehículos con placa
      setActiveVehicles(Array.isArray(dentro) ? dentro : []);
      setExpectedArrivals(
        (Array.isArray(esperados) ? esperados : []).filter((v: any) =>
          tienePlaca(v),
        ),
      );

      try {
        const histVeh = await getHistorialVehicular();
        setHistorialVehicular(histVeh);
      } catch {
        /* historial vehicular opcional sin internet externo */
      }
    } catch (err) {
      console.error("Error al cargar listas:", err);
    } finally {
      setCargandoActivos(false);
      setCargandoEsperados(false);
    }
  };

  const handleMarcarSalida = async (visitaId: string) => {
    setError(null);
    try {
      await registrarSalida(visitaId);
      cargarListas();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    }
  };

  const fetchHistorial = async (cedulaVal: string) => {
    if (!cedulaVal || cedulaVal.length < 5) return;
    setCargandoHistorial(true);
    try {
      const data = await getHistorialVisitante(cedulaVal);
      setHistorialPrevio(data);
    } catch (err) {
      console.error("Error al obtener historial:", err);
    } finally {
      setCargandoHistorial(false);
    }
  };

  const capturarRostro = () => {
    const shot = webcamRostroRef.current?.getScreenshot();
    if (shot) setFotoRostro(shot);
  };

  const capturarCedula = () => {
    const ref = showDualPanels ? webcamCedulaRef : webcamRostroRef;
    const shot = ref.current?.getScreenshot();
    if (shot) setFotoCedula(shot);
  };

  const analizarCaptura = async () => {
    if (!fotoRostro || !fotoCedula) {
      setError(t.needBothPhotos);
      return;
    }
    setAnalizando(true);
    setError(null);
    setVisionResult(null);
    try {
      const data = await analizarVisionCompleto({
        foto_rostro: fotoRostro,
        foto_cedula: fotoCedula,
        cedula: form.cedula || undefined,
        empresa_proveedor: form.empresa_proveedor,
      });
      setVisionResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error");
    } finally {
      setAnalizando(false);
    }
  };

  const handleRepetirVisita = (h: any) => {
    setForm((prev) => ({
      ...prev,
      torre: h.torre || "",
      departamento: h.departamento || "",
      motivo_visita: h.motivo_visita || "",
      placa: h.placa || prev.placa,
    }));
  };

  const handleCompanionChange = (idx: number, field: string, val: string) => {
    const updated = [...acompanantesList];
    updated[idx][field] = val;
    setAcompanantesList(updated);
  };

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setResultado(null);

    // 1. Verify Driver Checksum
    const isEcuatoriano = tipoDocumento === "Cedula" || (tipoDocumento === "Licencia" && nacionalidad === "Nacional");
    if (!esGaritaVehicular && isEcuatoriano && form.cedula) {
      if (!validarCedulaEcuatoriana(form.cedula)) {
        setError(t.invalidChecksum);
        setLoading(false);
        return;
      }
    }

    // Acompañantes: validación de cédula solo en lobby, no en garita vehicular
    if (!esGaritaVehicular) {
      for (const acomp of acompanantesList) {
        const aEcu =
          acomp.tipo_documento === "Cedula" ||
          (acomp.tipo_documento === "Licencia" && acomp.nacionalidad === "Nacional");
        if (aEcu && acomp.cedula) {
          if (!validarCedulaEcuatoriana(acomp.cedula)) {
            setError(`${t.invalidCompanionChecksum}: ${acomp.nombre || acomp.cedula}`);
            setLoading(false);
            return;
          }
        }
      }
    }

    let snapsPayload = null;
    if (!esGaritaVehicular) {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 2000);
        const snapResp = await fetch(`${BRIDGE_URL}/snapshots`, { signal: controller.signal });
        clearTimeout(timeoutId);
        if (snapResp.ok) {
          snapsPayload = await snapResp.json();
        }
      } catch {
        // fallback silently
      }
    }

    const incluirAcompanantes =
      !esGaritaVehicular ||
      (acompanantesPreRegistrados && acompanantesList.length > 0);

    const payload: any = {
      cedula: form.cedula || undefined,
      nombre_visitante: form.nombre_visitante || undefined,
      empresa_proveedor: form.empresa_proveedor,
      torre: form.torre || undefined,
      departamento: form.departamento || undefined,
      placa: form.placa || undefined,
      color_vehiculo: colorVehiculo || undefined,
      marca_vehiculo: form.marca_vehiculo || undefined,
      motivo_visita: form.motivo_visita || undefined,
      foto_rostro: esGaritaVehicular ? undefined : fotoRostro ?? undefined,
      foto_cedula: esGaritaVehicular ? undefined : fotoCedula ?? undefined,

      tipo_visitante: tipoVisitante,
      cantidad_personas: numPersonas,
      acompanantes:
        incluirAcompanantes && acompanantesList.length > 0
          ? JSON.stringify(acompanantesList)
          : undefined,
      tipo_garita: getGateLabel(user.rol),
      usuario_guardia: user.nombre_completo,
      hardware_snapshots: snapsPayload || undefined,
      tipo_documento: tipoDocumento,
      nacionalidad: nacionalidad,
      pais_origen: paisOrigen,
    };

    // Offline Mode block
    if (!online) {
      const localId = crypto.randomUUID();
      const payloadOffline: any = {
        cedula: form.cedula,
        empresa_proveedor: form.empresa_proveedor,
        score: 0,
        decision: "acceso",
        reporte_guardia: lang === "es" ? "Ingreso registrado en modo Offline (Vehicular)." : "Entry registered in Offline Mode (Vehicular).",
        tipo_visitante: tipoVisitante,
        tipo_garita: getGateLabel(user.rol),
        usuario_guardia: user.nombre_completo,
        acompanantes: payload.acompanantes,
        placa: form.placa,
        color_vehiculo: colorVehiculo,
        risk_card: {
          visita_id: localId,
          timestamp: new Date().toISOString(),
          score_riesgo: 0,
          nivel: "bajo",
          color: "verde",
          decision: "acceso",
          reporte_guardia: lang === "es" ? "Ingreso registrado en modo Offline. Pendiente de sincronización." : "Entry registered in Offline Mode. Pending sync.",
          visitante: {
            cedula_mascarada: form.cedula ? `******${form.cedula.slice(-4)}` : null,
            empresa_proveedor: form.empresa_proveedor,
            torre: form.torre,
            departamento: form.departamento,
            placa: form.placa,
            motivo_visita: form.motivo_visita,
          },
          supervision_humana_requerida: false,
        },
        detalle: {
          sri: { visitor_name: form.nombre_visitante || "Conductor (Offline)", company: form.empresa_proveedor, estado_contribuyente: "OFFLINE" }
        }
      };

      const newQueue = [...pendingSync, { id: localId, payload }];
      localStorage.setItem("vigilos_pending_sync", JSON.stringify(newQueue));
      setPendingSync(newQueue);

      guardarVisitaLocal(payloadOffline, { nombre: form.nombre_visitante || form.empresa_proveedor });
      setResultado(payloadOffline);
      resetFormFields();
      setLoading(false);
      return;
    }

    try {
      const response = await crearVisita(payload);
      guardarVisitaLocal(response, {
        nombre: form.nombre_visitante || form.empresa_proveedor,
      });
      setResultado(response);
      resetFormFields();
      cargarListas();
    } catch (err: any) {
      if (err.message && err.message.includes("ya se encuentra dentro")) {
        setError(t.passbackError);
      } else {
        setError(err instanceof Error ? err.message : "Error");
      }
    } finally {
      setLoading(false);
    }
  };

  const resetFormFields = () => {
    setForm(initialForm);
    setFotoRostro(null);
    setFotoCedula(null);
    setAnalisisSnapshot(null);
    setHistorialPrevio([]);
    setAcompanantesList([]);
    setAcompanantesPreRegistrados(false);
    setTipoVisitante("Visitante");
    setColorVehiculo("");
    setNumPersonas(1);
  };

  const consultarCedulaClick = async () => {
    const ced = form.cedula.trim();
    if (!ced || ced.length < 5) return;
    setBuscandoCedula(true);
    setError(null);
    setInvitacionAviso(null);
    try {
      const data = await scraperCedula(ced);
      setForm((prev) => ({
        ...prev,
        nombre_visitante: prev.nombre_visitante || data.visitor_name || "",
        empresa_proveedor: prev.empresa_proveedor || data.company || "",
      }));
      await fetchHistorial(ced);
      await cargarInvitacionPorCedula(ced);
    } catch {
      await fetchHistorial(ced);
      await cargarInvitacionPorCedula(ced);
    } finally {
      setBuscandoCedula(false);
    }
  };

  const handleDepartamentoChange = (val: string) => {
    const prefix = form.torre === "Bellini I" ? "T1" : form.torre === "Bellini II" ? "T2" : "";
    if (prefix) {
      let digits = val;
      if (val.toUpperCase().startsWith(prefix)) {
        digits = val.slice(prefix.length);
      } else if (val.toUpperCase().startsWith("T")) {
        digits = val.slice(1);
        if (digits.startsWith("1") || digits.startsWith("2")) {
          digits = digits.slice(1);
        }
      }
      digits = digits.replace(/[^\d]/g, "");
      setForm((prev) => ({ ...prev, departamento: prefix + digits }));
    } else {
      let cleaned = val.toUpperCase().replace(/[^A-Z0-9]/g, "");
      if (cleaned.startsWith("T1") || cleaned.startsWith("T2")) {
        const pref = cleaned.slice(0, 2);
        const digits = cleaned.slice(2).replace(/[^\d]/g, "");
        setForm((prev) => ({
          ...prev,
          torre: pref === "T1" ? "Bellini I" : "Bellini II",
          departamento: pref + digits
        }));
      } else {
        setForm((prev) => ({ ...prev, departamento: cleaned }));
      }
    }
  };

  const handleQuickMotive = (motivo: string) => {
    const prev = form.motivo_visita ? form.motivo_visita.trim() : "";
    const updated = prev ? `${prev}, ${motivo}` : motivo;
    setForm({ ...form, motivo_visita: updated });
  };

  const appendMotivoVoz = (texto: string) => {
    const prev = form.motivo_visita ? form.motivo_visita.trim() : "";
    const updated = prev ? `${prev}. ${texto}` : texto;
    setForm({ ...form, motivo_visita: updated });
  };

  const matchesVehiculosSearch = (v: any, q: string) => {
    if (!q) return true;
    const hay = [v.placa, v.cedula, v.visitor_name, v.torre, v.departamento]
      .filter(Boolean)
      .map((s: string) => String(s).toLowerCase());
    return hay.some((s) => s.includes(q));
  };

  const filteredActiveVehicles = activeVehicles.filter((v) =>
    matchesVehiculosSearch(v, searchQuery.trim().toLowerCase()),
  );

  const filteredExpectedArrivals = expectedArrivals.filter((v) =>
    matchesVehiculosSearch(v, searchQuery.trim().toLowerCase()),
  );

  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col">
      {/* Offline Banner */}
      {!online && (
        <div className="bg-rose-600 px-4 py-2 text-center text-xs font-bold flex items-center justify-center gap-2 animate-pulse z-40">
          <span>⚠️ {t.offlineBanner}</span>
          <span>·</span>
          <span>{t.offlineDesc}</span>
          {pendingSync.length > 0 && (
            <span className="bg-black/30 px-2 py-0.5 rounded text-[10px]">
              {pendingSync.length} {t.pendingSync}
            </span>
          )}
        </div>
      )}

      {esGaritaVehicular && (
        <div className="bg-amber-500/15 border-b border-amber-500/30 px-4 py-2 text-center text-xs text-amber-100 max-w-5xl mx-auto w-full space-y-1">
          <p>
            <strong>Garita vehicular:</strong> el QR lo genera recepción/residente en lobby.
            Escanea el pase, valida placa/color/ocupantes y aprueba el ingreso (no registres desde cero).
          </p>
          <p className="text-amber-200/80">{t.garitaModeHint}</p>
        </div>
      )}

      {esGaritaVehicular && (
        <div className="max-w-5xl mx-auto w-full px-4 pt-3">
          <div className="rounded-xl border border-violet-500/30 bg-violet-500/5 p-3 space-y-2">
            <p className="text-[10px] font-bold text-violet-300 uppercase tracking-wider">
              TriggerWare (prueba desde garita)
            </p>
            <p className="text-[9px] text-slate-500">
              «Probar» inserta alerta en SQLite y hace poll; «Sincronizar» solo poll. Misma API que en lobby.
            </p>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={twNivel}
                onChange={(e) => setTwNivel(e.target.value)}
                className="rounded-lg border border-white/10 bg-slate-950 px-2 py-1.5 text-[10px] text-white"
              >
                <option value="BAJO">Riesgo BAJO</option>
                <option value="MEDIO">Riesgo MEDIO</option>
                <option value="ALTO">Riesgo ALTO</option>
              </select>
              <button
                type="button"
                disabled={twLoading}
                onClick={() => void ejecutarPruebaTriggerWare()}
                className="rounded-lg bg-violet-600 py-2 text-[10px] font-bold text-white hover:bg-violet-500 disabled:opacity-50"
              >
                {twLoading ? "Probando…" : "⚡ Probar"}
              </button>
              <button
                type="button"
                disabled={twSyncLoading}
                onClick={() => void ejecutarSyncTriggerWare()}
                className="col-span-2 rounded-lg bg-indigo-600 py-2 text-[10px] font-bold text-white hover:bg-indigo-500 disabled:opacity-50"
              >
                {twSyncLoading ? "Sync…" : "🔄 Sincronizar TriggerWare"}
              </button>
            </div>
            {twResult?.resumen_ejecutivo && (
              <div className="text-[10px] text-violet-100 leading-snug border border-violet-500/30 rounded-lg p-3 bg-slate-950/60 space-y-2">
                <p className="font-bold text-violet-300">
                  {twResult.resumen_ejecutivo.mensaje_corto}
                </p>
                <ul className="space-y-1.5">
                  {(twResult.resumen_ejecutivo.pasos || []).map((p: any) => (
                    <li key={p.paso} className="flex gap-2">
                      <span>{p.ok ? "✅" : "⚠️"}</span>
                      <span>
                        <strong>{p.titulo}:</strong> {p.detalle}
                      </span>
                    </li>
                  ))}
                </ul>
                {twResult.ultimas_alertas?.length > 0 && (
                  <p className="text-slate-400 border-t border-white/10 pt-2">
                    Última alerta: {twResult.ultimas_alertas[0].visitante} ·{" "}
                    {twResult.ultimas_alertas[0].nivel_riesgo} · id{" "}
                    <span className="font-mono">{twResult.ultimas_alertas[0].id?.slice(0, 8)}…</span>
                  </p>
                )}
                <p className="text-slate-500">
                  Jira: {twResult.resumen_ejecutivo.donde_ver_jira}
                </p>
              </div>
            )}
            {twResult?.resumen_ui && !twResult?.resumen_ejecutivo && (
              <p className="text-[10px] text-violet-200 leading-snug border border-violet-500/20 rounded-lg p-2 bg-slate-950/50">
                {twResult.resumen_ui}
              </p>
            )}
            <p className="text-[9px] text-slate-500 leading-snug">
              <strong>Probar:</strong> mismo flujo que un visitante de riesgo ALTO en lobby (inserta en{" "}
              <code className="text-violet-300">security_alerts</code> + poll).{" "}
              <strong>Sincronizar:</strong> poll a TriggerWare para ver deltas/workflows (Jira, etc.). Requiere{" "}
              TRIGGERWARE_TOKEN, trigger en el panel y custom connector apuntando al túnel (
              <code className="text-violet-300">/api/v1/triggerware/security-alerts</code>).
            </p>
          </div>
        </div>
      )}

      <header className="border-b border-white/10 px-4 py-4 flex flex-wrap items-center justify-between max-w-5xl w-full mx-auto gap-4">
        <div>
          <p className="text-[10px] uppercase tracking-widest text-sky-400 font-semibold">
            Modo: {getGateLabel(user.rol)} · LPR ACTIVE
          </p>
          <h1 className="text-xl font-bold">{t.title}: {user.nombre_completo}</h1>
        </div>

        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1 bg-slate-900 border border-white/10 rounded-full p-0.5">
            <button
              onClick={() => setLang("es")}
              className={`px-2 py-0.5 rounded-full text-xs font-bold transition-all ${lang === "es" ? "bg-sky-600 text-white" : "text-slate-400"}`}
            >
              ES
            </button>
            <button
              onClick={() => setLang("en")}
              className={`px-2 py-0.5 rounded-full text-xs font-bold transition-all ${lang === "en" ? "bg-sky-600 text-white" : "text-slate-400"}`}
            >
              EN
            </button>
          </div>

          <button
            type="button"
            onClick={onBack}
            className="rounded-lg border border-white/15 px-3 py-1.5 text-xs text-slate-300 hover:bg-white/5 transition-colors"
          >
            {t.logout}
          </button>
        </div>
      </header>

      {/* Tabs */}
      <div className="max-w-5xl w-full mx-auto px-4 mt-4">
        <div className="flex border-b border-white/10">
          {esGaritaEntrada && (
          <button
            onClick={() => setActiveScreen("registro")}
            className={`py-2 px-4 font-bold text-sm border-b-2 transition-all ${activeScreen === "registro" ? "border-sky-500 text-sky-400" : "border-transparent text-slate-400 hover:text-slate-200"}`}
          >
            {t.registerTab}
          </button>
          )}
          <button
            onClick={() => {
              setActiveScreen("activos");
              setSearchQuery("");
              void cargarListas();
            }}
            className={`py-2 px-4 font-bold text-sm border-b-2 transition-all flex items-center gap-2 ${activeScreen === "activos" ? "border-sky-500 text-sky-400" : "border-transparent text-slate-400 hover:text-slate-200"}`}
          >
            <span>{t.activeTab}</span>
            {activeVehicles.length > 0 && (
              <span className="bg-sky-500/25 border border-sky-500/40 text-sky-300 text-[10px] px-1.5 py-0.5 rounded-full font-extrabold">
                {activeVehicles.length}
              </span>
            )}
          </button>
          {esGaritaEntrada && (
          <button
            onClick={() => {
              setActiveScreen("esperados");
              cargarListas();
            }}
            className={`py-2 px-4 font-bold text-sm border-b-2 transition-all flex items-center gap-2 ${activeScreen === "esperados" ? "border-amber-500 text-amber-400" : "border-transparent text-slate-400 hover:text-slate-200"}`}
          >
            <span>{t.expectedTab}</span>
            {expectedArrivals.length > 0 && (
              <span className="bg-amber-500/25 border border-amber-500/40 text-amber-300 text-[10px] px-1.5 py-0.5 rounded-full font-extrabold">
                {expectedArrivals.length}
              </span>
            )}
          </button>
          )}
          {esGaritaVehicular && (
          <button
            onClick={() => {
              setActiveScreen("salida");
              cargarListas();
            }}
            className={`py-2 px-4 font-bold text-sm border-b-2 transition-all ${activeScreen === "salida" ? "border-rose-500 text-rose-400" : "border-transparent text-slate-400 hover:text-slate-200"}`}
          >
            {t.vehicleExitTab}
          </button>
          )}
          {esGaritaVehicular && (
          <button
            onClick={() => {
              setActiveScreen("historial_vehicular");
              cargarListas();
            }}
            className={`py-2 px-4 font-bold text-sm border-b-2 transition-all ${activeScreen === "historial_vehicular" ? "border-teal-500 text-teal-400" : "border-transparent text-slate-400 hover:text-slate-200"}`}
          >
            {t.vehicleHistoryTab}
          </button>
          )}
        </div>
      </div>

      <main className="max-w-5xl w-full mx-auto p-4 space-y-6 flex-1">
        {activeScreen === "registro" ? (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Form */}
            <div className="lg:col-span-2 space-y-6">
              <form onSubmit={handleSubmit} className="space-y-5 rounded-2xl border border-white/10 bg-white/5 p-5">
                {/* Visitor Type */}
                <div>
                  <label className="block text-xs uppercase tracking-wider text-slate-400 mb-2 font-bold">{t.registerTab}</label>
                  <div className="grid grid-cols-3 sm:grid-cols-5 gap-2">
                    {tipoVisitantesOpts.map((opt) => (
                      <button
                        key={opt.val}
                        type="button"
                        onClick={() => setTipoVisitante(opt.val)}
                        className={`py-2 px-1.5 rounded-xl text-[11px] font-bold transition-all border ${
                          tipoVisitante === opt.val
                            ? "bg-sky-600 border-sky-500 text-white shadow-lg"
                            : "bg-slate-900 border-white/10 text-slate-400 hover:bg-slate-800"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* QR Scanner button */}
                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={() => setShowScanner(true)}
                    className="flex-1 py-3 px-4 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg flex items-center justify-center gap-2 border border-indigo-500/25 cursor-pointer transition-all"
                  >
                    <span>📷</span> Escanear Pase QR de Invitado
                  </button>
                </div>

                {ingresoOkMsg && (
                  <p className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">
                    {ingresoOkMsg}
                  </p>
                )}

                {esGaritaVehicular && !visitaRegistradaOriginal && (
                  <>
                    <p className="text-xs text-amber-200 bg-amber-500/10 border border-amber-500/30 rounded-xl px-3 py-2">
                      Escanee el QR del pase, busque por cédula o elija «Verificar ingreso» en Llegadas esperadas. Los datos vienen del lobby; aquí verifica placa con la cámara 192.168.1.10.
                    </p>
                    <div className="rounded-xl border border-indigo-500/30 bg-indigo-950/40 p-3 space-y-2">
                      <p className="text-[10px] font-bold uppercase text-indigo-300 tracking-wider">
                        Buscar visitante / ticket
                      </p>
                      <div className="flex gap-2">
                        <input
                          type="text"
                          value={form.cedula}
                          onChange={(e) =>
                            setForm({ ...form, cedula: e.target.value.replace(/[^\w]/g, "") })
                          }
                          placeholder="Cédula del visitante (10 dígitos)"
                          className="flex-1 rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs text-white outline-none focus:border-indigo-500"
                        />
                        <button
                          type="button"
                          disabled={buscandoCedula || form.cedula.trim().length < 10}
                          onClick={consultarCedulaClick}
                          className="shrink-0 rounded-xl bg-indigo-600 hover:bg-indigo-500 disabled:opacity-40 px-4 py-2 text-xs font-bold text-white"
                        >
                          {buscandoCedula ? "…" : "Buscar ticket"}
                        </button>
                      </div>
                    </div>
                  </>
                )}

                {visitaRegistradaOriginal && (
                  <div className="rounded-2xl border border-sky-500/30 bg-sky-950/30 p-4 space-y-4">
                    <div className="flex justify-between items-start">
                      <div>
                        <h3 className="text-sm font-bold text-sky-300">Pase cargado — verificación visual</h3>
                        <p className="text-[10px] text-slate-400 mt-0.5">
                          {visitaRegistradaOriginal.visitor_name} · {visitaRegistradaOriginal.empresa_proveedor} · Torre {visitaRegistradaOriginal.torre} {visitaRegistradaOriginal.departamento}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setVisitaRegistradaOriginal(null);
                          setFotoPlacaIngreso(null);
                        }}
                        className="text-[10px] text-slate-500 hover:text-white"
                      >
                        Cancelar
                      </button>
                    </div>

                    <div className="grid sm:grid-cols-2 gap-3">
                      {visitaRegistradaOriginal.foto_rostro && (
                        <div>
                          <p className="text-[9px] uppercase text-slate-500 mb-1">Rostro (lobby)</p>
                          <img src={visitaRegistradaOriginal.foto_rostro} alt="Rostro registrado" className="w-full max-h-36 object-cover rounded-lg border border-white/10" />
                        </div>
                      )}
                      {visitaRegistradaOriginal.foto_cedula && (
                        <div>
                          <p className="text-[9px] uppercase text-slate-500 mb-1">Documento (lobby)</p>
                          <img src={visitaRegistradaOriginal.foto_cedula} alt="Cédula registrada" className="w-full max-h-36 object-cover rounded-lg border border-white/10" />
                        </div>
                      )}
                    </div>

                    {(visitaRegistradaOriginal.acompanantes_detalle?.length > 0) && (
                      <div className="space-y-2">
                        <p className="text-[10px] font-bold text-slate-300 uppercase">Acompañantes registrados en lobby</p>
                        <div className="grid gap-2 sm:grid-cols-2">
                          {visitaRegistradaOriginal.acompanantes_detalle.map((ac: any, i: number) => (
                            <div key={i} className="rounded-lg bg-slate-950/60 border border-white/10 p-2 text-[11px]">
                              <p className="font-semibold text-white">{ac.nombre || "Acompañante"}</p>
                              <p className="text-slate-400 font-mono">{ac.cedula || "—"}</p>
                              {(ac.foto_rostro || ac.foto_cedula) && (
                                <div className="grid grid-cols-2 gap-1 mt-1">
                                  {ac.foto_rostro && <img src={ac.foto_rostro} alt="" className="rounded max-h-16 object-cover" />}
                                  {ac.foto_cedula && <img src={ac.foto_cedula} alt="" className="rounded max-h-16 object-cover" />}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {esGaritaVehicular && (
                      <div className="space-y-2">
                        <HikvisionPanel
                          compact
                          lprOnly
                          pollMs={4000}
                          onCaptureLpr={(src) => setFotoPlacaIngreso(src)}
                        />
                        {fotoPlacaIngreso && (
                          <img
                            src={fotoPlacaIngreso}
                            alt="Placa registrada"
                            className="max-h-24 rounded border border-teal-500/30 w-full object-cover"
                          />
                        )}
                        {cameraReady && (
                          <details className="text-[10px] text-slate-500">
                            <summary className="cursor-pointer text-slate-400 hover:text-slate-300">
                              Respaldo: webcam si el bridge Hikvision no responde
                            </summary>
                            <div className="mt-2 rounded-xl border border-white/10 bg-black p-2 space-y-2">
                              <Webcam
                                key={`garita-placa-${deviceIdCedula}`}
                                ref={webcamPlacaSalidaRef}
                                audio={false}
                                screenshotFormat="image/jpeg"
                                videoConstraints={videoConstraintsCedula}
                                className="w-full max-h-32 object-cover rounded-lg"
                              />
                              <button
                                type="button"
                                onClick={() => {
                                  const shot = webcamPlacaSalidaRef.current?.getScreenshot();
                                  if (shot) setFotoPlacaIngreso(shot);
                                }}
                                className="w-full rounded-lg bg-slate-700 py-2 text-xs font-bold text-white"
                              >
                                Capturar placa (webcam)
                              </button>
                            </div>
                          </details>
                        )}
                      </div>
                    )}
                  </div>
                )}

                {/* Driver / Vehicle data — oculto en garita si ya hay pase */}
                {!(esGaritaVehicular && visitaRegistradaOriginal) && (
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-xs text-slate-400 mb-1 font-semibold">
                      {t.plateLabel} *
                    </label>
                    <div className="flex gap-1">
                      <input
                        type="text"
                        value={form.placa}
                        onChange={(e) => setForm({ ...form, placa: e.target.value.toUpperCase() })}
                        placeholder="GYE-1234"
                        required
                        className="flex-1 rounded-xl border border-white/10 bg-slate-900 px-2.5 py-2 text-xs outline-none text-white min-w-0"
                      />
                      <button
                        type="button"
                        onClick={consultarPlacaClick}
                        disabled={buscandoPlaca}
                        className="bg-sky-600 hover:bg-sky-500 px-2.5 rounded-xl text-xs font-bold text-white border border-sky-500 disabled:opacity-50 h-[38px] flex items-center justify-center"
                      >
                        {buscandoPlaca ? "..." : "🔍"}
                      </button>
                    </div>
                    {placaAviso && (
                      <p className="text-[9px] text-amber-300/90 mt-1 leading-snug">
                        {placaAviso}
                      </p>
                    )}
                  </div>

                  {/* Document selector */}
                  <div className="grid grid-cols-3 gap-2">
                    <div className="col-span-1">
                      <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.docType}</label>
                      <select
                        value={tipoDocumento}
                        onChange={(e) => setTipoDocumento(e.target.value)}
                        className="w-full rounded-xl border border-white/10 bg-slate-900 px-2 py-2 text-xs outline-none text-white h-[38px]"
                      >
                        <option value="Cedula">Cédula</option>
                        <option value="Pasaporte">Pasaporte</option>
                        <option value="Licencia">Licencia</option>
                      </select>
                    </div>

                    <div className="col-span-2">
                      <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.documentLabel}</label>
                      <div className="flex gap-1">
                        <input
                          type="text"
                          value={form.cedula}
                          onChange={(e) => setForm({ ...form, cedula: e.target.value.replace(/[^\w]/g, "") })}
                          placeholder={t.docPlaceholder}
                          className="flex-1 rounded-xl border border-white/10 bg-slate-900 px-2.5 py-2 text-xs outline-none text-white min-w-0"
                        />
                        <button
                          type="button"
                          onClick={consultarCedulaClick}
                          className="bg-sky-600 hover:bg-sky-500 px-2 rounded-xl text-xs font-bold text-white border border-sky-500"
                        >
                          🔍
                        </button>
                      </div>
                    </div>
                  </div>

                  <Field
                    label={t.nameLabel}
                    value={form.nombre_visitante}
                    onChange={(v) => setForm({ ...form, nombre_visitante: v })}
                    placeholder="Carlos Andrade"
                  />

                  <Field
                    label={t.companyLabel}
                    value={form.empresa_proveedor}
                    onChange={(v) => setForm({ ...form, empresa_proveedor: v })}
                    placeholder="ACME S.A."
                    required
                  />

                  <Field
                    label={t.brandLabel}
                    value={form.marca_vehiculo}
                    onChange={(v) => setForm({ ...form, marca_vehiculo: v })}
                    placeholder="Chevrolet"
                  />

                  {/* Nationality & Country panel */}
                  <div className="grid grid-cols-2 gap-2 bg-slate-900/60 p-3 rounded-xl border border-white/5">
                    <div>
                      <label className="block text-[10px] text-slate-400 mb-0.5">{t.nationality}</label>
                      <select
                        value={nacionalidad}
                        onChange={(e) => {
                          const n = e.target.value;
                          setNacionalidad(n);
                          if (n === "Nacional") setPaisOrigen("Ecuador");
                        }}
                        className="w-full rounded bg-slate-950 border border-white/10 px-2 py-1 text-xs text-white"
                      >
                        <option value="Nacional">{t.national}</option>
                        <option value="Extranjero">{t.foreigner}</option>
                      </select>
                    </div>

                    {nacionalidad === "Extranjero" ? (
                      <div>
                        <label className="block text-[10px] text-slate-400 mb-0.5">{t.countryOrigin}</label>
                        <input
                          type="text"
                          value={paisOrigen}
                          onChange={(e) => setPaisOrigen(e.target.value)}
                          placeholder="Colombia"
                          className="w-full rounded bg-slate-950 border border-white/10 px-2 py-1 text-xs text-white"
                        />
                      </div>
                    ) : (
                      <div className="opacity-40">
                        <label className="block text-[10px] text-slate-400 mb-0.5">{t.countryOrigin}</label>
                        <input
                          type="text"
                          disabled
                          value="Ecuador"
                          className="w-full rounded bg-slate-950 border border-white/10 px-2 py-1 text-xs text-slate-400"
                        />
                      </div>
                    )}
                  </div>
                </div>
                )}

                {esGaritaVehicular && visitaRegistradaOriginal && (
                  <div>
                    <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.plateLabel} (observada)</label>
                    <input
                      type="text"
                      value={form.placa}
                      onChange={(e) => setForm({ ...form, placa: e.target.value.toUpperCase() })}
                      className="w-full rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs text-white font-mono"
                    />
                  </div>
                )}

                {/* Color Selector */}
                <div>
                  <label className="block text-xs uppercase tracking-wider text-slate-400 mb-2 font-bold">{t.colorLabel}</label>
                  <div className="flex flex-wrap gap-2">
                    {coloresVehiculoOpts.map((opt) => (
                      <button
                        key={opt.label}
                        type="button"
                        onClick={() => setColorVehiculo(opt.label)}
                        className={`px-3 py-1.5 rounded-xl text-xs font-bold border flex items-center gap-1.5 transition-all ${opt.class} ${
                          colorVehiculo === opt.label ? "ring-2 ring-sky-500 scale-105" : "opacity-70"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* Occupants count & details */}
                <div className="rounded-xl border border-white/10 bg-slate-900/40 p-4 space-y-4">
                  {esGaritaVehicular && numPersonas > 1 && (
                    <label className="flex items-start gap-2 text-[11px] text-slate-300 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={acompanantesPreRegistrados}
                        onChange={(e) => {
                          setAcompanantesPreRegistrados(e.target.checked);
                          if (!e.target.checked) setAcompanantesList([]);
                        }}
                        className="mt-0.5"
                      />
                      <span>{t.preRegCompanions}</span>
                    </label>
                  )}
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="text-xs font-bold text-slate-200 block">{t.occupantsLabel}</span>
                      <span className="text-[10px] text-slate-400">{t.occupantsDesc}</span>
                    </div>
                    <div className="flex items-center gap-3">
                      <button
                        type="button"
                        disabled={numPersonas <= 1}
                        onClick={() => setNumPersonas(numPersonas - 1)}
                        className="w-8 h-8 rounded-full border border-white/10 bg-slate-950 flex items-center justify-center font-bold text-slate-300 disabled:opacity-30"
                      >
                        -
                      </button>
                      <span className="text-xs font-bold w-4 text-center">{numPersonas}</span>
                      <button
                        type="button"
                        disabled={numPersonas >= 5}
                        onClick={() => setNumPersonas(numPersonas + 1)}
                        className="w-8 h-8 rounded-full border border-white/10 bg-slate-950 flex items-center justify-center font-bold text-slate-300 disabled:opacity-30"
                      >
                        +
                      </button>
                    </div>
                  </div>

                  {acompanantesList.length > 0 &&
                    (!esGaritaVehicular || acompanantesPreRegistrados) && (
                    <div className="space-y-3 border-t border-white/5 pt-3">
                      <p className="text-xs font-bold text-slate-300">{t.companionsLabel}</p>
                      {acompanantesList.map((acomp, idx) => (
                        <div key={idx} className="grid grid-cols-1 sm:grid-cols-2 gap-2 bg-slate-950/40 p-3 rounded-xl border border-white/5">
                          <div className="space-y-2">
                            <div className="grid grid-cols-2 gap-1">
                              <div>
                                <label className="block text-[9px] text-slate-400 mb-0.5">Tipo Doc</label>
                                <select
                                  value={acomp.tipo_documento}
                                  onChange={(e) => handleCompanionChange(idx, "tipo_documento", e.target.value)}
                                  className="w-full rounded bg-slate-900 border border-white/10 px-1 py-0.5 text-[10px] text-white"
                                >
                                  <option value="Cedula">Cédula</option>
                                  <option value="Pasaporte">Pasaporte</option>
                                  <option value="Licencia">Licencia</option>
                                </select>
                              </div>
                              <div>
                                <label className="block text-[9px] text-slate-400 mb-0.5">Nac.</label>
                                <select
                                  value={acomp.nacionalidad}
                                  onChange={(e) => {
                                    const n = e.target.value;
                                    handleCompanionChange(idx, "nacionalidad", n);
                                    if (n === "Nacional") handleCompanionChange(idx, "pais_origen", "Ecuador");
                                  }}
                                  className="w-full rounded bg-slate-900 border border-white/10 px-1 py-0.5 text-[10px] text-white"
                                >
                                  <option value="Nacional font-bold">Nac</option>
                                  <option value="Extranjero font-bold">Ext</option>
                                </select>
                              </div>
                            </div>

                            <div>
                              <label className="block text-[9px] text-slate-400 mb-0.5">Documento</label>
                              <input
                                type="text"
                                required
                                value={acomp.cedula}
                                onChange={(e) => handleCompanionChange(idx, "cedula", e.target.value.replace(/[^\w]/g, ""))}
                                placeholder="0912345678"
                                className="w-full rounded bg-slate-900 border border-white/10 px-2 py-1 text-xs text-white outline-none"
                              />
                            </div>
                          </div>

                          <div className="space-y-2">
                            <div>
                              <label className="block text-[9px] text-slate-400 mb-0.5">Nombre Completo</label>
                              <input
                                type="text"
                                required
                                value={acomp.nombre}
                                onChange={(e) => handleCompanionChange(idx, "nombre", e.target.value)}
                                placeholder="Juan Pérez"
                                className="w-full rounded bg-slate-900 border border-white/10 px-2 py-1 text-xs text-white outline-none"
                              />
                            </div>

                            {acomp.nacionalidad === "Extranjero" && (
                              <div>
                                <label className="block text-[9px] text-slate-400 mb-0.5">País Origen</label>
                                <input
                                  type="text"
                                  value={acomp.pais_origen}
                                  onChange={(e) => handleCompanionChange(idx, "pais_origen", e.target.value)}
                                  placeholder="Ej. Venezuela"
                                  className="w-full rounded bg-slate-900 border border-white/10 px-2 py-1 text-xs text-white outline-none"
                                />
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Torre & Dept */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs text-slate-400 mb-1 font-semibold">{t.towerLabel}</label>
                    <select
                      value={form.torre}
                      onChange={(e) => {
                        const newTorre = e.target.value;
                        const prefix = newTorre === "Bellini I" ? "T1" : newTorre === "Bellini II" ? "T2" : "";
                        const currentDigits = form.departamento.replace(/^(T1|T2)/i, "").replace(/[^\d]/g, "");
                        setForm({
                          ...form,
                          torre: newTorre,
                          departamento: prefix ? (prefix + currentDigits) : currentDigits
                        });
                      }}
                      className="w-full rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white h-[38px]"
                    >
                      <option value="">...</option>
                      <option value="Bellini I">Bellini I</option>
                      <option value="Bellini II">Bellini II</option>
                    </select>
                  </div>
                  <Field
                    label={t.deptLabel}
                    value={form.departamento}
                    onChange={handleDepartamentoChange}
                    placeholder={form.torre === "Bellini I" ? "T1204" : form.torre === "Bellini II" ? "T2302" : "Depto"}
                  />
                </div>

                {/* Motive & Predefined Motives */}
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                    <label className="block text-xs text-slate-400 font-semibold">{t.motiveLabel}</label>
                    <VoiceMotivoInput lang={lang} onText={appendMotivoVoz} disabled={loading} />
                  </div>
                  <textarea
                    value={form.motivo_visita}
                    onChange={(e) => setForm({ ...form, motivo_visita: e.target.value })}
                    rows={2}
                    className="w-full rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
                    placeholder={t.motivePlaceholder}
                  />
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {motivosPredefinidos.map((motivo) => (
                      <button
                        key={motivo}
                        type="button"
                        onClick={() => handleQuickMotive(motivo)}
                        className="text-[10px] bg-slate-900 hover:bg-slate-800 text-slate-400 border border-white/5 rounded-full px-2.5 py-1 transition-colors"
                      >
                        + {motivo}
                      </button>
                    ))}
                  </div>
                </div>

                {/* History list */}
                {cargandoHistorial && (
                  <p className="text-xs text-sky-400 bg-sky-500/10 border border-sky-500/20 rounded-xl px-3 py-2 animate-pulse">
                    Cargando historial...
                  </p>
                )}

                {historialPrevio.length > 0 && (
                  <div className="rounded-xl border border-sky-500/25 bg-sky-950/20 p-4 space-y-3">
                    <div className="flex items-center justify-between border-b border-white/5 pb-2">
                      <div>
                        <h3 className="text-xs font-bold text-sky-300">{lang === "es" ? "🕒 Historial Conductor" : "🕒 Driver History"}</h3>
                        <p className="text-[9px] text-slate-400 mt-0.5">{t.historyHelp}</p>
                      </div>
                    </div>

                    <div className="grid gap-2 sm:grid-cols-3">
                      {historialPrevio.slice(0, 3).map((h, idx) => {
                        const dateStr = new Date(h.timestamp).toLocaleString("es-EC", {
                          day: "2-digit",
                          month: "2-digit",
                          hour: "2-digit",
                          minute: "2-digit"
                        });
                        return (
                          <button
                            key={idx}
                            type="button"
                            onClick={() => handleRepetirVisita(h)}
                            className="text-left rounded-lg bg-slate-900/60 p-2 border border-white/5 space-y-1 text-[10px] hover:border-sky-500 transition-all text-white"
                          >
                            <div className="flex items-center justify-between font-bold">
                              <span>T: {h.torre} · Dept: {h.departamento}</span>
                              <span className={`text-[8px] px-1 rounded uppercase ${h.decision === "acceso" ? "bg-emerald-500/10 text-emerald-400" : "bg-rose-500/10 text-rose-400"}`}>
                                {h.decision}
                              </span>
                            </div>
                            {h.placa && <p className="text-[9px] text-slate-400 font-mono">{h.placa}</p>}
                            <p className="text-slate-400 line-clamp-1">{h.motivo_visita || "S/M"}</p>
                            <div className="text-[8px] text-slate-500 pt-1 border-t border-white/5">{dateStr}</div>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                {!esGaritaVehicular && cameraError && (
                  <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200 space-y-2">
                    <p>No se pudo usar la cámara: {cameraError}</p>
                    <button
                      type="button"
                      onClick={() => refreshDevices()}
                      className="rounded-lg bg-rose-600 px-3 py-1.5 font-bold text-white"
                    >
                      Permitir cámara de nuevo
                    </button>
                  </div>
                )}
                {!esGaritaVehicular && (
                <div
                  className={`grid grid-cols-1 gap-4 ${showDualPanels ? "md:grid-cols-2" : ""}`}
                >
                  <div className="rounded-xl overflow-hidden border border-white/10 bg-black p-3 space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-sky-400">
                        {showDualPanels ? t.faceCam : "📷 Cámara"}
                      </span>
                      {devices.length > 1 && (
                        <select
                          value={deviceIdRostro}
                          onChange={(e) => setDeviceIdRostro(e.target.value)}
                          className="text-[9px] bg-slate-900 border border-white/10 rounded px-1 py-0.5 text-white max-w-[110px]"
                        >
                          {devices.map((device, i) => (
                            <option key={device.deviceId} value={device.deviceId}>
                              {device.label || `Cam ${i + 1}`}
                            </option>
                          ))}
                        </select>
                      )}
                    </div>
                    <div className="relative aspect-video bg-slate-950 rounded-lg overflow-hidden border border-white/5">
                      {cameraReady && (
                        <Webcam
                          key={`rostro-${deviceIdRostro}`}
                          ref={webcamRostroRef}
                          audio={false}
                          screenshotFormat="image/jpeg"
                          videoConstraints={videoConstraintsRostro}
                          mirrored
                          className="w-full h-full object-cover"
                        />
                      )}
                    </div>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={capturarRostro}
                        className="flex-1 rounded-lg bg-sky-600 py-1.5 text-xs font-semibold hover:bg-sky-500 text-white"
                      >
                        {t.captureFace}
                      </button>
                      {!showDualPanels && (
                        <button
                          type="button"
                          onClick={capturarCedula}
                          className="flex-1 rounded-lg bg-teal-600 py-1.5 text-xs font-semibold hover:bg-teal-500 text-white"
                        >
                          {t.captureId}
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={analizarCaptura}
                        disabled={analizando || !fotoRostro || !fotoCedula}
                        className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold hover:bg-indigo-500 text-white"
                      >
                        {analizando ? t.analyzing : t.analyzeBtn}
                      </button>
                    </div>
                    {showDualPanels && samePhysicalCamera && (
                      <p className="text-[10px] text-amber-400">
                        Elija cámaras distintas en cada selector para ver dos vistas en vivo.
                      </p>
                    )}
                  </div>

                  {showDualPanels && (
                    <div className="rounded-xl overflow-hidden border border-white/10 bg-black p-3 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-teal-400">
                          {t.idCam}
                        </span>
                        {devices.length > 1 && (
                          <select
                            value={deviceIdCedula}
                            onChange={(e) => setDeviceIdCedula(e.target.value)}
                            className="text-[9px] bg-slate-900 border border-white/10 rounded px-1 py-0.5 text-white max-w-[110px]"
                          >
                            {devices.map((device, i) => (
                              <option key={device.deviceId} value={device.deviceId}>
                                {device.label || `Cam ${i + 1}`}
                              </option>
                            ))}
                          </select>
                        )}
                      </div>
                      <div className="relative aspect-video bg-slate-950 rounded-lg overflow-hidden border border-white/5">
                        {cameraReady && (
                          <Webcam
                            key={`cedula-${deviceIdCedula}`}
                            ref={webcamCedulaRef}
                            audio={false}
                            screenshotFormat="image/jpeg"
                            videoConstraints={videoConstraintsCedula}
                            className="w-full h-full object-cover"
                          />
                        )}
                      </div>
                      <button
                        type="button"
                        onClick={capturarCedula}
                        className="w-full rounded-lg bg-teal-600 py-1.5 text-xs font-semibold hover:bg-teal-500 text-white"
                      >
                        {t.captureId}
                      </button>
                      <button
                        type="button"
                        onClick={analizarCaptura}
                        disabled={analizando || !fotoRostro || !fotoCedula}
                        className="w-full rounded-lg bg-indigo-600 py-1.5 text-xs font-semibold hover:bg-indigo-500 disabled:opacity-50 text-white"
                      >
                        {analizando ? t.analyzing : t.analyzeBtn}
                      </button>
                    </div>
                  )}
                </div>
                )}

                {!esGaritaVehicular && (fotoRostro || fotoCedula) && (
                  <div className="grid grid-cols-2 gap-2">
                    {fotoRostro && (
                      <div className="space-y-1">
                        <p className="text-[10px] text-slate-500">👤 Rostro</p>
                        <img src={fotoRostro} alt="Rostro" className="w-full max-h-32 object-cover rounded-xl border border-white/10" />
                      </div>
                    )}
                    {fotoCedula && (
                      <div className="space-y-1">
                        <p className="text-[10px] text-slate-500">🪪 Documento</p>
                        <img src={fotoCedula} alt="Cédula" className="w-full max-h-32 object-cover rounded-xl border border-white/10" />
                      </div>
                    )}
                  </div>
                )}

                {!esGaritaVehicular && visionResult && (
                  <div className={`rounded-xl border p-3 text-xs ${
                    visionResult.veredicto === "acceso"
                      ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
                      : "border-amber-500/30 bg-amber-500/10 text-amber-100"
                  }`}>
                    <p className="font-bold mb-1">{t.riskAnalysisTitle}</p>
                    <GatewayUsedBadge
                      gateway={visionResult.gateway_inteligencia}
                      fuentes={visionResult.fuentes}
                    />
                    <p className="mt-2">{visionResult.resumen}</p>
                    <p className="mt-1">
                      {visionResult.match_facial?.mismo_individuo !== false ? t.matchOk : t.matchFail}
                      {" · "}
                      {lang === "es" ? "Confianza" : "Confidence"}: {visionResult.match_facial?.confianza ?? 0}%
                    </p>
                    {visionResult.match_facial?.observaciones && (
                      <p className="text-slate-400 mt-1">{visionResult.match_facial.observaciones}</p>
                    )}
                    <VisionVerificationPanel
                      verificacion={visionResult.verificacion}
                      serpFlags={visionResult.serp_flags}
                    />
                  </div>
                )}

                {invitacionAviso && (
                  <p className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">
                    {invitacionAviso}
                  </p>
                )}

                {error && (
                  <p className="text-xs text-rose-400 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
                    {error}
                  </p>
                )}

                {buscandoCedula && (
                  <p className="text-xs text-sky-300 bg-sky-500/10 border border-sky-500/30 rounded-lg px-3 py-2">
                    {lang === "es" ? "Consultando Registro Civil / SRI..." : "Querying Civil Registry / SRI..."}
                  </p>
                )}

                {visitaRegistradaOriginal ? (
                  /* Validation Card instead of normal submit */
                  <div className="border border-white/10 rounded-2xl p-5 bg-slate-900 shadow-xl space-y-4">
                    <div className="flex items-center justify-between border-b border-white/5 pb-2">
                      <h3 className="text-xs font-bold text-amber-400 flex items-center gap-1.5 uppercase tracking-wider">
                        <span>🛡️</span> Validación de Pase de Invitado
                      </h3>
                      <button
                        type="button"
                        onClick={() => setVisitaRegistradaOriginal(null)}
                        className="text-[10px] text-slate-500 hover:text-slate-300"
                      >
                        Limpiar validación
                      </button>
                    </div>

                    <div className="space-y-2 text-xs">
                      {/* Placa match */}
                      <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-white/5">
                        <div className="text-left">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Placa Registrada:</span>
                          <strong>{visitaRegistradaOriginal.placa || "Peatonal / Sin placa"}</strong>
                        </div>
                        <div className="text-right">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Placa Observada:</span>
                          <strong>{form.placa || "—"}</strong>
                        </div>
                        <div>
                          {(!visitaRegistradaOriginal.placa && !form.placa) || (visitaRegistradaOriginal.placa?.toUpperCase() === form.placa?.toUpperCase()) ? (
                            <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Coincide</span>
                          ) : (
                            <span className="bg-rose-500/10 text-rose-400 border border-rose-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Diferencia</span>
                          )}
                        </div>
                      </div>

                      {/* Color match */}
                      <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-white/5">
                        <div className="text-left">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Color Registrado:</span>
                          <strong>{visitaRegistradaOriginal.color_vehiculo || "S/R"}</strong>
                        </div>
                        <div className="text-right">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Color Observado:</span>
                          <strong>{colorVehiculo || "—"}</strong>
                        </div>
                        <div>
                          {(!visitaRegistradaOriginal.color_vehiculo && !colorVehiculo) || (visitaRegistradaOriginal.color_vehiculo?.toLowerCase() === colorVehiculo?.toLowerCase()) ? (
                            <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Coincide</span>
                          ) : (
                            <span className="bg-rose-500/10 text-rose-400 border border-rose-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Diferencia</span>
                          )}
                        </div>
                      </div>

                      {/* Personas match */}
                      <div className="flex items-center justify-between p-2.5 rounded-xl bg-slate-950 border border-white/5">
                        <div className="text-left">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Ocupantes Registrados:</span>
                          <strong>{visitaRegistradaOriginal.cantidad_personas || 1}</strong>
                        </div>
                        <div className="text-right">
                          <span className="text-slate-400 block text-[9px] uppercase font-semibold">Ocupantes Observados:</span>
                          <strong>{numPersonas}</strong>
                        </div>
                        <div>
                          {visitaRegistradaOriginal.cantidad_personas === numPersonas ? (
                            <span className="bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Coincide</span>
                          ) : (
                            <span className="bg-rose-500/10 text-rose-400 border border-rose-500/20 px-2 py-0.5 rounded text-[9px] font-bold">Diferencia</span>
                          )}
                        </div>
                      </div>
                    </div>

                    {/* Novedades box */}
                    <div>
                      <label className="block text-[10px] uppercase font-bold text-slate-400 mb-1">Registro de Novedades (Discrepancias)</label>
                      <textarea
                        value={novedadesText}
                        onChange={(e) => setNovedadesText(e.target.value)}
                        rows={2}
                        className="w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
                        placeholder="Describe novedades observadas aquí..."
                      />
                    </div>

                    {/* Verification buttons */}
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={handleAprobarVerificacion}
                        disabled={loading}
                        className="flex-1 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white py-3 text-xs font-bold transition-all shadow-lg flex items-center justify-center gap-1.5"
                      >
                        Aprobar Ingreso ✓
                      </button>
                      <button
                        type="button"
                        onClick={handleSolicitarAutorizacion}
                        disabled={loading}
                        className="flex-1 rounded-xl bg-rose-600/20 hover:bg-rose-600 text-rose-300 hover:text-white border border-rose-500/30 py-3 text-xs font-bold transition-all flex items-center justify-center gap-1.5"
                      >
                        Solicitar Autorización ⚠️
                      </button>
                    </div>
                  </div>
                ) : esGaritaVehicular ? (
                  <p className="text-xs text-slate-500 text-center py-2">
                    Cargue un pase (QR o esperados) para verificar el ingreso.
                  </p>
                ) : (
                  <button
                    type="submit"
                    disabled={loading || !form.empresa_proveedor.trim()}
                    className="w-full rounded-xl bg-emerald-600 py-3.5 font-bold hover:bg-emerald-500 text-white shadow-lg text-xs tracking-wider uppercase cursor-pointer"
                  >
                    {loading ? t.submitting : t.submitBtn}
                  </button>
                )}
              </form>

              {resultado && <RiskCardPanel resultado={resultado} lang={lang} />}
            </div>

            <div className="space-y-6">
              <IntelligenceModeToggle compact />
              {esGaritaVehicular ? (
                <p className="text-[10px] text-slate-500 rounded-xl border border-white/10 bg-slate-950/50 p-3">
                  Cámara LPR en la columna de verificación cuando hay un pase cargado. Bridge en{" "}
                  {import.meta.env.VITE_BRIDGE_URL ?? "http://localhost:8081"} · IP placa en .env (HIK_CAM_IP).
                </p>
              ) : (
                <HikvisionPanel pollMs={5000} />
              )}
            </div>
          </div>
        ) : activeScreen === "activos" ? (
          /* Active Vehicles Tab */
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/5 pb-3">
              <div>
                <h2 className="text-lg font-bold text-white">{t.activeVehiclesTitle}</h2>
                <p className="text-xs text-slate-400 mt-0.5">Control de salidas de autos en la urbanización.</p>
              </div>

              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={t.searchPlaceholder}
                className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white min-w-[200px]"
              />
            </div>

            {cargandoActivos ? (
              <p className="text-xs text-slate-400 animate-pulse text-center py-8">Cargando vehículos...</p>
            ) : filteredActiveVehicles.length === 0 ? (
              <div className="text-center py-8 space-y-2">
                {activeVehicles.length > 0 && searchQuery.trim() ? (
                  <>
                    <p className="text-xs text-amber-300">
                      Hay {activeVehicles.length} registro(s) dentro; el filtro no coincide.
                    </p>
                    <button
                      type="button"
                      onClick={() => setSearchQuery("")}
                      className="text-xs text-sky-400 underline"
                    >
                      Mostrar todos
                    </button>
                  </>
                ) : (
                  <p className="text-xs text-slate-500 italic">{t.noActiveVehicles}</p>
                )}
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left text-slate-300">
                  <thead className="text-[10px] uppercase bg-white/5 text-slate-400">
                    <tr>
                      <th scope="col" className="px-4 py-2.5">Placa</th>
                      <th scope="col" className="px-4 py-2.5">Conductor</th>
                      <th scope="col" className="px-4 py-2.5">Cédula</th>
                      <th scope="col" className="px-4 py-2.5">Destino</th>
                      <th scope="col" className="px-4 py-2.5">Ingresó</th>
                      <th scope="col" className="px-4 py-2.5">Estado</th>
                      <th scope="col" className="px-4 py-2.5 text-right">Acción</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {filteredActiveVehicles.map((v) => {
                      const dateStr = new Date(v.timestamp).toLocaleString("es-EC", {
                        day: "2-digit",
                        month: "2-digit",
                        hour: "2-digit",
                        minute: "2-digit"
                      });
                      return (
                        <tr key={v.id} className="hover:bg-white/5 transition-colors">
                          <td className="px-4 py-3 font-extrabold text-sky-400 font-mono text-sm">{v.placa}</td>
                          <td className="px-4 py-3 font-semibold text-white">{v.visitor_name || "S/N"}</td>
                          <td className="px-4 py-3 font-mono text-slate-400">{v.cedula || "—"}</td>
                          <td className="px-4 py-3 font-medium text-slate-200">{v.torre ? `${v.torre} - ${v.departamento}` : v.departamento || "—"}</td>
                          <td className="px-4 py-3 text-slate-400">{dateStr}</td>
                          <td className="px-4 py-3">
                            <span className="bg-sky-500/10 text-sky-400 border border-sky-500/20 px-2 py-0.5 rounded text-[9px] font-bold">
                              {t.activeStatus}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              onClick={() => {
                                setVehiculoSalidaSel(v);
                                setPersonasSalida(v.cantidad_personas || 1);
                                setColorVehiculo(v.color_vehiculo || "");
                                setActiveScreen("salida");
                              }}
                              className="bg-rose-600/15 border border-rose-500/30 hover:bg-rose-600 hover:text-white px-2.5 py-1 rounded text-[10px] font-bold transition-all text-rose-400"
                            >
                              {t.vehicleExitTab}
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ) : activeScreen === "esperados" ? (
          /* Expected vehicular arrivals */
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/5 pb-3">
              <div>
                <h2 className="text-lg font-bold text-white">{t.expectedVehiclesTitle}</h2>
                <p className="text-xs text-slate-400 mt-0.5">{t.pedestrianNote}</p>
              </div>
              {esGaritaEntrada && (
                <button
                  type="button"
                  onClick={() => setShowScanner(true)}
                  className="py-2 px-3 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white"
                >
                  📷 Escanear QR
                </button>
              )}

              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={t.searchPlaceholder}
                className="rounded-xl border border-white/10 bg-slate-950 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white min-w-[200px]"
              />
            </div>

            {cargandoEsperados ? (
              <p className="text-xs text-slate-400 animate-pulse text-center py-8">Cargando pre-registros...</p>
            ) : filteredExpectedArrivals.length === 0 ? (
              <p className="text-xs text-slate-500 text-center py-8 italic">{t.noExpectedVehicles}</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs text-left text-slate-300">
                  <thead className="text-[10px] uppercase bg-white/5 text-slate-400">
                    <tr>
                      <th scope="col" className="px-4 py-2.5">Conductor esperado</th>
                      <th scope="col" className="px-4 py-2.5">Placa</th>
                      <th scope="col" className="px-4 py-2.5">Color / Marca</th>
                      <th scope="col" className="px-4 py-2.5">Cédula</th>
                      <th scope="col" className="px-4 py-2.5">Empresa</th>
                      <th scope="col" className="px-4 py-2.5">Destino</th>
                      <th scope="col" className="px-4 py-2.5">Registrado Por</th>
                      <th scope="col" className="px-4 py-2.5">Estado</th>
                      <th scope="col" className="px-4 py-2.5 text-right">Acción</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {filteredExpectedArrivals.map((v) => {
                      return (
                        <tr key={v.id} className="hover:bg-white/5 transition-colors">
                          <td className="px-4 py-3 font-semibold text-white">{v.visitor_name || "S/N"}</td>
                          <td className="px-4 py-3 font-mono text-sky-400 font-bold">{v.placa}</td>
                          <td className="px-4 py-3 text-slate-300">
                            {[v.color_vehiculo, v.marca_vehiculo].filter(Boolean).join(" · ") || "—"}
                          </td>
                          <td className="px-4 py-3 font-mono text-slate-400">{v.cedula || "—"}</td>
                          <td className="px-4 py-3">{v.empresa_proveedor}</td>
                          <td className="px-4 py-3 font-medium text-slate-200">{v.torre ? `${v.torre} - ${v.departamento}` : v.departamento || "—"}</td>
                          <td className="px-4 py-3 text-slate-400">{v.usuario_guardia || "Lobby Peatonal"}</td>
                          <td className="px-4 py-3">
                            <span className="bg-amber-500/10 text-amber-400 border border-amber-500/20 px-2 py-0.5 rounded text-[9px] font-bold">
                              {t.expectedStatus}
                            </span>
                          </td>
                          <td className="px-4 py-3 text-right">
                            <button
                              type="button"
                              onClick={() => void cargarVisitaParaVerificacion(v.id)}
                              className="bg-sky-600/15 border border-sky-500/30 hover:bg-sky-600 hover:text-white px-2.5 py-1 rounded text-[10px] font-bold transition-all text-sky-400"
                            >
                              Verificar ingreso
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        ) : activeScreen === "salida" ? (
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-5 space-y-4">
            <h2 className="text-lg font-bold text-white">{t.vehicleExitTitle}</h2>
            <p className="text-xs text-slate-400">{t.selectVehicle}</p>
            <div className="grid sm:grid-cols-2 gap-2 max-h-40 overflow-y-auto">
              {activeVehicles.map((v) => (
                <button
                  key={v.id}
                  type="button"
                  onClick={() => {
                    setVehiculoSalidaSel(v);
                    setPersonasSalida(v.cantidad_personas || 1);
                    setColorVehiculo(v.color_vehiculo || "");
                  }}
                  className={`text-left p-3 rounded-xl border text-xs ${
                    vehiculoSalidaSel?.id === v.id
                      ? "border-rose-500 bg-rose-500/10"
                      : "border-white/10 hover:bg-white/5"
                  }`}
                >
                  <div className="font-bold text-white">{v.placa}</div>
                  <div className="text-slate-400">{v.visitor_name}</div>
                </button>
              ))}
            </div>
            {salidaOkMsg && (
              <p className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">
                {salidaOkMsg}
              </p>
            )}
            {vehiculoSalidaSel && (
              <div className="space-y-3 border-t border-white/10 pt-4">
                <p className="text-sm text-sky-300 font-bold">
                  {vehiculoSalidaSel.placa} — {vehiculoSalidaSel.visitor_name}
                  {vehiculoSalidaSel.cantidad_personas > 1 && (
                    <span className="text-slate-400 font-normal">
                      {" "}
                      · {vehiculoSalidaSel.cantidad_personas} dentro
                    </span>
                  )}
                </p>
                <div>
                  <label className="block text-xs text-slate-400 mb-1">{t.colorLabel}</label>
                  <div className="flex flex-wrap gap-2">
                    {coloresVehiculoOpts.map((opt) => (
                      <button
                        key={opt.label}
                        type="button"
                        onClick={() => setColorVehiculo(opt.label)}
                        className={`px-2 py-1 rounded-lg text-[10px] font-bold border ${opt.class} ${
                          colorVehiculo === opt.label ? "ring-2 ring-sky-500" : "opacity-70"
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                </div>
                {!esGaritaVehicular && (
                <>
                <div className="rounded-xl border border-white/10 bg-black p-2">
                  {cameraReady && (
                    <Webcam
                      key={`salida-placa-${deviceIdCedula}`}
                      ref={webcamPlacaSalidaRef}
                      audio={false}
                      screenshotFormat="image/jpeg"
                      videoConstraints={videoConstraintsCedula}
                      className="w-full max-h-36 object-cover rounded-lg"
                    />
                  )}
                </div>
                <input
                  type="file"
                  accept="image/*"
                  capture="environment"
                  className="text-[10px] text-slate-400"
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (!f) return;
                    const reader = new FileReader();
                    reader.onload = () => setFotoPlacaSalida(String(reader.result));
                    reader.readAsDataURL(f);
                  }}
                />
                </>
                )}
                <label className="block text-xs text-slate-400">{t.novedadesLabel}</label>
                <textarea
                  value={novedadesSalida}
                  onChange={(e) => setNovedadesSalida(e.target.value)}
                  placeholder={t.novedadesPlaceholder}
                  className="w-full rounded-xl border border-white/10 bg-slate-950 p-2 text-xs text-white min-h-[60px]"
                />
                <label className="block text-xs text-slate-400">{t.personasSalida}</label>
                <input
                  type="number"
                  min={1}
                  max={vehiculoSalidaSel.cantidad_personas || 1}
                  value={personasSalida}
                  onChange={(e) => setPersonasSalida(Number(e.target.value))}
                  className="w-24 rounded-xl border border-white/10 bg-slate-950 px-2 py-1 text-xs text-white"
                />
                <p className="text-[10px] text-slate-500">
                  Puede registrar salida parcial: si salen menos personas, el vehículo sigue dentro.
                </p>
                {!esGaritaVehicular && (
                <>
                <button
                  type="button"
                  onClick={() => {
                    const shot = webcamPlacaSalidaRef.current?.getScreenshot();
                    if (shot) setFotoPlacaSalida(shot);
                  }}
                  className="rounded-lg bg-teal-600 px-3 py-2 text-xs font-bold text-white"
                >
                  {t.capturePlateExit}
                </button>
                {fotoPlacaSalida && (
                  <img src={fotoPlacaSalida} alt="placa" className="max-h-24 rounded border border-white/10" />
                )}
                <button
                  type="button"
                  disabled={verificandoSalida || !fotoPlacaSalida}
                  onClick={verificarPlacaSalidaClick}
                  className="rounded-lg bg-indigo-600 px-3 py-2 text-xs font-bold text-white disabled:opacity-50"
                >
                  {verificandoSalida ? "..." : t.verifyPlateExit}
                </button>
                {verificacionSalida && (
                  <p className="text-xs text-indigo-200 bg-indigo-500/10 p-2 rounded border border-indigo-500/30">
                    {verificacionSalida.resumen}
                  </p>
                )}
                </>
                )}
                <button
                  type="button"
                  disabled={loading}
                  onClick={autorizarSalidaVehicular}
                  className="w-full rounded-xl bg-rose-600 py-3 text-sm font-bold text-white"
                >
                  {loading ? "..." : t.authorizeExit}
                </button>
              </div>
            )}
          </div>
        ) : activeScreen === "historial_vehicular" ? (
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-5 overflow-x-auto">
            <h2 className="text-lg font-bold text-white mb-3">{t.vehicleHistoryTab}</h2>
            <table className="w-full text-xs text-left">
              <thead className="bg-white/5 text-slate-400 uppercase text-[10px]">
                <tr>
                  <th className="p-2">Placa</th>
                  <th className="p-2">Conductor</th>
                  <th className="p-2">Marca</th>
                  <th className="p-2">Color</th>
                  <th className="p-2">Ingreso</th>
                  <th className="p-2">Salida</th>
                  <th className="p-2">Estado</th>
                </tr>
              </thead>
              <tbody>
                {historialVehicular.map((h) => (
                  <tr key={h.id} className="border-t border-white/5">
                    <td className="p-2 font-mono text-sky-400">{h.placa}</td>
                    <td className="p-2">{h.visitor_name}</td>
                    <td className="p-2">{h.marca_vehiculo || "—"}</td>
                    <td className="p-2">{h.color_vehiculo || "—"}</td>
                    <td className="p-2 text-slate-400">{h.timestamp ? formatFechaGuayaquil(h.timestamp) : "—"}</td>
                    <td className="p-2 text-slate-400">{h.fecha_salida ? formatFechaGuayaquil(h.fecha_salida) : "—"}</td>
                    <td className="p-2">{h.estado}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      {showScanner && (
        <div className="fixed inset-0 bg-slate-950/90 backdrop-blur-md flex items-center justify-center p-4 z-50">
          <div className="bg-slate-900 border border-white/10 rounded-2xl p-6 max-w-sm w-full space-y-4 shadow-2xl relative text-white">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">Escanear Pase QR</h3>
              <button
                type="button"
                onClick={() => setShowScanner(false)}
                className="text-slate-400 hover:text-white text-xs font-bold bg-white/5 border border-white/10 rounded-lg px-2.5 py-1"
              >
                ✕ Cerrar
              </button>
            </div>
            {buscandoVisita ? (
              <div className="text-center py-10 animate-pulse text-xs text-sky-400">
                Buscando detalles de la visita...
              </div>
            ) : (
              <div id="qr-reader" className="bg-slate-950 rounded-xl overflow-hidden border border-white/5"></div>
            )}
            <p className="text-[10px] text-slate-500 text-center leading-relaxed">
              Muestra el código QR recibido en el correo frente a la cámara o sube un screenshot de tu celular.
            </p>
          </div>
        </div>
      )}
      </main>
    </div>
  );
}

function Field({
  label,
  value,
  onChange,
  onBlur,
  placeholder,
  required,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  onBlur?: () => void;
  placeholder?: string;
  required?: boolean;
}) {
  return (
    <div>
      <label className="block text-xs text-slate-400 mb-1 font-semibold">{label}</label>
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onBlur={onBlur}
        placeholder={placeholder}
        required={required}
        className="w-full rounded-xl border border-white/10 bg-slate-900 px-3 py-2 text-xs outline-none focus:border-sky-500 text-white"
      />
    </div>
  );
}

function RiskCardPanel({ resultado, lang }: { resultado: NuevaVisitaResponse; lang: "es" | "en" }) {
  const card = resultado.risk_card;
  const sri = resultado.detalle?.sri;
  const vehiculo = resultado.detalle?.vehiculo;

  let acompList = [];
  if (resultado.acompanantes) {
    try {
      acompList = JSON.parse(resultado.acompanantes);
    } catch {
      acompList = [];
    }
  }

  return (
    <section className="rounded-2xl border border-white/10 bg-gradient-to-br from-slate-900 to-slate-800 p-5 space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-[10px] uppercase tracking-widest text-slate-400">Risk Card</p>
          <h2 className="text-xl font-bold">{resultado.empresa_proveedor}</h2>
        </div>
        <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-bold uppercase ${decisionBadgeClass(resultado.decision)}`}>
          {resultado.decision}
        </span>
      </div>

      <div className="flex items-end gap-2">
        <p className="text-4xl font-black text-white">{resultado.score}</p>
        <p className="text-xs text-slate-400 pb-1">/ 100 {lang === "es" ? "riesgo" : "risk"}</p>
        <span className="ml-auto rounded-lg bg-white/10 px-2 py-0.5 text-[10px] capitalize">
          {lang === "es" ? "nivel" : "level"} {card?.nivel ?? "—"}
        </span>
      </div>

      {sri && sri.visitor_name && (
        <div className="rounded-xl border border-white/5 bg-black/20 p-3.5 space-y-1 text-xs text-slate-300">
          <p className="font-semibold text-slate-200 border-b border-white/5 pb-1">{lang === "es" ? "Identidad Verificada" : "Verified Identity"}</p>
          <p className="text-slate-400 mt-1">{lang === "es" ? "Nombre" : "Name"}: <span className="text-white font-medium">{sri.visitor_name}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Empresa Registrada" : "Registered Company"}: <span className="text-white font-medium">{sri.company}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Contribuyente Fantasma" : "Ghost Company"}: <span className={sri.contribuyente_fantasma === "SI" ? "text-rose-400 font-bold" : "text-emerald-400 font-medium"}>{sri.contribuyente_fantasma || "NO"}</span></p>
        </div>
      )}

      {acompList.length > 0 && (
        <div className="rounded-xl border border-white/5 bg-black/20 p-3.5 space-y-1.5 text-xs text-slate-300">
          <p className="font-semibold text-slate-200 border-b border-white/5 pb-1">{lang === "es" ? "Acompañantes" : "Companions"}</p>
          <div className="space-y-1">
            {acompList.map((acomp: any, i: number) => (
              <p key={i} className="text-slate-200">
                👤 {acomp.nombre} <span className="text-slate-400 font-mono">({acomp.tipo_documento}: {acomp.cedula})</span>
              </p>
            ))}
          </div>
        </div>
      )}

      {vehiculo && vehiculo.placa && (
        <div className="rounded-xl border border-white/5 bg-black/20 p-3.5 space-y-1 text-xs text-slate-300">
          <p className="font-semibold text-slate-200 border-b border-white/5 pb-1">{lang === "es" ? "Detalles de Vehículo" : "Vehicle Details"}</p>
          <p className="text-slate-400 mt-1">{lang === "es" ? "Vehículo" : "Vehicle"}: <span className="text-white font-medium">{vehiculo.marca} {vehiculo.modelo}</span></p>
          <p className="text-slate-400">Color: <span className="text-white font-medium">{vehiculo.color}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Propietario" : "Owner"}: <span className="text-white font-medium">{vehiculo.propietario}</span></p>
          <p className="text-slate-400">{lang === "es" ? "Multas ANT" : "ANT Fines"}: <span className={vehiculo.multas_pendientes > 0 ? "text-rose-400 font-bold" : "text-emerald-400 font-medium"}>${vehiculo.multas_pendientes || "0.00"}</span></p>
        </div>
      )}

      <p className="text-xs leading-relaxed text-slate-200 bg-black/30 rounded-xl p-3 border border-white/5">
        {resultado.reporte_guardia}
      </p>

      <IntelligenceBadge
        fuente={card?.reporte_fuente}
        gateway={
          resultado.gateway_inteligencia === "direct"
            ? "direct"
            : card?.reporte_fuente === "aiml_api"
              ? "api.aimlapi.com"
              : undefined
        }
      />

      <p className="text-[10px] text-slate-500">
        ID: {card?.visita_id} · {resultado.tipo_garita}
      </p>
    </section>
  );
}
