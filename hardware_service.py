from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from database import get_connection
from logic import calcular_horas_y_costes, validar_geocerca
from notifications import enviar_notificacion_telegram


def procesar_marcaje_hardware(
    uid_rfid: str,
    dispositivo_id: str,
    codigo_qr_puesto: str,
    modo_red: str = "WIFI_CLIENTE",
    timestamp_dispositivo: Optional[str] = None,
    latitud: Optional[float] = None,
    longitud: Optional[float] = None,
    jornada_estandar_h: float = 8.0,
    factor_hora_extra: float = 1.35,
    plus_nocturnidad: float = 0.25,
    bot_token: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Núcleo compartido para marcajes desde terminales RFID (Wi-Fi del cliente, 4G autónomo o sync offline).
    Alterna automáticamente entre ENTRADA (sin turno abierto) y SALIDA (cierre y liquidación de pago/margen).
    """
    conn = get_connection()
    emp = conn.execute(
        "SELECT * FROM empleados WHERE uid_rfid = ? AND activo = 1",
        (uid_rfid.strip(),),
    ).fetchone()
    if not emp:
        conn.close()
        raise LookupError(f"Tarjeta/Token RFID '{uid_rfid}' no registrado o empleado inactivo.")

    puesto = conn.execute(
        """
        SELECT p.*, c.nombre AS empresa_nombre, c.tarifa_hora_facturada
        FROM puestos_trabajo p
        JOIN empresas_cliente c ON p.empresa_id = c.id
        WHERE p.codigo_qr = ?
        """,
        (codigo_qr_puesto.strip(),),
    ).fetchone()
    if not puesto:
        conn.close()
        raise LookupError(f"Puesto '{codigo_qr_puesto}' no encontrado.")

    abierto = conn.execute(
        """
        SELECT f.*, p.nombre AS puesto_nombre, p.localidad AS puesto_localidad, c.tarifa_hora_facturada
        FROM fichajes f
        JOIN puestos_trabajo p ON f.puesto_id = p.id
        JOIN empresas_cliente c ON p.empresa_id = c.id
        WHERE f.empleado_id = ? AND f.estado = 'ABIERTO'
        ORDER BY f.id DESC LIMIT 1
        """,
        (emp["id"],),
    ).fetchone()

    if timestamp_dispositivo:
        try:
            ahora = datetime.fromisoformat(timestamp_dispositivo)
        except ValueError:
            ahora = datetime.now()
    else:
        ahora = datetime.now()
    ahora_iso = ahora.isoformat(timespec="seconds")
    modo_red_clean = (modo_red or "WIFI_CLIENTE").strip().upper()

    # Caso 1: Sin turno abierto -> Registrar ENTRADA
    if not abierto:
        lat_val = latitud if latitud is not None else float(puesto["latitud"])
        lon_val = longitud if longitud is not None else float(puesto["longitud"])
        dentro, distancia = validar_geocerca(
            lat_val, lon_val, float(puesto["latitud"]), float(puesto["longitud"]), float(puesto["radio_metros"])
        )

        cur = conn.execute(
            """
            INSERT INTO fichajes
            (empleado_id, puesto_id, entrada, lat_entrada, lon_entrada, distancia_m,
             en_geocerca, origen_marcaje, modo_red, dispositivo_id, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'HARDWARE_RFID', ?, ?, 'ABIERTO')
            """,
            (
                emp["id"], puesto["id"], ahora_iso, lat_val, lon_val, distancia,
                int(dentro), modo_red_clean, dispositivo_id,
            ),
        )
        fichaje_id = cur.lastrowid

        alerta_telegram = None
        if not dentro:
            desc = (
                f"Dispositivo {dispositivo_id} ({modo_red_clean}) registró entrada a {distancia} m "
                f"(máx. {puesto['radio_metros']} m)."
            )
            cur_f = conn.execute(
                """
                INSERT INTO faltas_disciplinarias
                (empleado_id, puesto_id, fecha, tipo, gravedad, descripcion, notificado)
                VALUES (?, ?, ?, 'Marcaje fuera de geocerca', 'Grave', ?, 0)
                """,
                (emp["id"], puesto["id"], ahora_iso, desc),
            )
            falta_id = cur_f.lastrowid
            conn.commit()
            conn.close()
            alerta_telegram = enviar_notificacion_telegram(
                empleado_id=emp["id"],
                empleado_nombre=emp["nombre"],
                puesto_nombre=puesto["nombre"],
                tipo_falta="Marcaje fuera de geocerca (Hardware)",
                gravedad="Grave",
                descripcion=desc,
                fecha_iso=ahora_iso,
                chat_id=emp["telegram_chat_id"],
                falta_id=falta_id,
                bot_token=bot_token,
            )
        else:
            conn.commit()
            conn.close()

        return {
            "status": "ok",
            "accion": "ENTRADA",
            "fichaje_id": fichaje_id,
            "empleado": emp["nombre"],
            "puesto": puesto["nombre"],
            "localidad": puesto["localidad"],
            "dispositivo_id": dispositivo_id,
            "modo_red": modo_red_clean,
            "hora": ahora_iso,
            "en_geocerca": dentro,
            "distancia_m": distancia,
            "notificacion": alerta_telegram["estado"] if alerta_telegram else "NO_APLICA",
        }

    # Caso 2: Turno abierto -> Registrar SALIDA y liquidar pago + margen
    entrada_dt = datetime.fromisoformat(abierto["entrada"])
    if (ahora - entrada_dt).total_seconds() < 60:
        ahora = entrada_dt + timedelta(minutes=1)

    calc = calcular_horas_y_costes(
        entrada=entrada_dt,
        salida=ahora,
        tarifa_hora_base=float(emp["tarifa_hora_base"]),
        tarifa_hora_facturada=float(abierto["tarifa_hora_facturada"]),
        jornada_estandar_h=jornada_estandar_h,
        factor_hora_extra=factor_hora_extra,
        plus_nocturnidad=plus_nocturnidad,
    )

    conn.execute(
        """
        UPDATE fichajes
        SET salida = ?, horas_ordinarias = ?, horas_extra = ?, horas_nocturnas = ?,
            pago_ordinario = ?, pago_extra = ?, pago_nocturno = ?,
            coste_laboral = ?, ingreso_facturado = ?, margen_neto = ?, estado = 'CERRADO'
        WHERE id = ?
        """,
        (
            ahora.isoformat(timespec="seconds"),
            calc["horas_ordinarias"],
            calc["horas_extra"],
            calc["horas_nocturnas"],
            calc["pago_ordinario"],
            calc["pago_extra"],
            calc["pago_nocturno"],
            calc["coste_laboral"],
            calc["ingreso_facturado"],
            calc["margen_neto"],
            abierto["id"],
        ),
    )
    conn.commit()
    conn.close()

    return {
        "status": "ok",
        "accion": "SALIDA",
        "fichaje_id": abierto["id"],
        "empleado": emp["nombre"],
        "puesto": abierto["puesto_nombre"],
        "localidad": abierto["puesto_localidad"],
        "dispositivo_id": dispositivo_id,
        "modo_red": modo_red_clean,
        "hora_salida": ahora.isoformat(timespec="seconds"),
        **calc,
    }
