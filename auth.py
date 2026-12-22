import hashlib
import hmac
import json
import secrets
import unicodedata
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from database import get_connection


def generar_username_sugerido(nombre_completo: str) -> str:
    """
    Genera automáticamente el usuario con la primera letra del primer nombre
    seguida de punto y el primer apellido sin tildes, por ejemplo:
    'Carlos Jimenez' -> 'C.Jimenez'
    """
    limpio = unicodedata.normalize("NFKD", nombre_completo or "")
    limpio = "".join(ch for ch in limpio if not unicodedata.combining(ch))
    partes = [p.strip(".,-_") for p in limpio.strip().split() if p.strip(".,-_")]
    if not partes:
        return ""
    if len(partes) == 1:
        return partes[0].capitalize()
    inicial = partes[0][0].upper()
    apellido = partes[1].capitalize()
    return f"{inicial}.{apellido}"


SECCIONES_PORTAL: Dict[str, Dict[str, str]] = {
    "control_operaciones": {
        "label": "🛰️ Control de Operaciones",
        "desc": "Gestión de puestos y servicios de seguridad, tablero semanal 24/7, cobertura, huecos sin cubrir, sustituciones y horarios.",
    },
    "monitor_garitas": {
        "label": "🖥️ Monitor de Garitas en Vivo",
        "desc": "Ver en tiempo real qué vigilantes pasaron tarjeta/token en cada localidad y puesto.",
    },
    "marcaje_movil": {
        "label": "⏱️ Control de Asistencia y Ponche",
        "desc": "Ponche entrada/salida con GPS y selfie, descansos opcionales, línea de tiempo, tardanzas, alertas automáticas de ausencia (+15 min) y correcciones con autorización.",
    },
    "mi_portal_horas": {
        "label": "💰 Mis Horas y Cobro Estimado",
        "desc": "Consultar horas acumuladas propias, días, localidades trabajadas y cálculo a cobrar.",
    },
    "mis_faltas": {
        "label": "📋 Mis Faltas y Avisos",
        "desc": "Consultar las notificaciones disciplinarias propias recibidas.",
    },
    "notificaciones_vigilante": {
        "label": "🔔 Notificaciones",
        "desc": "Visualizar todas las informaciones generales y comunicados enviados por supervisión o administración.",
    },
    "reportar_incidencia": {
        "label": "🚨 Incidencias en Puesto",
        "desc": "Reportar novedades o incidencias ocurridas en el puesto de trabajo y verificar si fueron recibidas por supervisión y administración.",
    },
    "solicitar_permiso": {
        "label": "🗓️ Solicitudes de Permisos",
        "desc": "Solicitar permisos, vacaciones o licencias por rango de fechas y consultar su estado de aprobación.",
    },
    "control_personal": {
        "label": "👥 Gestión de Empleados y RRHH",
        "desc": "Expediente digital 360°, documentación, contratos, datos bancarios, historial salarial/puestos, estados y bajas sin pérdida de historial.",
    },
    "control_herramientas": {
        "label": "🧰 Control de Herramientas",
        "desc": "Asignar, devolver y controlar radios, bastones, teléfonos y equipos del vigilante.",
    },
    "control_disciplinario": {
        "label": "⚖️ Incidencias y Disciplina Laboral",
        "desc": "Registro y seguimiento de incidencias laborales, evidencias adjuntas, medidas adoptadas, notificaciones, historial por empleado y disciplina.",
    },
    "enviar_notificaciones": {
        "label": "📢 Enviar Notificaciones",
        "desc": "Redactar y enviar informaciones generales o comunicados a los vigilantes del portal.",
    },
    "gestion_incidencias": {
        "label": "🚨 Novedades de Puestos",
        "desc": "Recibir novedades operativas reportadas por vigilantes en sus garitas, confirmar recepción (Supervisor / Admin Interno) y escalar a disciplina si aplica.",
    },
    "disponibilidad_permisos": {
        "label": "📅 Permisos y Disponibilidad",
        "desc": "Aprobar solicitudes, registrar vacaciones/permisos/licencias y consultar con qué vigilantes se cuenta en un rango de fechas.",
    },
    "prediccion_ml": {
        "label": "🧠 Predicción de Rotación (ML)",
        "desc": "Modelo Random Forest de riesgo de abandono y simulador de retención.",
    },
    "finanzas_contabilidad": {
        "label": "💼 Contabilidad y Finanzas",
        "desc": "Resumen contable (Flujo, Gastos, P&L, Bancos), gastos y CxP, conciliación bancaria, activos fijos, presupuesto, reportes, nómina e impuestos.",
    },
    "clientes_facturacion": {
        "label": "🧾 Clientes y Facturación",
        "desc": "CRM financiero B2B: clientes, datos fiscales, contratos, facturación automática mensual, cobros, antigüedad de saldos, reclamaciones y rentabilidad.",
    },
    "dashboard_costes": {
        "label": "⏱️ Control de Horas Extra",
        "desc": "Análisis operativo de horas ordinarias vs. horas extra por vigilante y turno (costos por puesto y cliente en Contabilidad y Finanzas).",
    },
    "hardware_rfid": {
        "label": "📡 Máquinas RFID y API Hardware",
        "desc": "Simulador de tarjeta/token RFID, estado de conexión Wi-Fi/4G y API FastAPI.",
    },
    "ver_claves_usuarios": {
        "label": "🔑 Ver Contraseñas de Empleados",
        "desc": "Permite al administrador o administrador interno asignado ver las contraseñas asignadas en la gestión de cuentas.",
    },
    "usuarios_permisos": {
        "label": "🔐 Usuarios, Permisos y Catálogo",
        "desc": "Crear usuarios, habilitar/deshabilitar secciones por empleado y dar de alta puestos/tarjetas.",
    },
}

PERMISOS_POR_DEFECTO: Dict[str, Dict[str, bool]] = {
    "ADMIN": {k: True for k in SECCIONES_PORTAL},
    "CONTABLE": {
        "control_operaciones": True,
        "monitor_garitas": False,
        "marcaje_movil": False,
        "mi_portal_horas": False,
        "mis_faltas": False,
        "notificaciones_vigilante": False,
        "enviar_notificaciones": False,
        "reportar_incidencia": False,
        "solicitar_permiso": False,
        "gestion_incidencias": False,
        "disponibilidad_permisos": False,
        "control_personal": True,
        "prediccion_ml": False,
        "ver_claves_usuarios": False,
        "finanzas_contabilidad": True,
        "clientes_facturacion": True,
        "dashboard_costes": True,
        "control_herramientas": False,
        "control_disciplinario": False,
        "hardware_rfid": False,
        "usuarios_permisos": False,
    },
    "SUPERVISOR": {
        "control_operaciones": True,
        "monitor_garitas": True,
        "marcaje_movil": True,
        "mi_portal_horas": False,
        "mis_faltas": False,
        "notificaciones_vigilante": False,
        "enviar_notificaciones": True,
        "reportar_incidencia": False,
        "solicitar_permiso": False,
        "gestion_incidencias": True,
        "disponibilidad_permisos": True,
        "control_personal": True,
        "control_herramientas": True,
        "control_disciplinario": True,
        "ver_claves_usuarios": False,
        "prediccion_ml": True,
        "finanzas_contabilidad": False,
        "clientes_facturacion": False,
        "dashboard_costes": False,
        "hardware_rfid": True,
        "usuarios_permisos": False,
    },
    "EMPLEADO": {
        "control_operaciones": False,
        "monitor_garitas": False,
        "marcaje_movil": True,
        "mi_portal_horas": True,
        "ver_claves_usuarios": False,
        "mis_faltas": True,
        "notificaciones_vigilante": True,
        "enviar_notificaciones": False,
        "reportar_incidencia": True,
        "solicitar_permiso": True,
        "gestion_incidencias": False,
        "disponibilidad_permisos": False,
        "control_personal": False,
        "prediccion_ml": False,
        "finanzas_contabilidad": False,
        "clientes_facturacion": False,
        "dashboard_costes": False,
        "control_herramientas": False,
        "control_disciplinario": False,
        "hardware_rfid": False,
        "usuarios_permisos": False,
    },
}


def hash_password(password: str, salt: Optional[str] = None) -> str:
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 120_000)
    return f"{salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    candidate = hash_password(password, salt=salt_hex).split("$", 1)[1]
    return hmac.compare_digest(candidate, expected_hex)


def parsear_permisos(permisos_json: Optional[str], rol: str) -> Dict[str, bool]:
    base = dict(PERMISOS_POR_DEFECTO.get("SUPERVISOR" if rol == "ADMIN_INTERNO" else rol, PERMISOS_POR_DEFECTO["EMPLEADO"]))
    if rol == "ADMIN_INTERNO":
        base["clientes_facturacion"] = True
    if not permisos_json:
        return base
    try:
        guardados = json.loads(permisos_json)
        if isinstance(guardados, dict):
            for k in SECCIONES_PORTAL:
                if k in guardados:
                    base[k] = bool(guardados[k])
    except json.JSONDecodeError:
        pass
    if rol == "ADMIN":
        base["usuarios_permisos"] = True
    return base


def _row_a_usuario_dict(row) -> Dict[str, Any]:
    d = dict(row)
    d["permisos"] = parsear_permisos(d.get("permisos_json"), d["rol"])
    return d


def autenticar_usuario(username: str, password: str) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute(
        "SELECT * FROM usuarios WHERE lower(username) = lower(?) AND activo = 1",
        (username.strip(),),
    ).fetchone()
    if not row:
        conn.close()
        return None
    if not verify_password(password, row["password_hash"]):
        conn.close()
        return None
    row_dict = dict(row)
    if not (row_dict.get("password_visible") or "").strip():
        conn.execute(
            "UPDATE usuarios SET password_visible = ? WHERE id = ?",
            (password, row_dict["id"]),
        )
        conn.commit()
        row_dict["password_visible"] = password
    conn.close()
    row_dict["permisos"] = parsear_permisos(row_dict.get("permisos_json"), row_dict["rol"])
    return row_dict


def obtener_usuario_por_id(user_id: int) -> Optional[Dict[str, Any]]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM usuarios WHERE id = ? AND activo = 1", (user_id,)).fetchone()
    conn.close()
    return _row_a_usuario_dict(row) if row else None


def listar_usuarios() -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT u.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
        FROM usuarios u
        LEFT JOIN empleados e ON u.empleado_id = e.id
        ORDER BY u.rol, u.username
        """
    ).fetchall()
    conn.close()
    return [_row_a_usuario_dict(r) for r in rows]


def crear_usuario(
    username: str,
    password: str,
    nombre_completo: str,
    rol: str,
    empleado_id: Optional[int] = None,
    localidad_asignada: str = "Todas",
    permisos: Optional[Dict[str, bool]] = None,
) -> Tuple[bool, str]:
    username_clean = username.strip()
    if not username_clean or len(password) < 4:
        return False, "El nombre de usuario es obligatorio y la contraseña debe tener al menos 4 caracteres."

    permisos_final = dict(PERMISOS_POR_DEFECTO.get("SUPERVISOR" if rol == "ADMIN_INTERNO" else rol, PERMISOS_POR_DEFECTO["EMPLEADO"]))
    if permisos:
        for k in SECCIONES_PORTAL:
            if k in permisos:
                permisos_final[k] = bool(permisos[k])
    if rol == "ADMIN":
        permisos_final["usuarios_permisos"] = True

    conn = get_connection()
    existe = conn.execute("SELECT id FROM usuarios WHERE lower(username) = lower(?)", (username_clean,)).fetchone()
    if existe:
        conn.close()
        return False, f"El usuario '{username_clean}' ya existe."

    conn.execute(
        """
        INSERT INTO usuarios
        (username, password_hash, password_visible, nombre_completo, rol, empleado_id, localidad_asignada, permisos_json, activo, creado_en)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (
            username_clean,
            hash_password(password),
            password,
            nombre_completo.strip() or username_clean,
            rol,
            empleado_id,
            localidad_asignada.strip() or "Todas",
            json.dumps(permisos_final),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Usuario '{username_clean}' creado correctamente."


def actualizar_permisos_usuario(user_id: int, permisos: Dict[str, bool]) -> None:
    conn = get_connection()
    row = conn.execute("SELECT rol FROM usuarios WHERE id = ?", (user_id,)).fetchone()
    if row and row["rol"] == "ADMIN":
        permisos["usuarios_permisos"] = True
    conn.execute(
        "UPDATE usuarios SET permisos_json = ? WHERE id = ?",
        (json.dumps(permisos), user_id),
    )
    conn.commit()
    conn.close()


def actualizar_estado_usuario(user_id: int, activo: bool) -> None:
    conn = get_connection()
    conn.execute("UPDATE usuarios SET activo = ? WHERE id = ?", (int(activo), user_id))
    conn.commit()
    conn.close()


def cambiar_password_usuario(user_id: int, nueva_password: str) -> Tuple[bool, str]:
    if len(nueva_password) < 4:
        return False, "La contraseña debe tener al menos 4 caracteres."
    conn = get_connection()
    conn.execute(
        "UPDATE usuarios SET password_hash = ?, password_visible = ? WHERE id = ?",
        (hash_password(nueva_password), nueva_password, user_id),
    )
    conn.commit()
    conn.close()
    return True, "Contraseña actualizada."


def registrar_acceso_portal(usuario: Dict[str, Any]) -> None:
    ahora = datetime.now()
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO historial_accesos
        (usuario_id, username, name, localidad, date, time)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            usuario.get("id"),
            usuario.get("username", ""),
            usuario.get("nombre_completo", ""),
            usuario.get("localidad_asignada", "Todas"),
            ahora.strftime("%d/%m/%Y"),
            ahora.strftime("%I:%M %p").lstrip("0"),
        ),
    )
    conn.commit()
    conn.close()


def listar_historial_accesos(limite: int = 120) -> List[Dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT id, username, name, localidad, date, time
        FROM historial_accesos
        ORDER BY id DESC
        LIMIT ?
        """,
        (int(limite),),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def editar_usuario(
    user_id: int,
    username: str,
    nombre_completo: str,
    rol: str,
    empleado_id: Optional[int] = None,
    localidad_asignada: str = "Todas",
    actualizar_plantilla_permisos: bool = False,
) -> Tuple[bool, str]:
    nombre_clean = (nombre_completo or "").strip()
    if not nombre_clean:
        return False, "El nombre completo es obligatorio."
    if rol == "EMPLEADO" and empleado_id is None:
        return False, "Para el rol EMPLEADO debes vincular un perfil de vigilante."

    conn = get_connection()
    actual = conn.execute("SELECT * FROM usuarios WHERE id = ?", (int(user_id),)).fetchone()
    if not actual:
        conn.close()
        return False, "El usuario seleccionado no existe."

    if (actual["username"] or "").strip().lower() == "admin":
        username_clean = actual["username"]
    else:
        username_clean = generar_username_sugerido(nombre_clean)
    if not username_clean:
        conn.close()
        return False, "No se pudo generar el usuario a partir del nombre completo."

    dup = conn.execute(
        "SELECT id FROM usuarios WHERE lower(username) = lower(?) AND id != ?",
        (username_clean, int(user_id)),
    ).fetchone()
    if dup:
        conn.close()
        return False, f"Ya existe otra cuenta con el usuario '{username_clean}'."

    if actual["rol"] == "ADMIN" and rol != "ADMIN":
        otros_admins = conn.execute(
            "SELECT COUNT(*) FROM usuarios WHERE rol = 'ADMIN' AND activo = 1 AND id != ?",
            (int(user_id),),
        ).fetchone()[0]
        if otros_admins == 0:
            conn.close()
            return False, "No puedes cambiar el rol del único Administrador Principal activo."

    permisos_dict = parsear_permisos(actual["permisos_json"], actual["rol"])
    if actualizar_plantilla_permisos:
        permisos_dict = dict(
            PERMISOS_POR_DEFECTO.get(
                "SUPERVISOR" if rol == "ADMIN_INTERNO" else rol,
                PERMISOS_POR_DEFECTO["EMPLEADO"],
            )
        )
    if rol == "ADMIN":
        permisos_dict["usuarios_permisos"] = True

    conn.execute(
        """
        UPDATE usuarios
        SET username = ?, nombre_completo = ?, rol = ?, empleado_id = ?,
            localidad_asignada = ?, permisos_json = ?
        WHERE id = ?
        """,
        (
            username_clean,
            nombre_clean,
            rol,
            empleado_id,
            (localidad_asignada or "Todas").strip() or "Todas",
            json.dumps(permisos_dict),
            int(user_id),
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Usuario '{username_clean}' actualizado correctamente."


def eliminar_usuario(user_id: int, actor_user_id: Optional[int] = None) -> Tuple[bool, str]:
    if actor_user_id is not None and int(user_id) == int(actor_user_id):
        return False, "No puedes eliminar tu propia cuenta mientras tienes sesión activa."

    conn = get_connection()
    actual = conn.execute("SELECT id, username, rol FROM usuarios WHERE id = ?", (int(user_id),)).fetchone()
    if not actual:
        conn.close()
        return False, "El usuario ya no existe."

    if actual["rol"] == "ADMIN":
        otros_admins = conn.execute(
            "SELECT COUNT(*) FROM usuarios WHERE rol = 'ADMIN' AND activo = 1 AND id != ?",
            (int(user_id),),
        ).fetchone()[0]
        if otros_admins == 0:
            conn.close()
            return False, "No puedes eliminar al único Administrador Principal activo."

    # Preservar registros en historial_accesos desvinculando la clave foránea antes de borrar
    conn.execute("UPDATE historial_accesos SET usuario_id = NULL WHERE usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE notificaciones_generales SET remitente_usuario_id = NULL WHERE remitente_usuario_id = ?", (int(user_id),))
    conn.execute("DELETE FROM notificaciones_lecturas WHERE usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE incidencias_puesto SET usuario_reporta_id = NULL WHERE usuario_reporta_id = ?", (int(user_id),))
    conn.execute("UPDATE incidencias_puesto SET supervisor_usuario_id = NULL WHERE supervisor_usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE incidencias_puesto SET admin_interno_usuario_id = NULL WHERE admin_interno_usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE permisos_ausencias SET solicitado_por_usuario_id = NULL WHERE solicitado_por_usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE permisos_ausencias SET revisado_por_usuario_id = NULL WHERE revisado_por_usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE solicitudes_correccion_ponche SET solicitado_por_usuario_id = NULL WHERE solicitado_por_usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE solicitudes_correccion_ponche SET revisado_por_usuario_id = NULL WHERE revisado_por_usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE puestos_trabajo SET supervisor_usuario_id = NULL WHERE supervisor_usuario_id = ?", (int(user_id),))
    conn.execute("UPDATE faltas_disciplinarias SET supervisor_usuario_id = NULL WHERE supervisor_usuario_id = ?", (int(user_id),))
    conn.execute("DELETE FROM usuarios WHERE id = ?", (int(user_id),))
    conn.commit()
    conn.close()
    return True, f"Usuario '{actual['username']}' eliminado permanentemente."
