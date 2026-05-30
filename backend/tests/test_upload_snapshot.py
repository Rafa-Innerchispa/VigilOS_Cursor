import base64
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

JPEG_1X1 = base64.b64encode(
    bytes.fromhex(
        "ffd8ffe000104a46494600010100000100010000ffdb004300080606070605080807"
        "070909080a0c140d0c0b0b0c1912130f141d1a1f1e1d1a1c1c20242e2720222c231"
        "0121c1b203132383c2c2c2c2c2c2c2c2c2c2c2c2c2c2c2cffc00011080001000103"
        "011100021101031101ffd9"
    )
).decode()


def test_upload_snapshot_limpia_prefijo_data_uri():
    payload = {
        "snapshot": f"data:image/jpeg;base64,{JPEG_1X1}",
        "origen": "bridge",
    }
    mock_parsed = {
        "score_riesgo": 22,
        "nivel": "bajo",
        "alerta_visual": False,
        "confianza_identificacion": 88,
        "personas_detectadas": 1,
        "vehiculo_detectado": False,
        "placa_visible": None,
        "objetos_sospechosos": False,
        "iluminacion_adecuada": True,
        "observaciones": "Sin alertas",
        "recomendacion": "acceso",
    }
    with patch(
        "controllers.visita.gemini.analizar_snapshot_riesgo",
        new=AsyncMock(
            return_value={
                "fuente": "gemini_snapshot",
                "parsed": mock_parsed,
            }
        ),
    ):
        resp = client.post("/api/v1/visita/upload-snapshot", json=payload)

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["analisis_riesgo"]["score_riesgo"] == 22
    assert data["analisis_riesgo"]["recomendacion"] == "acceso"


def test_upload_snapshot_rechaza_base64_invalido():
    resp = client.post(
        "/api/v1/visita/upload-snapshot",
        json={"snapshot": "%%%NO-BASE64%%%"},
    )
    assert resp.status_code == 400


def test_health():
    assert client.get("/health").status_code == 200
