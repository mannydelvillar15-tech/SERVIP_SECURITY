import json
import os
import secrets
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Dict, Optional

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from database import get_connection


def generar_codigo_acuse() -> str:
    return f"ACK-{secrets.token_hex(3).upper()}"


def construir_mensaje_falta(
    empleado_nombre: str,
    puesto_nombre: str,
    tipo_falta: str,
    gravedad: str,
    descripcion: str,
    fecha_iso: str,
    codigo_acuse: str,
) -> str:
    return (
        "🚨 *NOTIFICACIÓN DISCIPLINARIA — SERVIP SECURITY*\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"👤 *Vigilante:* {empleado_nombre}\n"
        f"📍 *Puesto:* {puesto_nombre}\n"
        f"🕒 *Fecha/Hora:* {fecha_iso}\n"
        f"⚠️ *Infracción:* {tipo_falta}\n"
        f"🔴 *Gravedad:* {gravedad}\n"
        f"📝 *Detalle:* {descripcion}\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Responde con el código `{codigo_acuse}` para confirmar acuse de recibo."
    )


def construir_url_whatsapp_directo(telefono: Optional[str], mensaje: str) -> str:
    tel_limpio = "".join(ch for ch in (telefono or "") if ch.isdigit())
    texto_cod = urllib.parse.quote(mensaje)
    if tel_limpio:
        return f"https://wa.me/{tel_limpio}?text={texto_cod}"
    return f"https://wa.me/?text={texto_cod}"


def _registrar_log_notificacion(
    falta_id: Optional[int],
    empleado_id: int,
    canal: str,
    destino: str,
    mensaje: str,
    estado: str,
    detalle: str,
    marcar_notificado: bool,
    codigo_acuse: str,
) -> None:
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO notificaciones_log
        (falta_id, empleado_id, canal, destino, mensaje, estado, detalle_respuesta, fecha)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            falta_id,
            empleado_id,
            canal,
            destino,
            mensaje,
            estado,
            detalle,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    if falta_id is not None:
        conn.execute(
            "UPDATE faltas_disciplinarias SET notificado = CASE WHEN ? = 1 THEN 1 ELSE notificado END, codigo_acuse = ? WHERE id = ?",
            (1 if marcar_notificado else 0, codigo_acuse, falta_id),
        )
    conn.commit()
    conn.close()


def enviar_notificacion_telegram(
    empleado_id: int,
    empleado_nombre: str,
    puesto_nombre: str,
    tipo_falta: str,
    gravedad: str,
    descripcion: str,
    fecha_iso: str,
    chat_id: Optional[str],
    falta_id: Optional[int] = None,
    bot_token: Optional[str] = None,
    codigo_acuse: Optional[str] = None,
) -> Dict[str, str]:
    token = (bot_token or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    destino = (chat_id or "").strip()
    acuse = codigo_acuse or generar_codigo_acuse()

    mensaje = construir_mensaje_falta(
        empleado_nombre=empleado_nombre,
        puesto_nombre=puesto_nombre,
        tipo_falta=tipo_falta,
        gravedad=gravedad,
        descripcion=descripcion,
        fecha_iso=fecha_iso,
        codigo_acuse=acuse,
    )

    estado = "SIMULADO"
    detalle = "Sin TELEGRAM_BOT_TOKEN o chat_id configurado; guardado en log local."
    ok_envio = True

    if token and destino:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = json.dumps(
            {
                "chat_id": destino,
                "text": mensaje,
                "parse_mode": "Markdown",
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                if resp.status == 200 and body.get("ok"):
                    estado = "ENVIADO_TELEGRAM"
                    detalle = f"message_id={body['result']['message_id']}"
                    ok_envio = True
                else:
                    estado = "ERROR_TELEGRAM"
                    detalle = str(body)[:180]
                    ok_envio = False
        except urllib.error.HTTPError as exc:
            estado = "ERROR_TELEGRAM"
            detalle = f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='ignore')[:160]}"
            ok_envio = False
        except Exception as exc:
            estado = "ERROR_RED"
            detalle = str(exc)[:180]
            ok_envio = False

    _registrar_log_notificacion(
        falta_id=falta_id,
        empleado_id=empleado_id,
        canal="TELEGRAM",
        destino=destino or "SIN_CHAT_ID",
        mensaje=mensaje,
        estado=estado,
        detalle=detalle,
        marcar_notificado=ok_envio,
        codigo_acuse=acuse,
    )

    return {
        "estado": estado,
        "codigo_acuse": acuse,
        "detalle": detalle,
        "mensaje": mensaje,
    }


def enviar_notificacion_whatsapp(
    empleado_id: int,
    empleado_nombre: str,
    puesto_nombre: str,
    tipo_falta: str,
    gravedad: str,
    descripcion: str,
    fecha_iso: str,
    telefono: Optional[str],
    falta_id: Optional[int] = None,
    whatsapp_token: Optional[str] = None,
    phone_number_id: Optional[str] = None,
    codigo_acuse: Optional[str] = None,
) -> Dict[str, str]:
    """
    Envía notificación por WhatsApp Cloud API si están configurados WHATSAPP_TOKEN y
    WHATSAPP_PHONE_NUMBER_ID; de lo contrario registra en modo enlace/simulado y genera
    un enlace directo `wa.me` con el mensaje listo para enviar.
    """
    token = (whatsapp_token or os.getenv("WHATSAPP_TOKEN") or "").strip()
    phone_id = (phone_number_id or os.getenv("WHATSAPP_PHONE_NUMBER_ID") or "").strip()
    tel_limpio = "".join(ch for ch in (telefono or "") if ch.isdigit())
    acuse = codigo_acuse or generar_codigo_acuse()

    mensaje = construir_mensaje_falta(
        empleado_nombre=empleado_nombre,
        puesto_nombre=puesto_nombre,
        tipo_falta=tipo_falta,
        gravedad=gravedad,
        descripcion=descripcion,
        fecha_iso=fecha_iso,
        codigo_acuse=acuse,
    )
    wa_link = construir_url_whatsapp_directo(tel_limpio, mensaje)

    estado = "ENLACE_WHATSAPP"
    detalle = "Enlace directo wa.me generado (sin API Cloud configurada)."
    ok_envio = True

    if token and phone_id and tel_limpio:
        url = f"https://graph.facebook.com/v20.0/{phone_id}/messages"
        payload = json.dumps(
            {
                "messaging_product": "whatsapp",
                "to": tel_limpio,
                "type": "text",
                "text": {"preview_url": False, "body": mensaje},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {token}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                if resp.status in (200, 201) and body.get("messages"):
                    estado = "ENVIADO_WHATSAPP"
                    detalle = f"wamid={body['messages'][0].get('id', 'ok')}"
                    ok_envio = True
                else:
                    estado = "ERROR_WHATSAPP"
                    detalle = str(body)[:180]
                    ok_envio = False
        except urllib.error.HTTPError as exc:
            estado = "ERROR_WHATSAPP"
            detalle = f"HTTP {exc.code}: {exc.read().decode('utf-8', errors='ignore')[:160]}"
            ok_envio = False
        except Exception as exc:
            estado = "ERROR_RED"
            detalle = str(exc)[:180]
            ok_envio = False

    _registrar_log_notificacion(
        falta_id=falta_id,
        empleado_id=empleado_id,
        canal="WHATSAPP",
        destino=tel_limpio or "SIN_TELEFONO",
        mensaje=mensaje,
        estado=estado,
        detalle=detalle,
        marcar_notificado=ok_envio,
        codigo_acuse=acuse,
    )

    return {
        "estado": estado,
        "codigo_acuse": acuse,
        "detalle": detalle,
        "mensaje": mensaje,
        "wa_link": wa_link,
    }
