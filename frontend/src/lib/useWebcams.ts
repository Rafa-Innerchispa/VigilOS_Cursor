import { useCallback, useEffect, useMemo, useState } from "react";



export type WebcamConstraints = MediaTrackConstraints;



function constraintsForDevice(

  deviceId: string,

  facingMode?: "user" | "environment",

): WebcamConstraints {

  if (deviceId) {

    return {

      deviceId: { exact: deviceId },

      width: { ideal: 1280 },

      height: { ideal: 720 },

    };

  }

  if (facingMode) {

    return {

      facingMode,

      width: { ideal: 1280 },

      height: { ideal: 720 },

    };

  }

  return { width: { ideal: 1280 }, height: { ideal: 720 } };

}



/**

 * Solicita permiso de cámara antes de enumerateDevices (requerido en Chrome/Edge).

 * Con dos o más dispositivos muestra siempre dos paneles y fuerza deviceId exact.

 */

export function useWebcams() {

  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);

  const [deviceIdRostro, setDeviceIdRostro] = useState("");

  const [deviceIdCedula, setDeviceIdCedula] = useState("");

  const [cameraReady, setCameraReady] = useState(false);

  const [cameraError, setCameraError] = useState<string | null>(null);



  const refreshDevices = useCallback(async () => {

    if (!navigator.mediaDevices?.getUserMedia) {

      setCameraError("Este navegador no permite acceso a la cámara.");

      setCameraReady(false);

      return;

    }

    try {

      const stream = await navigator.mediaDevices.getUserMedia({

        video: { width: { ideal: 1280 }, height: { ideal: 720 } },

        audio: false,

      });

      stream.getTracks().forEach((track) => track.stop());



      const deviceList = await navigator.mediaDevices.enumerateDevices();

      const videoDevs = deviceList.filter((d) => d.kind === "videoinput");

      setDevices(videoDevs);



      if (videoDevs.length > 0) {

        setDeviceIdRostro((prev) =>

          prev && videoDevs.some((d) => d.deviceId === prev)

            ? prev

            : videoDevs[0].deviceId,

        );

        const second =

          videoDevs.length > 1 ? videoDevs[1].deviceId : videoDevs[0].deviceId;

        setDeviceIdCedula((prev) =>

          prev && videoDevs.some((d) => d.deviceId === prev) ? prev : second,

        );

      }

      setCameraReady(true);

      setCameraError(null);

    } catch (err) {

      const msg =

        err instanceof Error ? err.message : "No se pudo acceder a la cámara";

      setCameraError(msg);

      setCameraReady(false);

    }

  }, []);



  useEffect(() => {

    refreshDevices();

  }, [refreshDevices]);



  const hasMultipleDevices = devices.length > 1;



  useEffect(() => {

    if (!hasMultipleDevices || !deviceIdRostro || deviceIdRostro !== deviceIdCedula) {

      return;

    }

    const otra = devices.find((d) => d.deviceId !== deviceIdRostro);

    if (otra) {

      setDeviceIdCedula(otra.deviceId);

    }

  }, [deviceIdRostro, deviceIdCedula, devices, hasMultipleDevices]);



  const samePhysicalCamera =

    !hasMultipleDevices ||

    !deviceIdCedula ||

    !deviceIdRostro ||

    deviceIdCedula === deviceIdRostro;



  const showDualPanels = hasMultipleDevices;



  const videoConstraintsRostro: WebcamConstraints = useMemo(

    () => constraintsForDevice(deviceIdRostro, "user"),

    [deviceIdRostro],

  );



  const videoConstraintsCedula: WebcamConstraints = useMemo(() => {

    if (!showDualPanels) {

      return constraintsForDevice("", "environment");

    }

    return constraintsForDevice(deviceIdCedula, "environment");

  }, [deviceIdCedula, showDualPanels]);



  return {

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

  };

}

