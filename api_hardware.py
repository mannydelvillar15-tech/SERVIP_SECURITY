import os
from datetime import datetime
from typing import Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from database import get_connection, init_db
from hardware_service import procesar_marcaje_hardware

init_db()

API_HARDWARE_KEY = os.getenv("API_HARDWARE_KEY", "SEGURIDAD-DEMO-2026")

app = FastAPI(
    title="API Hardware Control de Seguridad B2B v3",
    description="Recibe fichajes automáticos desde máquinas RFID/Token con Wi-Fi del cliente, 4G autónomo o sincronización offline.",
    version="3.0.0",
)


class MarcajeHardwareRequest(BaseModel):
    uid_rfid: str = Field(..., examples=["RFID-A1B2C301"])
    dispositivo_id: str = Field(..., examples=["GARITA-SEV-01"])
    codigo_qr_puesto: str = Field(..., examples=["QR-LOG-01"])
    modo_red: str = Field("WIFI_CLIENTE", examples=["WIFI_CLIENTE", "4G_AUTONOMO", "OFFLINE_SYNC"])
    timestamp_dispositivo: Optional[str] = Field(
        None,
        description="Hora ISO del marcaje si proviene de respaldo offline microSD (ej. 2026-12-14T22:00:00).",
    )
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    jornada_estandar_h: float = 8.0
    factor_hora_extra: float = 1.35
    plus_nocturnidad: float = 0.25


@app.get("/health")
def health_check():
    return {
        "status": "online",
        "service": "seguridad_hardware_api_v3",
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


@app.post("/api/v1/hardware/marcaje")
def recibir_marcaje_rfid(
    payload: MarcajeHardwareRequest,
    x_api_key: str = Header(..., alias="X-API-Key"),
):
    if x_api_key != API_HARDWARE_KEY:
        raise HTTPException(status_code=401, detail="X-API-Key inválida.")
    try:
        return procesar_marcaje_hardware(
            uid_rfid=payload.uid_rfid,
            dispositivo_id=payload.dispositivo_id,
            codigo_qr_puesto=payload.codigo_qr_puesto,
            modo_red=payload.modo_red,
            timestamp_dispositivo=payload.timestamp_dispositivo,
            latitud=payload.latitud,
            longitud=payload.longitud,
            jornada_estandar_h=payload.jornada_estandar_h,
            factor_hora_extra=payload.factor_hora_extra,
            plus_nocturnidad=payload.plus_nocturnidad,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@app.get("/api/v1/hardware/turnos-abiertos")
def listar_turnos_abiertos(x_api_key: str = Header(..., alias="X-API-Key")):
    if x_api_key != API_HARDWARE_KEY:
        raise HTTPException(status_code=401, detail="X-API-Key inválida.")
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT f.id, e.codigo, e.nombre AS empleado, p.nombre AS puesto, p.localidad,
               f.entrada, f.origen_marcaje, f.modo_red, f.dispositivo_id
        FROM fichajes f
        JOIN empleados e ON f.empleado_id = e.id
        JOIN puestos_trabajo p ON f.puesto_id = p.id
        WHERE f.estado = 'ABIERTO'
        ORDER BY f.id DESC
        """
    ).fetchall()
    conn.close()
    return {"turnos_abiertos": [dict(r) for r in rows]}
