import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from datetime import datetime, timedelta

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(_BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "seguridad.db")
SELFIES_DIR = os.path.join(DATA_DIR, "selfies")
ACTAS_DIR = os.path.join(DATA_DIR, "actas_herramientas")
INCIDENCIAS_DIR = os.path.join(DATA_DIR, "incidencias")
DOCS_RRHH_DIR = os.path.join(DATA_DIR, "documentos_empleados")
DISCIPLINA_DIR = os.path.join(DATA_DIR, "evidencias_disciplina")


def get_connection() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(SELFIES_DIR, exist_ok=True)
    os.makedirs(ACTAS_DIR, exist_ok=True)
    os.makedirs(INCIDENCIAS_DIR, exist_ok=True)
    os.makedirs(DOCS_RRHH_DIR, exist_ok=True)
    os.makedirs(DISCIPLINA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _add_column_if_missing(cur: sqlite3.Cursor, table: str, column: str, definition: str) -> None:
    cols = {row["name"] for row in cur.execute(f"PRAGMA table_info({table})").fetchall()}
    if column not in cols:
        cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _hash_seed_password(password: str) -> str:
    salt_hex = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 120_000)
    return f"{salt_hex}${dk.hex()}"




def _verify_seed_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 120_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def _rellenar_claves_visibles_iniciales(conn: sqlite3.Connection) -> None:
    """
    Si una base de datos migrada de una versión anterior tiene `password_visible` vacío,
    verifica si la cuenta aún usa alguna de las contraseñas iniciales conocidas y la rellena.
    """
    candidatas_por_usuario = {
        "admin": ["admin123"],
        "contable": ["conta123"],
        "supervisor": ["super123"],
        "carlos": ["vig123"],
        "jorge": ["vig123"],
        "c.mendoza": ["vig123"],
        "j.ramirez": ["vig123"],
    }
    candidatas_generales = ["vig123", "admin123", "super123", "conta123"]
    cur = conn.cursor()
    rows = cur.execute(
        "SELECT id, username, password_hash, password_visible FROM usuarios "
        "WHERE password_visible IS NULL OR TRIM(password_visible) = ''"
    ).fetchall()
    for r in rows:
        uname = (r["username"] or "").strip().lower()
        probar = candidatas_por_usuario.get(uname, []) + [
            c for c in candidatas_generales if c not in candidatas_por_usuario.get(uname, [])
        ]
        for pwd in probar:
            if _verify_seed_password(pwd, r["password_hash"]):
                cur.execute("UPDATE usuarios SET password_visible = ? WHERE id = ?", (pwd, r["id"]))
                break



def _normalizar_usuarios_iniciales(conn: sqlite3.Connection) -> None:
    """
    Actualiza los usuarios demo antiguos ('carlos' -> 'C.Mendoza', 'jorge' -> 'J.Ramirez')
    si todavía conservan su login inicial y el nuevo nombre no existe.
    """
    renombres = [
        ("carlos", "Carlos Mendoza", "C.Mendoza"),
        ("jorge", "Jorge Ramírez", "J.Ramirez"),
    ]
    cur = conn.cursor()
    for old_u, expected_name, new_u in renombres:
        row_old = cur.execute(
            "SELECT id, nombre_completo FROM usuarios WHERE lower(username) = lower(?)",
            (old_u,),
        ).fetchone()
        if not row_old:
            continue
        if (row_old["nombre_completo"] or "").strip().lower() != expected_name.lower():
            continue
        existe_new = cur.execute(
            "SELECT id FROM usuarios WHERE lower(username) = lower(?)",
            (new_u,),
        ).fetchone()
        if not existe_new:
            cur.execute("UPDATE usuarios SET username = ? WHERE id = ?", (new_u, row_old["id"]))


def _asegurar_turnos_empleado_nullable(conn: sqlite3.Connection) -> None:
    """Migra turnos_programados en BDs existentes para permitir empleado_id NULL (plazas SIN_CUBRIR)."""
    cur = conn.cursor()
    row = cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='turnos_programados'").fetchone()
    if not row or not row["sql"]:
        return
    sql_def = row["sql"]
    cols_info = [r["name"] for r in cur.execute("PRAGMA table_info(turnos_programados)").fetchall()]
    necesita_recrear = "empleado_id INTEGER NOT NULL" in sql_def
    if not necesita_recrear:
        _add_column_if_missing(cur, "turnos_programados", "estado_asignacion", "TEXT NOT NULL DEFAULT 'ASIGNADO'")
        _add_column_if_missing(cur, "turnos_programados", "sustituye_a_empleado_id", "INTEGER")
        _add_column_if_missing(cur, "turnos_programados", "plaza_num", "INTEGER NOT NULL DEFAULT 1")
        return

    conn.execute("PRAGMA foreign_keys = OFF;")
    cur.executescript(
        """
        CREATE TABLE turnos_programados_v_ops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER,
            puesto_id INTEGER NOT NULL,
            fecha TEXT DEFAULT '',
            dias_semana TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
            hora_inicio TEXT NOT NULL DEFAULT '06:00',
            hora_fin TEXT NOT NULL DEFAULT '18:00',
            tipo_turno TEXT NOT NULL DEFAULT 'DIURNO',
            tolerancia_min INTEGER NOT NULL DEFAULT 15,
            requiere_gps INTEGER NOT NULL DEFAULT 1,
            notas TEXT DEFAULT '',
            activo INTEGER NOT NULL DEFAULT 1,
            creado_por TEXT DEFAULT '',
            estado_asignacion TEXT NOT NULL DEFAULT 'ASIGNADO',
            sustituye_a_empleado_id INTEGER,
            plaza_num INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id)
        );
        """
    )
    has_tt = "tipo_turno" in cols_info
    has_ea = "estado_asignacion" in cols_info
    has_su = "sustituye_a_empleado_id" in cols_info
    has_pl = "plaza_num" in cols_info
    sel_tt = "tipo_turno" if has_tt else "'DIURNO'"
    sel_ea = "estado_asignacion" if has_ea else "CASE WHEN empleado_id IS NULL THEN 'SIN_CUBRIR' ELSE 'ASIGNADO' END"
    sel_su = "sustituye_a_empleado_id" if has_su else "NULL"
    sel_pl = "plaza_num" if has_pl else "1"
    cur.execute(
        f"""
        INSERT INTO turnos_programados_v_ops
        (id, empleado_id, puesto_id, fecha, dias_semana, hora_inicio, hora_fin, tipo_turno,
         tolerancia_min, requiere_gps, notas, activo, creado_por, estado_asignacion, sustituye_a_empleado_id, plaza_num)
        SELECT id, empleado_id, puesto_id, fecha, dias_semana, hora_inicio, hora_fin, {sel_tt},
               tolerancia_min, requiere_gps, notas, activo, creado_por, {sel_ea}, {sel_su}, {sel_pl}
        FROM turnos_programados
        """
    )
    cur.execute("DROP TABLE turnos_programados;")
    cur.execute("ALTER TABLE turnos_programados_v_ops RENAME TO turnos_programados;")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


def _asegurar_rol_admin_interno(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    row = cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='usuarios'").fetchone()
    if not row or not row["sql"] or "ADMIN_INTERNO" in row["sql"]:
        return
    cols_info = [r["name"] for r in cur.execute("PRAGMA table_info(usuarios)").fetchall()]
    has_pwd_vis = "password_visible" in cols_info
    conn.execute("PRAGMA foreign_keys = OFF;")
    cur.executescript(
        """
        CREATE TABLE usuarios_v311 (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            password_visible TEXT,
            nombre_completo TEXT NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('ADMIN', 'ADMIN_INTERNO', 'CONTABLE', 'SUPERVISOR', 'EMPLEADO')),
            empleado_id INTEGER,
            localidad_asignada TEXT NOT NULL DEFAULT 'Todas',
            permisos_json TEXT NOT NULL,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );
        """
    )
    if has_pwd_vis:
        cur.execute(
            """
            INSERT INTO usuarios_v311
            (id, username, password_hash, password_visible, nombre_completo, rol, empleado_id, localidad_asignada, permisos_json, activo, creado_en)
            SELECT id, username, password_hash, password_visible, nombre_completo, rol, empleado_id, localidad_asignada, permisos_json, activo, creado_en
            FROM usuarios
            """
        )
    else:
        cur.execute(
            """
            INSERT INTO usuarios_v311
            (id, username, password_hash, password_visible, nombre_completo, rol, empleado_id, localidad_asignada, permisos_json, activo, creado_en)
            SELECT id, username, password_hash, NULL, nombre_completo, rol, empleado_id, localidad_asignada, permisos_json, activo, creado_en
            FROM usuarios
            """
        )
    cur.execute("DROP TABLE usuarios;")
    cur.execute("ALTER TABLE usuarios_v311 RENAME TO usuarios;")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.commit()


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS empresas_cliente (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            tarifa_hora_facturada REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS puestos_trabajo (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empresa_id INTEGER NOT NULL,
            nombre TEXT NOT NULL,
            localidad TEXT NOT NULL DEFAULT 'Sevilla',
            latitud REAL NOT NULL,
            longitud REAL NOT NULL,
            radio_metros REAL NOT NULL DEFAULT 80.0,
            codigo_qr TEXT NOT NULL UNIQUE,
            direccion TEXT DEFAULT '',
            contacto_nombre TEXT DEFAULT '',
            contacto_telefono TEXT DEFAULT '',
            horario_contratado TEXT DEFAULT '24 horas (06:00–18:00 / 18:00–06:00)',
            tipo_cobertura TEXT NOT NULL DEFAULT '24H_2X12',
            vigilantes_requeridos INTEGER NOT NULL DEFAULT 1,
            supervisor_usuario_id INTEGER,
            tarifa_cliente_hora REAL,
            fecha_inicio_servicio TEXT DEFAULT '',
            fecha_fin_servicio TEXT DEFAULT '',
            condiciones_particulares TEXT DEFAULT '',
            estado_servicio TEXT NOT NULL DEFAULT 'ACTIVO',
            FOREIGN KEY (empresa_id) REFERENCES empresas_cliente(id)
        );

        CREATE TABLE IF NOT EXISTS empleados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL,
            tarifa_hora_base REAL NOT NULL,
            telefono TEXT,
            telegram_chat_id TEXT,
            uid_rfid TEXT UNIQUE,
            antiguedad_meses REAL NOT NULL DEFAULT 6.0,
            distancia_domicilio_km REAL NOT NULL DEFAULT 10.0,
            activo INTEGER NOT NULL DEFAULT 1,
            cedula TEXT DEFAULT '',
            direccion TEXT DEFAULT '',
            contacto_emergencia_nombre TEXT DEFAULT '',
            contacto_emergencia_tel TEXT DEFAULT '',
            banco_nombre TEXT DEFAULT '',
            cuenta_bancaria TEXT DEFAULT '',
            tipo_cuenta_bancaria TEXT DEFAULT 'Corriente',
            cargo TEXT DEFAULT 'Vigilante de Seguridad',
            puesto_asignado_id INTEGER,
            tipo_contrato TEXT NOT NULL DEFAULT 'Indefinido',
            fecha_ingreso TEXT DEFAULT '',
            fecha_salida TEXT,
            estado_laboral TEXT NOT NULL DEFAULT 'Activo',
            motivo_salida TEXT DEFAULT '',
            foto_perfil_ruta TEXT,
            notas_rrhh TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            nombre_completo TEXT NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('ADMIN', 'ADMIN_INTERNO', 'CONTABLE', 'SUPERVISOR', 'EMPLEADO')),
            empleado_id INTEGER,
            localidad_asignada TEXT NOT NULL DEFAULT 'Todas',
            permisos_json TEXT NOT NULL,
            activo INTEGER NOT NULL DEFAULT 1,
            creado_en TEXT NOT NULL,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );

        CREATE TABLE IF NOT EXISTS fichajes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER NOT NULL,
            puesto_id INTEGER NOT NULL,
            entrada TEXT NOT NULL,
            salida TEXT,
            lat_entrada REAL NOT NULL,
            lon_entrada REAL NOT NULL,
            distancia_m REAL NOT NULL,
            en_geocerca INTEGER NOT NULL,
            foto_entrada TEXT,
            foto_salida TEXT,
            origen_marcaje TEXT NOT NULL DEFAULT 'APP_MOVIL',
            modo_red TEXT NOT NULL DEFAULT 'WIFI_CLIENTE',
            dispositivo_id TEXT,
            horas_ordinarias REAL DEFAULT 0.0,
            horas_extra REAL DEFAULT 0.0,
            horas_nocturnas REAL DEFAULT 0.0,
            pago_ordinario REAL DEFAULT 0.0,
            pago_extra REAL DEFAULT 0.0,
            pago_nocturno REAL DEFAULT 0.0,
            coste_laboral REAL DEFAULT 0.0,
            ingreso_facturado REAL DEFAULT 0.0,
            margen_neto REAL DEFAULT 0.0,
            estado TEXT NOT NULL DEFAULT 'ABIERTO',
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id)
        );

        CREATE TABLE IF NOT EXISTS faltas_disciplinarias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER NOT NULL,
            puesto_id INTEGER,
            fecha TEXT NOT NULL,
            tipo TEXT NOT NULL,
            gravedad TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            notificado INTEGER NOT NULL DEFAULT 0,
            codigo_acuse TEXT,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id)
        );

        
        CREATE TABLE IF NOT EXISTS facturas_emitidas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero_factura TEXT NOT NULL UNIQUE,
            empresa_cliente_id INTEGER NOT NULL,
            fecha_emision TEXT NOT NULL,
            concepto TEXT NOT NULL,
            horas_facturadas REAL NOT NULL,
            tarifa_hora REAL NOT NULL,
            subtotal REAL NOT NULL,
            iva_pct REAL NOT NULL DEFAULT 21.0,
            iva_importe REAL NOT NULL,
            total_factura REAL NOT NULL,
            moneda_codigo TEXT NOT NULL DEFAULT 'BASE_EUR',
            tasa_aplicada REAL NOT NULL DEFAULT 1.0,
            estado TEXT NOT NULL DEFAULT 'EMITIDA',
            FOREIGN KEY (empresa_cliente_id) REFERENCES empresas_cliente(id)
        );
    
        
        CREATE TABLE IF NOT EXISTS configuracion_sistema (
            clave TEXT PRIMARY KEY,
            valor TEXT NOT NULL
        );
    
        
        CREATE TABLE IF NOT EXISTS localidades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            descripcion TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS historial_accesos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            username TEXT NOT NULL,
            name TEXT NOT NULL,
            localidad TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS herramientas_personal (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL DEFAULT 'Radio y Comunicaciones',
            marca_modelo TEXT DEFAULT '',
            numero_serie TEXT DEFAULT '',
            cantidad_total INTEGER NOT NULL DEFAULT 1,
            cantidad_mantenimiento INTEGER NOT NULL DEFAULT 0,
            estado TEXT NOT NULL DEFAULT 'Disponible',
            empleado_id INTEGER,
            fecha_asignacion TEXT,
            notas TEXT DEFAULT '',
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );

        CREATE TABLE IF NOT EXISTS herramientas_asignaciones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            herramienta_id INTEGER NOT NULL,
            empleado_id INTEGER NOT NULL,
            cantidad INTEGER NOT NULL DEFAULT 1,
            fecha_asignacion TEXT NOT NULL,
            notas TEXT DEFAULT '',
            UNIQUE(herramienta_id, empleado_id),
            FOREIGN KEY (herramienta_id) REFERENCES herramientas_personal(id) ON DELETE CASCADE,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );



        CREATE TABLE IF NOT EXISTS actas_herramientas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_acta TEXT NOT NULL UNIQUE,
            empleado_id INTEGER NOT NULL,
            fecha_emision TEXT NOT NULL,
            herramientas_resumen TEXT NOT NULL,
            cantidad_herramientas INTEGER NOT NULL DEFAULT 0,
            observaciones TEXT DEFAULT '',
            estado TEXT NOT NULL DEFAULT 'PENDIENTE_FIRMA',
            archivo_firmado_ruta TEXT,
            archivo_firmado_nombre TEXT,
            fecha_carga_firma TEXT,
            registrado_por TEXT DEFAULT '',
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );

        CREATE TABLE IF NOT EXISTS tipos_infraccion (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            activo INTEGER NOT NULL DEFAULT 1
        );


        CREATE TABLE IF NOT EXISTS notificaciones_generales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            mensaje TEXT NOT NULL,
            prioridad TEXT NOT NULL DEFAULT 'Informativo',
            alcance TEXT NOT NULL DEFAULT 'TODOS',
            localidad_destino TEXT DEFAULT 'Todas',
            empleado_destino_id INTEGER,
            remitente_usuario_id INTEGER,
            remitente_nombre TEXT NOT NULL,
            remitente_rol TEXT NOT NULL,
            fecha_envio TEXT NOT NULL,
            activo INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (empleado_destino_id) REFERENCES empleados(id),
            FOREIGN KEY (remitente_usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS notificaciones_lecturas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            notificacion_id INTEGER NOT NULL,
            usuario_id INTEGER NOT NULL,
            fecha_lectura TEXT NOT NULL,
            UNIQUE(notificacion_id, usuario_id),
            FOREIGN KEY (notificacion_id) REFERENCES notificaciones_generales(id) ON DELETE CASCADE,
            FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS incidencias_puesto (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER NOT NULL,
            usuario_reporta_id INTEGER,
            puesto_id INTEGER NOT NULL,
            fecha_incidencia TEXT NOT NULL,
            fecha_reporte TEXT NOT NULL,
            categoria TEXT NOT NULL DEFAULT 'Novedad de Turno / Relevo',
            gravedad TEXT NOT NULL DEFAULT 'Media',
            titulo TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            evidencia_ruta TEXT,
            estado TEXT NOT NULL DEFAULT 'ABIERTA',
            recibido_supervisor INTEGER NOT NULL DEFAULT 0,
            supervisor_usuario_id INTEGER,
            supervisor_nombre TEXT,
            supervisor_fecha TEXT,
            supervisor_nota TEXT DEFAULT '',
            recibido_admin_interno INTEGER NOT NULL DEFAULT 0,
            admin_interno_usuario_id INTEGER,
            admin_interno_nombre TEXT,
            admin_interno_fecha TEXT,
            admin_interno_nota TEXT DEFAULT '',
            fecha_resolucion TEXT,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (usuario_reporta_id) REFERENCES usuarios(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id),
            FOREIGN KEY (supervisor_usuario_id) REFERENCES usuarios(id),
            FOREIGN KEY (admin_interno_usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS permisos_ausencias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER NOT NULL,
            solicitado_por_usuario_id INTEGER,
            tipo_permiso TEXT NOT NULL,
            fecha_inicio TEXT NOT NULL,
            fecha_fin TEXT NOT NULL,
            dias_totales INTEGER NOT NULL DEFAULT 1,
            motivo TEXT NOT NULL DEFAULT '',
            origen TEXT NOT NULL DEFAULT 'SOLICITUD_VIGILANTE',
            estado TEXT NOT NULL DEFAULT 'PENDIENTE',
            fecha_solicitud TEXT NOT NULL,
            revisado_por_usuario_id INTEGER,
            revisado_por_nombre TEXT,
            revisado_por_rol TEXT,
            fecha_revision TEXT,
            comentario_revision TEXT DEFAULT '',
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (solicitado_por_usuario_id) REFERENCES usuarios(id),
            FOREIGN KEY (revisado_por_usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS documentos_empleado (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER NOT NULL,
            tipo_documento TEXT NOT NULL DEFAULT 'Otro',
            titulo TEXT NOT NULL,
            fecha_emision TEXT DEFAULT '',
            fecha_vencimiento TEXT DEFAULT '',
            archivo_ruta TEXT NOT NULL,
            archivo_nombre TEXT NOT NULL,
            notas TEXT DEFAULT '',
            subido_por TEXT DEFAULT '',
            fecha_carga TEXT NOT NULL,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );

        CREATE TABLE IF NOT EXISTS historial_salarios_puestos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER NOT NULL,
            fecha_cambio TEXT NOT NULL,
            tipo_evento TEXT NOT NULL DEFAULT 'Ajuste salarial / Puesto',
            tarifa_anterior REAL,
            tarifa_nueva REAL,
            cargo_anterior TEXT DEFAULT '',
            cargo_nuevo TEXT DEFAULT '',
            puesto_anterior TEXT DEFAULT '',
            puesto_nuevo TEXT DEFAULT '',
            tipo_contrato TEXT DEFAULT '',
            motivo TEXT DEFAULT '',
            registrado_por TEXT DEFAULT '',
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );

        CREATE TABLE IF NOT EXISTS turnos_programados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER,
            puesto_id INTEGER NOT NULL,
            fecha TEXT DEFAULT '',
            dias_semana TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
            hora_inicio TEXT NOT NULL DEFAULT '06:00',
            hora_fin TEXT NOT NULL DEFAULT '18:00',
            tipo_turno TEXT NOT NULL DEFAULT 'DIURNO',
            tolerancia_min INTEGER NOT NULL DEFAULT 15,
            requiere_gps INTEGER NOT NULL DEFAULT 1,
            notas TEXT DEFAULT '',
            activo INTEGER NOT NULL DEFAULT 1,
            creado_por TEXT DEFAULT '',
            estado_asignacion TEXT NOT NULL DEFAULT 'ASIGNADO',
            sustituye_a_empleado_id INTEGER,
            plaza_num INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id)
        );

        CREATE TABLE IF NOT EXISTS fichajes_descansos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fichaje_id INTEGER NOT NULL,
            inicio TEXT NOT NULL,
            fin TEXT,
            duracion_min INTEGER NOT NULL DEFAULT 0,
            tipo TEXT NOT NULL DEFAULT 'Descanso',
            FOREIGN KEY (fichaje_id) REFERENCES fichajes(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS solicitudes_correccion_ponche (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fichaje_id INTEGER,
            empleado_id INTEGER NOT NULL,
            puesto_id INTEGER NOT NULL,
            tipo_solicitud TEXT NOT NULL DEFAULT 'Corregir horario',
            entrada_propuesta TEXT NOT NULL,
            salida_propuesta TEXT,
            descanso_min_propuesto INTEGER NOT NULL DEFAULT 0,
            motivo TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'PENDIENTE',
            solicitado_por_usuario_id INTEGER,
            solicitado_por_nombre TEXT DEFAULT '',
            fecha_solicitud TEXT NOT NULL,
            revisado_por_usuario_id INTEGER,
            revisado_por_nombre TEXT DEFAULT '',
            fecha_revision TEXT,
            nota_revision TEXT DEFAULT '',
            FOREIGN KEY (fichaje_id) REFERENCES fichajes(id) ON DELETE SET NULL,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id)
        );

        CREATE TABLE IF NOT EXISTS alertas_ausencia_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            turno_programado_id INTEGER NOT NULL,
            empleado_id INTEGER NOT NULL,
            puesto_id INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            hora_esperada TEXT NOT NULL,
            tolerancia_min INTEGER NOT NULL DEFAULT 15,
            detectada_en TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'ACTIVA',
            notificada_telegram INTEGER NOT NULL DEFAULT 0,
            atendida_por TEXT DEFAULT '',
            fecha_atencion TEXT,
            nota TEXT DEFAULT '',
            UNIQUE(turno_programado_id, fecha),
            FOREIGN KEY (turno_programado_id) REFERENCES turnos_programados(id) ON DELETE CASCADE,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id)
        );

        CREATE TABLE IF NOT EXISTS nominas_corridas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            periodo_clave TEXT NOT NULL,
            periodo_nombre TEXT NOT NULL,
            fecha_inicio TEXT NOT NULL,
            fecha_fin TEXT NOT NULL,
            frecuencia TEXT NOT NULL DEFAULT 'Mensual',
            moneda_codigo TEXT NOT NULL DEFAULT 'EUR',
            tasa_aplicada REAL NOT NULL DEFAULT 1.0,
            perfil_legal TEXT NOT NULL DEFAULT 'ES',
            total_empleados INTEGER NOT NULL DEFAULT 0,
            total_bruto REAL NOT NULL DEFAULT 0.0,
            total_aportes_empresa REAL NOT NULL DEFAULT 0.0,
            total_coste_empresa REAL NOT NULL DEFAULT 0.0,
            total_deducciones REAL NOT NULL DEFAULT 0.0,
            total_neto REAL NOT NULL DEFAULT 0.0,
            estado TEXT NOT NULL DEFAULT 'COMPLETADA',
            asistencia_revisada INTEGER NOT NULL DEFAULT 0,
            pagos_extra_revisados INTEGER NOT NULL DEFAULT 0,
            revisado_por TEXT DEFAULT '',
            fecha_creacion TEXT NOT NULL,
            fecha_cierre TEXT,
            notas TEXT DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS nominas_detalle (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nomina_id INTEGER NOT NULL,
            empleado_id INTEGER NOT NULL,
            dias_trabajados INTEGER NOT NULL DEFAULT 0,
            horas_ordinarias REAL NOT NULL DEFAULT 0.0,
            horas_extra REAL NOT NULL DEFAULT 0.0,
            horas_nocturnas REAL NOT NULL DEFAULT 0.0,
            sueldo_base REAL NOT NULL DEFAULT 0.0,
            pago_horas_extra REAL NOT NULL DEFAULT 0.0,
            recargo_nocturno REAL NOT NULL DEFAULT 0.0,
            bonificaciones REAL NOT NULL DEFAULT 0.0,
            total_devengado REAL NOT NULL DEFAULT 0.0,
            deduccion_ss_afp REAL NOT NULL DEFAULT 0.0,
            deduccion_salud_sfs REAL NOT NULL DEFAULT 0.0,
            deduccion_isr_irpf REAL NOT NULL DEFAULT 0.0,
            otras_deducciones_legales REAL NOT NULL DEFAULT 0.0,
            descuentos_autorizados REAL NOT NULL DEFAULT 0.0,
            descuento_anticipos REAL NOT NULL DEFAULT 0.0,
            descuento_prestamos REAL NOT NULL DEFAULT 0.0,
            total_deducciones REAL NOT NULL DEFAULT 0.0,
            aporte_patronal REAL NOT NULL DEFAULT 0.0,
            salario_neto REAL NOT NULL DEFAULT 0.0,
            comprobante_generado INTEGER NOT NULL DEFAULT 1,
            banco_snapshot TEXT DEFAULT '',
            cuenta_snapshot TEXT DEFAULT '',
            FOREIGN KEY (nomina_id) REFERENCES nominas_corridas(id) ON DELETE CASCADE,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );

        CREATE TABLE IF NOT EXISTS nomina_novedades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            empleado_id INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('BONIFICACION', 'DESCUENTO')),
            concepto TEXT NOT NULL,
            monto_eur REAL NOT NULL DEFAULT 0.0,
            estado TEXT NOT NULL DEFAULT 'PENDIENTE',
            nomina_id INTEGER,
            motivo TEXT DEFAULT '',
            registrado_por TEXT DEFAULT '',
            aprobado_por TEXT DEFAULT '',
            fecha_registro TEXT NOT NULL,
            FOREIGN KEY (empleado_id) REFERENCES empleados(id),
            FOREIGN KEY (nomina_id) REFERENCES nominas_corridas(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS anticipos_prestamos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            empleado_id INTEGER NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('ANTICIPO', 'PRESTAMO')),
            monto_total_eur REAL NOT NULL DEFAULT 0.0,
            num_cuotas INTEGER NOT NULL DEFAULT 1,
            cuota_fija_eur REAL NOT NULL DEFAULT 0.0,
            monto_pagado_eur REAL NOT NULL DEFAULT 0.0,
            saldo_pendiente_eur REAL NOT NULL DEFAULT 0.0,
            fecha_solicitud TEXT NOT NULL,
            fecha_aprobacion TEXT,
            estado TEXT NOT NULL DEFAULT 'PENDIENTE',
            motivo TEXT DEFAULT '',
            solicitado_por TEXT DEFAULT '',
            aprobado_por TEXT DEFAULT '',
            nota_aprobacion TEXT DEFAULT '',
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );

        CREATE TABLE IF NOT EXISTS anticipos_prestamos_movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            anticipo_id INTEGER NOT NULL,
            nomina_id INTEGER,
            fecha TEXT NOT NULL,
            monto_eur REAL NOT NULL DEFAULT 0.0,
            saldo_resultante_eur REAL NOT NULL DEFAULT 0.0,
            nota TEXT DEFAULT '',
            registrado_por TEXT DEFAULT '',
            FOREIGN KEY (anticipo_id) REFERENCES anticipos_prestamos(id) ON DELETE CASCADE,
            FOREIGN KEY (nomina_id) REFERENCES nominas_corridas(id) ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS cumplimiento_legal_pagos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            periodo_clave TEXT NOT NULL,
            concepto TEXT NOT NULL,
            etiqueta TEXT NOT NULL,
            monto_eur REAL NOT NULL DEFAULT 0.0,
            estado TEXT NOT NULL DEFAULT 'PENDIENTE',
            fecha_pago TEXT,
            referencia TEXT DEFAULT '',
            actualizado_por TEXT DEFAULT '',
            UNIQUE(periodo_clave, concepto)
        );

        CREATE TABLE IF NOT EXISTS notificaciones_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            falta_id INTEGER,
            empleado_id INTEGER NOT NULL,
            canal TEXT NOT NULL,
            destino TEXT,
            mensaje TEXT NOT NULL,
            estado TEXT NOT NULL,
            detalle_respuesta TEXT,
            fecha TEXT NOT NULL,
            FOREIGN KEY (falta_id) REFERENCES faltas_disciplinarias(id),
            FOREIGN KEY (empleado_id) REFERENCES empleados(id)
        );
        """
    )



    # Migraciones automáticas desde v1 / v2 sin pérdida de datos
    _add_column_if_missing(cur, "puestos_trabajo", "localidad", "TEXT NOT NULL DEFAULT 'Sevilla'")
    _add_column_if_missing(cur, "puestos_trabajo", "direccion", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "puestos_trabajo", "contacto_nombre", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "puestos_trabajo", "contacto_telefono", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "puestos_trabajo", "horario_contratado", "TEXT DEFAULT '24 horas (06:00–18:00 / 18:00–06:00)'")
    _add_column_if_missing(cur, "puestos_trabajo", "tipo_cobertura", "TEXT NOT NULL DEFAULT '24H_2X12'")
    _add_column_if_missing(cur, "puestos_trabajo", "vigilantes_requeridos", "INTEGER NOT NULL DEFAULT 1")
    _add_column_if_missing(cur, "puestos_trabajo", "supervisor_usuario_id", "INTEGER")
    _add_column_if_missing(cur, "puestos_trabajo", "tarifa_cliente_hora", "REAL")
    _add_column_if_missing(cur, "puestos_trabajo", "fecha_inicio_servicio", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "puestos_trabajo", "fecha_fin_servicio", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "puestos_trabajo", "condiciones_particulares", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "puestos_trabajo", "estado_servicio", "TEXT NOT NULL DEFAULT 'ACTIVO'")
    _add_column_if_missing(cur, "empleados", "telegram_chat_id", "TEXT")
    _add_column_if_missing(cur, "empleados", "uid_rfid", "TEXT")
    _add_column_if_missing(cur, "empleados", "antiguedad_meses", "REAL NOT NULL DEFAULT 6.0")
    _add_column_if_missing(cur, "empleados", "distancia_domicilio_km", "REAL NOT NULL DEFAULT 10.0")

    _add_column_if_missing(cur, "fichajes", "foto_entrada", "TEXT")
    _add_column_if_missing(cur, "fichajes", "foto_salida", "TEXT")
    _add_column_if_missing(cur, "fichajes", "origen_marcaje", "TEXT NOT NULL DEFAULT 'APP_MOVIL'")
    _add_column_if_missing(cur, "fichajes", "modo_red", "TEXT NOT NULL DEFAULT 'WIFI_CLIENTE'")
    _add_column_if_missing(cur, "fichajes", "dispositivo_id", "TEXT")
    _add_column_if_missing(cur, "fichajes", "pago_ordinario", "REAL DEFAULT 0.0")
    _add_column_if_missing(cur, "fichajes", "pago_extra", "REAL DEFAULT 0.0")
    _add_column_if_missing(cur, "fichajes", "pago_nocturno", "REAL DEFAULT 0.0")
    _add_column_if_missing(cur, "fichajes", "minutos_descanso", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(cur, "fichajes", "minutos_tardanza", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(cur, "fichajes", "turno_programado_id", "INTEGER")
    _add_column_if_missing(cur, "fichajes", "corregido_por", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "fichajes", "motivo_correccion", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "turnos_programados", "tipo_turno", "TEXT NOT NULL DEFAULT 'DIURNO'")
    cur.execute(
        """
        UPDATE turnos_programados
        SET tipo_turno = 'NOCTURNO'
        WHERE (tipo_turno IS NULL OR TRIM(tipo_turno) = '' OR tipo_turno = 'DIURNO')
          AND (
              CAST(substr(hora_inicio, 1, 2) AS INTEGER) >= 18
              OR CAST(substr(hora_inicio, 1, 2) AS INTEGER) < 6
              OR hora_fin <= hora_inicio
          )
        """
    )

    _add_column_if_missing(cur, "faltas_disciplinarias", "codigo_acuse", "TEXT")
    _add_column_if_missing(cur, "faltas_disciplinarias", "fecha_registro", "TEXT")
    _add_column_if_missing(cur, "usuarios", "password_visible", "TEXT")
    _add_column_if_missing(cur, "incidencias_puesto", "fecha_resolucion", "TEXT")
    _add_column_if_missing(cur, "herramientas_personal", "cantidad_total", "INTEGER NOT NULL DEFAULT 1")
    _add_column_if_missing(cur, "herramientas_personal", "cantidad_mantenimiento", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(cur, "facturas_emitidas", "moneda_codigo", "TEXT NOT NULL DEFAULT 'BASE_EUR'")
    _add_column_if_missing(cur, "facturas_emitidas", "tasa_aplicada", "REAL NOT NULL DEFAULT 1.0")
    _add_column_if_missing(cur, "empleados", "cedula", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "direccion", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "contacto_emergencia_nombre", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "contacto_emergencia_tel", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "banco_nombre", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "cuenta_bancaria", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "tipo_cuenta_bancaria", "TEXT DEFAULT 'Corriente'")
    _add_column_if_missing(cur, "empleados", "cargo", "TEXT DEFAULT 'Vigilante de Seguridad'")
    _add_column_if_missing(cur, "empleados", "puesto_asignado_id", "INTEGER")
    _add_column_if_missing(cur, "empleados", "tipo_contrato", "TEXT NOT NULL DEFAULT 'Indefinido'")
    _add_column_if_missing(cur, "empleados", "fecha_ingreso", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "fecha_salida", "TEXT")
    _add_column_if_missing(cur, "empleados", "estado_laboral", "TEXT NOT NULL DEFAULT 'Activo'")
    _add_column_if_missing(cur, "empleados", "motivo_salida", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "empleados", "foto_perfil_ruta", "TEXT")
    _add_column_if_missing(cur, "empleados", "notas_rrhh", "TEXT DEFAULT ''")

    # Sembrar datos maestros si está vacía
    if cur.execute("SELECT COUNT(*) FROM empresas_cliente").fetchone()[0] == 0:
        cur.executemany(
            "INSERT INTO empresas_cliente (nombre, tarifa_hora_facturada) VALUES (?, ?)",
            [
                ("SecurCorp Logística", 18.50),
                ("Vigilancia Integral Sur", 20.00),
                ("Blindaje Industrial S.A.", 17.00),
            ],
        )

        cur.executemany(
            """
            INSERT INTO puestos_trabajo
            (empresa_id, nombre, localidad, latitud, longitud, radio_metros, codigo_qr)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (1, "Garita Norte - Parque Logístico", "Sevilla", 37.389100, -5.984500, 80.0, "QR-LOG-01"),
                (2, "Acceso Principal - Torre Empresarial", "Córdoba", 37.888200, -4.779400, 60.0, "QR-TOR-02"),
                (3, "Planta Sur - Control de Camiones", "Rute", 37.326400, -4.369500, 100.0, "QR-PLA-03"),
            ],
        )

        cur.executemany(
            """
            INSERT INTO empleados
            (codigo, nombre, tarifa_hora_base, telefono, telegram_chat_id, uid_rfid, antiguedad_meses, distancia_domicilio_km)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("VIG-001", "Carlos Mendoza", 10.50, "+34600111222", "", "RFID-A1B2C301", 26.0, 7.5),
                ("VIG-002", "Lucía Navarro", 11.00, "+34600333444", "", "RFID-A1B2C302", 34.0, 5.0),
                ("VIG-003", "Jorge Ramírez", 10.00, "+34600555666", "", "RFID-A1B2C303", 3.5, 34.0),
                ("VIG-004", "Elena Morales", 10.80, "+34600777888", "", "RFID-A1B2C304", 14.0, 15.0),
                ("VIG-005", "Raúl Domínguez", 10.20, "+34600999000", "", "RFID-A1B2C305", 2.0, 29.5),
            ],
        )

        ahora = datetime.now().replace(minute=0, second=0, microsecond=0)

        def _row_turno(emp_id, puesto_id, ent, sal, lat, lon, dist, geo, orig, red, disp, ho, he, hn, tarifa_b, tarifa_f, est="CERRADO"):
            p_ord = round(ho * tarifa_b, 2)
            p_ext = round(he * tarifa_b * 1.35, 2)
            p_noc = round(hn * tarifa_b * 0.25, 2)
            coste = round(p_ord + p_ext + p_noc, 2)
            ing = round((ho + he) * tarifa_f, 2)
            margen = round(ing - coste, 2)
            return (
                emp_id, puesto_id, ent.isoformat(timespec="seconds"),
                sal.isoformat(timespec="seconds") if sal else None,
                lat, lon, dist, geo, orig, red, disp,
                ho, he, hn, p_ord, p_ext, p_noc, coste, ing, margen, est,
            )

        turnos_demo = [
            # Carlos (Sevilla - 10.50€/h)
            _row_turno(1, 1, ahora - timedelta(days=2, hours=10), ahora - timedelta(days=2, hours=2), 37.38915, -5.98452, 4.0, 1, "HARDWARE_RFID", "WIFI_CLIENTE", "GARITA-SEV-01", 8.0, 0.0, 0.0, 10.50, 18.50),
            _row_turno(1, 1, ahora - timedelta(days=5, hours=12), ahora - timedelta(days=5, hours=2), 37.38912, -5.98450, 1.5, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-SEV-01", 8.0, 2.0, 4.0, 10.50, 18.50),
            _row_turno(1, 2, ahora - timedelta(days=8, hours=11), ahora - timedelta(days=8, hours=1), 37.88820, -4.77940, 2.0, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-COR-02", 8.0, 2.0, 2.0, 10.50, 20.00),
            # Lucía (Córdoba - 11.00€/h) + 1 turno actualmente ABIERTO para el Monitor en Vivo
            _row_turno(2, 2, ahora - timedelta(days=1, hours=10), ahora - timedelta(days=1, hours=2), 37.88821, -4.77938, 2.1, 1, "HARDWARE_RFID", "WIFI_CLIENTE", "GARITA-COR-02", 8.0, 0.0, 0.0, 11.00, 20.00),
            _row_turno(2, 2, ahora - timedelta(days=4, hours=10), ahora - timedelta(days=4, hours=2), 37.88820, -4.77940, 0.5, 1, "HARDWARE_RFID", "WIFI_CLIENTE", "GARITA-COR-02", 8.0, 0.0, 0.0, 11.00, 20.00),
            (2, 2, (ahora - timedelta(hours=3)).isoformat(timespec="seconds"), None, 37.88820, -4.77940, 0.0, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-COR-02", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "ABIERTO"),
            # Jorge (Rute/Sevilla/Córdoba - 10.00€/h - alto riesgo ML)
            _row_turno(3, 3, ahora - timedelta(days=1, hours=14), ahora - timedelta(days=1, hours=2), 37.32800, -4.36950, 189.0, 0, "APP_MOVIL", "MOVIL_DATOS", None, 8.0, 4.0, 6.0, 10.00, 17.00),
            _row_turno(3, 1, ahora - timedelta(days=3, hours=14), ahora - timedelta(days=3, hours=2), 37.38920, -5.98460, 14.0, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-SEV-01", 8.0, 4.0, 8.0, 10.00, 18.50),
            _row_turno(3, 2, ahora - timedelta(days=6, hours=13), ahora - timedelta(days=6, hours=1), 37.89020, -4.77940, 222.0, 0, "APP_MOVIL", "MOVIL_DATOS", None, 8.0, 4.0, 6.0, 10.00, 20.00),
            _row_turno(3, 3, ahora - timedelta(days=9, hours=14), ahora - timedelta(days=9, hours=2), 37.32645, -4.36952, 6.2, 1, "HARDWARE_RFID", "OFFLINE_SYNC", "GARITA-RUT-03", 8.0, 4.0, 8.0, 10.00, 17.00),
            _row_turno(3, 1, ahora - timedelta(days=12, hours=14), ahora - timedelta(days=12, hours=2), 37.38910, -5.98450, 1.0, 1, "HARDWARE_RFID", "WIFI_CLIENTE", "GARITA-SEV-01", 8.0, 4.0, 6.0, 10.00, 18.50),
            _row_turno(3, 3, ahora - timedelta(days=15, hours=14), ahora - timedelta(days=15, hours=2), 37.32640, -4.36950, 2.0, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-RUT-03", 8.0, 4.0, 8.0, 10.00, 17.00),
            # Elena (Sevilla - 10.80€/h)
            _row_turno(4, 1, ahora - timedelta(days=3, hours=11), ahora - timedelta(days=3, hours=1), 37.38908, -5.98448, 3.2, 1, "HARDWARE_RFID", "WIFI_CLIENTE", "GARITA-SEV-01", 8.0, 2.0, 4.0, 10.80, 18.50),
            _row_turno(4, 2, ahora - timedelta(days=7, hours=11), ahora - timedelta(days=7, hours=1), 37.88822, -4.77941, 2.4, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-COR-02", 8.0, 2.0, 4.0, 10.80, 20.00),
            # Raúl (Rute - 10.20€/h - alto riesgo ML) + turno ABIERTO en Rute vía 4G
            _row_turno(5, 3, ahora - timedelta(days=2, hours=14), ahora - timedelta(days=2, hours=2), 37.32645, -4.36955, 7.1, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-RUT-03", 8.0, 4.0, 8.0, 10.20, 17.00),
            _row_turno(5, 2, ahora - timedelta(days=5, hours=14), ahora - timedelta(days=5, hours=2), 37.88825, -4.77945, 7.0, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-COR-02", 8.0, 4.0, 8.0, 10.20, 20.00),
            _row_turno(5, 3, ahora - timedelta(days=8, hours=14), ahora - timedelta(days=8, hours=2), 37.32640, -4.36950, 1.5, 1, "HARDWARE_RFID", "OFFLINE_SYNC", "GARITA-RUT-03", 8.0, 4.0, 8.0, 10.20, 17.00),
            (5, 3, (ahora - timedelta(hours=2)).isoformat(timespec="seconds"), None, 37.32640, -4.36950, 0.0, 1, "HARDWARE_RFID", "4G_AUTONOMO", "GARITA-RUT-03", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "ABIERTO"),
        ]

        cur.executemany(
            """
            INSERT INTO fichajes
            (empleado_id, puesto_id, entrada, salida, lat_entrada, lon_entrada, distancia_m,
             en_geocerca, origen_marcaje, modo_red, dispositivo_id, horas_ordinarias, horas_extra,
             horas_nocturnas, pago_ordinario, pago_extra, pago_nocturno, coste_laboral,
             ingreso_facturado, margen_neto, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            turnos_demo,
        )

        cur.executemany(
            """
            INSERT INTO faltas_disciplinarias
            (empleado_id, puesto_id, fecha, tipo, gravedad, descripcion, notificado, codigo_acuse)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    3, 3, (ahora - timedelta(days=1, hours=14)).isoformat(timespec="seconds"),
                    "Marcaje fuera de geocerca", "Grave",
                    "Intento de fichaje a 189.0 m del perímetro permitido (máx. 100 m).",
                    1, "ACK-DEMO01",
                ),
                (
                    3, 2, (ahora - timedelta(days=6, hours=13)).isoformat(timespec="seconds"),
                    "Marcaje fuera de geocerca", "Grave",
                    "Intento de fichaje a 222.0 m del perímetro permitido (máx. 60 m).",
                    1, "ACK-DEMO02",
                ),
                (
                    1, 1, (ahora - timedelta(days=9, hours=8)).isoformat(timespec="seconds"),
                    "Llegada tardía", "Leve",
                    "Retraso de 12 minutos en relevo de Garita Norte.",
                    1, "ACK-DEMO03",
                ),
                (
                    5, 3, (ahora - timedelta(days=4, hours=7)).isoformat(timespec="seconds"),
                    "Uniforme incompleto", "Leve",
                    "Sin chaleco reflectante durante control de camiones.",
                    1, "ACK-DEMO04",
                ),
            ],
        )

    # Sembrar usuarios iniciales si la tabla usuarios está vacía (también aplica al migrar desde v2)
    if cur.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
        ahora_iso = datetime.now().isoformat(timespec="seconds")
        perm_admin = json.dumps({
            "control_operaciones": True, "monitor_garitas": True, "mi_portal_horas": True, "mis_faltas": True, "notificaciones_vigilante": True, "enviar_notificaciones": True, "reportar_incidencia": True, "solicitar_permiso": True, "gestion_incidencias": True, "disponibilidad_permisos": True,
            "marcaje_movil": True, "dashboard_costes": True, "prediccion_ml": True,
            "gestion_faltas": True, "hardware_rfid": True, "usuarios_permisos": True,
        })
        perm_super = json.dumps({
            "control_operaciones": True, "monitor_garitas": True, "mi_portal_horas": False, "mis_faltas": False, "notificaciones_vigilante": False, "enviar_notificaciones": True, "reportar_incidencia": False, "solicitar_permiso": False, "gestion_incidencias": True, "disponibilidad_permisos": True,
            "marcaje_movil": True, "dashboard_costes": False, "prediccion_ml": True,
            "gestion_faltas": True, "hardware_rfid": True, "usuarios_permisos": False,
        })
        perm_emp = json.dumps({
            "monitor_garitas": False, "mi_portal_horas": True, "mis_faltas": True, "notificaciones_vigilante": True, "enviar_notificaciones": False, "reportar_incidencia": True, "solicitar_permiso": True, "gestion_incidencias": False, "disponibilidad_permisos": False,
            "marcaje_movil": True, "dashboard_costes": False, "prediccion_ml": False,
            "gestion_faltas": False, "hardware_rfid": False, "usuarios_permisos": False,
        })

        emp1 = cur.execute("SELECT id FROM empleados WHERE codigo = 'VIG-001'").fetchone()
        emp3 = cur.execute("SELECT id FROM empleados WHERE codigo = 'VIG-003'").fetchone()

        perm_contable = json.dumps({
            "control_operaciones": True, "monitor_garitas": False, "marcaje_movil": False, "mi_portal_horas": False,
            "mis_faltas": False, "control_personal": True, "prediccion_ml": False,
            "finanzas_contabilidad": True, "dashboard_costes": True, "gestion_faltas": False,
            "hardware_rfid": False, "usuarios_permisos": False,
        })
        usuarios_seed = [
            ("admin", _hash_seed_password("admin123"), "admin123", "Administrador General", "ADMIN", None, "Todas", perm_admin, 1, ahora_iso),
            ("contable", _hash_seed_password("conta123"), "conta123", "Contadora General", "CONTABLE", None, "Todas", perm_contable, 1, ahora_iso),
            ("supervisor", _hash_seed_password("super123"), "super123", "Supervisor de Operaciones", "SUPERVISOR", None, "Todas", perm_super, 1, ahora_iso),
        ]
        if emp1:
            usuarios_seed.append(
                ("C.Mendoza", _hash_seed_password("vig123"), "vig123", "Carlos Mendoza", "EMPLEADO", emp1["id"], "Sevilla", perm_emp, 1, ahora_iso)
            )
        if emp3:
            usuarios_seed.append(
                ("J.Ramirez", _hash_seed_password("vig123"), "vig123", "Jorge Ramírez", "EMPLEADO", emp3["id"], "Rute", perm_emp, 1, ahora_iso)
            )

        cur.executemany(
            """
            INSERT INTO usuarios
            (username, password_hash, password_visible, nombre_completo, rol, empleado_id, localidad_asignada, permisos_json, activo, creado_en)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            usuarios_seed,
        )

    # Rellenar desglose de pagos en registros migrados de v1/v2 si estaban en 0
    cur.execute(
        """
        UPDATE fichajes
        SET pago_ordinario = ROUND(horas_ordinarias * (SELECT tarifa_hora_base FROM empleados WHERE empleados.id = fichajes.empleado_id), 2),
            pago_extra = ROUND(horas_extra * (SELECT tarifa_hora_base FROM empleados WHERE empleados.id = fichajes.empleado_id) * 1.35, 2),
            pago_nocturno = ROUND(horas_nocturnas * (SELECT tarifa_hora_base FROM empleados WHERE empleados.id = fichajes.empleado_id) * 0.25, 2)
        WHERE estado = 'CERRADO' AND (pago_ordinario = 0 AND coste_laboral > 0)
        """
    )


    cur.executemany(
        "INSERT OR IGNORE INTO configuracion_sistema (clave, valor) VALUES (?, ?)",
        [
            ("moneda_codigo", "EUR"),
            ("tasa_moneda", "1.0"),
            ("moneda_sec_activa", "1"),
            ("jornada_std", "12.0"),
            ("factor_extra", "1.35"),
            ("plus_noche", "0.25"),
            ("telegram_bot_token", ""),
            ("exigir_selfie_movil", "0"),
            ("habilitar_descansos", "0"),
            ("tolerancia_ausencia_min", "15"),
            ("telegram_chat_alertas", ""),
            ("nomina_perfil_legal", "ES"),
            ("pct_ded_afp_ss", "6.35"),
            ("pct_ded_sfs_salud", "0.0"),
            ("pct_ded_isr_irpf", "12.0"),
            ("nomina_usar_escala_isr_rd", "0"),
            ("pct_ded_otras_legales", "0.0"),
            ("pct_aporte_patronal", "30.0"),
        ],
    )

    # Inicializar moneda secundaria y tasa coherente según la moneda principal ya guardada
    _cfg_act = dict(cur.execute("SELECT clave, valor FROM configuracion_sistema").fetchall())
    _m_prin = _cfg_act.get("moneda_codigo", "EUR")
    if "moneda_sec_codigo" not in _cfg_act:
        _m_sec_def = "EUR" if _m_prin == "USD" else "USD"
        cur.execute(
            "INSERT OR IGNORE INTO configuracion_sistema (clave, valor) VALUES ('moneda_sec_codigo', ?)",
            (_m_sec_def,),
        )
        _cfg_act["moneda_sec_codigo"] = _m_sec_def
    if "tasa_sec_a_principal" not in _cfg_act:
        _ref_eur = {"EUR": 1.0, "USD": 1.08, "DOP": 64.50, "MXN": 21.80, "COP": 4750.0, "GBP": 0.83}
        _m_sec = _cfg_act.get("moneda_sec_codigo", "USD")
        _t_def_par = round(_ref_eur.get(_m_prin, 1.0) / _ref_eur.get(_m_sec, 1.08), 4)
        cur.execute(
            "INSERT OR IGNORE INTO configuracion_sistema (clave, valor) VALUES ('tasa_sec_a_principal', ?)",
            (str(_t_def_par),),
        )


    ya_seed_loc = cur.execute(
        "SELECT valor FROM configuracion_sistema WHERE clave = 'localidades_seed_v1'"
    ).fetchone()
    if not ya_seed_loc:
        if cur.execute("SELECT COUNT(*) FROM localidades").fetchone()[0] == 0:
            cur.executemany(
                "INSERT OR IGNORE INTO localidades (nombre, descripcion) VALUES (?, ?)",
                [
                    ("Sevilla", "Zona operativa Sevilla y parque logístico"),
                    ("Córdoba", "Zona operativa Córdoba capital y entorno"),
                    ("Rute", "Zona operativa Rute y planta sur"),
                ],
            )
        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('localidades_seed_v1', '1')"
        )

    if cur.execute("SELECT COUNT(*) FROM herramientas_personal").fetchone()[0] == 0:
        emp_ids = [r["id"] for r in cur.execute("SELECT id FROM empleados ORDER BY id LIMIT 2").fetchall()]
        e1_id = emp_ids[0] if len(emp_ids) >= 1 else None
        e2_id = emp_ids[1] if len(emp_ids) >= 2 else None
        cur.executemany(
            """
            INSERT INTO herramientas_personal
            (codigo, nombre, categoria, marca_modelo, numero_serie, cantidad_total, cantidad_mantenimiento, estado, empleado_id, fecha_asignacion, notas)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                ("HER-001", "Radio Portátil UHF", "Radio y Comunicaciones", "Motorola DP1400", "RAD-9901", 6, 0, "Parcial" if e1_id else "Disponible", e1_id, "2026-12-10" if e1_id else None, "Con cargador de base"),
                ("HER-002", "Bastón Policial Extensible", "Defensa y Protección", "ASP 21\"", "BAS-4410", 5, 0, "Parcial" if e2_id else "Disponible", e2_id, "2026-12-10" if e2_id else None, "Funda rígida cinturón"),
                ("HER-003", "Teléfono Corporativo Garita", "Telefonía y Movilidad", "Samsung Galaxy A15", "TEL-7721", 3, 0, "Disponible", None, None, "Línea datos corporativa"),
                ("HER-004", "Linterna LED Alta Potencia", "Iluminación y Ronda", "Ledlenser P7R", "LIN-3082", 8, 0, "Disponible", None, None, "Batería recargable USB"),
            ],
        )

    # Migración única e idempotente de herramientas individuales -> inventario con cantidades y tabla herramientas_asignaciones
    ya_mig_herr = cur.execute(
        "SELECT valor FROM configuracion_sistema WHERE clave = 'herramientas_stock_v2'"
    ).fetchone()
    if not ya_mig_herr:
        cur.execute("UPDATE herramientas_personal SET cantidad_total = 1 WHERE cantidad_total IS NULL OR cantidad_total < 1")
        cur.execute("UPDATE herramientas_personal SET cantidad_mantenimiento = 0 WHERE cantidad_mantenimiento IS NULL OR cantidad_mantenimiento < 0")
        rows_h_mig = cur.execute(
            "SELECT id, estado, empleado_id, fecha_asignacion, cantidad_total, notas FROM herramientas_personal"
        ).fetchall()
        hoy_str_mig = datetime.now().strftime("%Y-%m-%d")
        for rh in rows_h_mig:
            if rh["estado"] == "Mantenimiento":
                cur.execute(
                    "UPDATE herramientas_personal SET cantidad_mantenimiento = ?, empleado_id = NULL WHERE id = ?",
                    (max(1, int(rh["cantidad_total"] or 1)), rh["id"]),
                )
            elif rh["empleado_id"] is not None:
                cur.execute(
                    """
                    INSERT OR IGNORE INTO herramientas_asignaciones
                    (herramienta_id, empleado_id, cantidad, fecha_asignacion, notas)
                    VALUES (?, ?, 1, ?, ?)
                    """,
                    (rh["id"], rh["empleado_id"], rh["fecha_asignacion"] or hoy_str_mig, rh["notas"] or ""),
                )
        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('herramientas_stock_v2', '1')"
        )





    ya_seed_inf = cur.execute(
        "SELECT valor FROM configuracion_sistema WHERE clave = 'tipos_infraccion_seed_v1'"
    ).fetchone()
    if not ya_seed_inf:
        if cur.execute("SELECT COUNT(*) FROM tipos_infraccion").fetchone()[0] == 0:
            cur.executemany(
                "INSERT OR IGNORE INTO tipos_infraccion (nombre, activo) VALUES (?, 1)",
                [
                    ("Llegada tardía",),
                    ("Uniforme incompleto",),
                    ("Uso indebido del teléfono",),
                    ("Abandono temporal de puesto",),
                    ("Omisión de ronda",),
                    ("Dormido en servicio",),
                ],
            )
        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('tipos_infraccion_seed_v1', '1')"
        )

    cur.execute(
        "UPDATE faltas_disciplinarias SET fecha_registro = fecha WHERE fecha_registro IS NULL OR TRIM(fecha_registro) = ''"
    )

    # Migración única e idempotente de RRHH (expedientes iniciales, historial salarial y permiso CONTABLE)
    ya_mig_rrhh = cur.execute(
        "SELECT valor FROM configuracion_sistema WHERE clave = 'rrhh_expediente_v1'"
    ).fetchone()
    if not ya_mig_rrhh:
        hoy_dt_r = datetime.now()
        puestos_rows_r = cur.execute("SELECT id, nombre FROM puestos_trabajo ORDER BY id").fetchall()
        puestos_ids_r = [r["id"] for r in puestos_rows_r]
        puestos_nom_map = {r["id"]: r["nombre"] for r in puestos_rows_r}

        demo_rrhh = {
            "VIG-001": ("001-1245789-3", "Av. La Palmera 42, Sevilla", "María Mendoza", "+34611222333", "Banco Popular", "ES76-2100-0813-6101-2345-6789", "Corriente", "Vigilante de Seguridad", "Indefinido", 0),
            "VIG-002": ("001-2389104-7", "C/ Cruz Conde 18, Córdoba", "Pedro Navarro", "+34611444555", "Banreservas", "ES91-0049-1500-0512-3456-7892", "Ahorro", "Jefa de Turno / Vigilante", "Indefinido", 1),
            "VIG-003": ("402-3491820-1", "C/ Fresno 9, Rute", "Ana Ramírez", "+34611666777", "BHD", "ES14-0182-2370-4202-0155-9012", "Ahorro", "Vigilante de Ronda", "Temporal", 2),
            "VIG-004": ("001-9981234-5", "Av. Eduardo Dato 55, Sevilla", "Luis Morales", "+34611888999", "Banco Popular", "ES22-2100-0418-4012-3456-7801", "Corriente", "Vigilante de Seguridad", "Fijo", 0),
            "VIG-005": ("402-7745123-9", "C/ Málaga 12, Rute", "Sofía Domínguez", "+34611000111", "Banreservas", "ES60-0049-0001-5025-1111-2233", "Ahorro", "Vigilante de Acceso", "Por servicios", 2),
        }

        emps_r = cur.execute("SELECT * FROM empleados ORDER BY id").fetchall()
        for er in emps_r:
            cod_e = er["codigo"]
            meses_ant = float(er["antiguedad_meses"] or 6.0)
            f_ing_est = (hoy_dt_r - timedelta(days=int(round(meses_ant * 30.4)))).strftime("%Y-%m-%d")
            est_lab = "Desvinculado" if int(er["activo"] or 0) == 0 else (er["estado_laboral"] or "Activo")

            if cod_e in demo_rrhh:
                ced, direc, c_nom, c_tel, b_nom, c_cta, c_tip, cargo_d, t_con, p_idx = demo_rrhh[cod_e]
                p_asig_id = puestos_ids_r[p_idx] if p_idx < len(puestos_ids_r) else (puestos_ids_r[0] if puestos_ids_r else None)
                cur.execute(
                    """
                    UPDATE empleados
                    SET cedula = CASE WHEN TRIM(COALESCE(cedula, '')) = '' THEN ? ELSE cedula END,
                        direccion = CASE WHEN TRIM(COALESCE(direccion, '')) = '' THEN ? ELSE direccion END,
                        contacto_emergencia_nombre = CASE WHEN TRIM(COALESCE(contacto_emergencia_nombre, '')) = '' THEN ? ELSE contacto_emergencia_nombre END,
                        contacto_emergencia_tel = CASE WHEN TRIM(COALESCE(contacto_emergencia_tel, '')) = '' THEN ? ELSE contacto_emergencia_tel END,
                        banco_nombre = CASE WHEN TRIM(COALESCE(banco_nombre, '')) = '' THEN ? ELSE banco_nombre END,
                        cuenta_bancaria = CASE WHEN TRIM(COALESCE(cuenta_bancaria, '')) = '' THEN ? ELSE cuenta_bancaria END,
                        tipo_cuenta_bancaria = CASE WHEN TRIM(COALESCE(tipo_cuenta_bancaria, '')) = '' THEN ? ELSE tipo_cuenta_bancaria END,
                        cargo = CASE WHEN TRIM(COALESCE(cargo, '')) = '' THEN ? ELSE cargo END,
                        tipo_contrato = CASE WHEN TRIM(COALESCE(tipo_contrato, '')) = '' THEN ? ELSE tipo_contrato END,
                        puesto_asignado_id = COALESCE(puesto_asignado_id, ?),
                        fecha_ingreso = CASE WHEN TRIM(COALESCE(fecha_ingreso, '')) = '' THEN ? ELSE fecha_ingreso END,
                        estado_laboral = ?
                    WHERE id = ?
                    """,
                    (ced, direc, c_nom, c_tel, b_nom, c_cta, c_tip, cargo_d, t_con, p_asig_id, f_ing_est, est_lab, er["id"]),
                )
            else:
                cur.execute(
                    """
                    UPDATE empleados
                    SET fecha_ingreso = CASE WHEN TRIM(COALESCE(fecha_ingreso, '')) = '' THEN ? ELSE fecha_ingreso END,
                        cargo = CASE WHEN TRIM(COALESCE(cargo, '')) = '' THEN 'Vigilante de Seguridad' ELSE cargo END,
                        tipo_contrato = CASE WHEN TRIM(COALESCE(tipo_contrato, '')) = '' THEN 'Indefinido' ELSE tipo_contrato END,
                        estado_laboral = ?
                    WHERE id = ?
                    """,
                    (f_ing_est, est_lab, er["id"]),
                )

            # Crear registro inicial de contratación en historial_salarios_puestos si no existe
            n_hist = cur.execute(
                "SELECT COUNT(*) FROM historial_salarios_puestos WHERE empleado_id = ?",
                (er["id"],),
            ).fetchone()[0]
            if n_hist == 0:
                er_upd = cur.execute("SELECT * FROM empleados WHERE id = ?", (er["id"],)).fetchone()
                p_nom_ini = puestos_nom_map.get(er_upd["puesto_asignado_id"], "Sin puesto fijo")
                cur.execute(
                    """
                    INSERT INTO historial_salarios_puestos
                    (empleado_id, fecha_cambio, tipo_evento, tarifa_anterior, tarifa_nueva,
                     cargo_anterior, cargo_nuevo, puesto_anterior, puesto_nuevo, tipo_contrato, motivo, registrado_por)
                    VALUES (?, ?, 'Contratación', ?, ?, '', ?, '', ?, ?, 'Alta inicial en el sistema', 'sistema')
                    """,
                    (
                        er_upd["id"],
                        er_upd["fecha_ingreso"] or f_ing_est,
                        float(er_upd["tarifa_hora_base"]),
                        float(er_upd["tarifa_hora_base"]),
                        er_upd["cargo"] or "Vigilante de Seguridad",
                        p_nom_ini,
                        er_upd["tipo_contrato"] or "Indefinido",
                    ),
                )

        # Habilitar acceso de consulta a RRHH para cuentas CONTABLE existentes
        contas_r = cur.execute("SELECT id, permisos_json FROM usuarios WHERE rol = 'CONTABLE'").fetchall()
        for uc in contas_r:
            try:
                p_dict = json.loads(uc["permisos_json"]) if uc["permisos_json"] else {}
            except Exception:
                p_dict = {}
            if isinstance(p_dict, dict):
                p_dict["control_personal"] = True
                cur.execute(
                    "UPDATE usuarios SET permisos_json = ? WHERE id = ?",
                    (json.dumps(p_dict), uc["id"]),
                )

        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('rrhh_expediente_v1', '1')"
        )

    # Migración única e idempotente para Control de Asistencia y Ponche
    ya_mig_asist = cur.execute(
        "SELECT valor FROM configuracion_sistema WHERE clave = 'asistencia_ponche_v1'"
    ).fetchone()
    if not ya_mig_asist:
        if cur.execute("SELECT COUNT(*) FROM turnos_programados").fetchone()[0] == 0:
            emps_a = cur.execute("SELECT id, codigo, puesto_asignado_id FROM empleados WHERE activo = 1 ORDER BY id").fetchall()
            puestos_a = [r["id"] for r in cur.execute("SELECT id FROM puestos_trabajo ORDER BY id").fetchall()]
            if emps_a and puestos_a:
                horarios_demo = [
                    ("06:00", "18:00", "0,1,2,3,4,5", 15, "Turno diurno estándar"),
                    ("07:00", "19:00", "0,1,2,3,4,5", 15, "Control de acceso principal"),
                    ("18:00", "06:00", "0,1,2,3,4,5,6", 15, "Turno nocturno planta"),
                    ("08:00", "20:00", "0,1,2,3,4", 15, "Turno administrativo / ronda"),
                    ("20:00", "08:00", "0,1,2,3,4,5,6", 15, "Turno nocturno camiones"),
                ]
                for idx_e, er_a in enumerate(emps_a):
                    h_ini, h_fin, d_sem, tol_m, nota_t = horarios_demo[idx_e % len(horarios_demo)]
                    pid_t = er_a["puesto_asignado_id"] if er_a["puesto_asignado_id"] in puestos_a else puestos_a[idx_e % len(puestos_a)]
                    t_tipo_d = "NOCTURNO" if (int(h_ini[:2]) >= 18 or int(h_ini[:2]) < 6 or h_fin <= h_ini) else "DIURNO"
                    cur.execute(
                        """
                        INSERT INTO turnos_programados
                        (empleado_id, puesto_id, fecha, dias_semana, hora_inicio, hora_fin, tipo_turno, tolerancia_min, requiere_gps, notas, activo, creado_por)
                        VALUES (?, ?, '', ?, ?, ?, ?, ?, 1, ?, 1, 'sistema')
                        """,
                        (er_a["id"], pid_t, d_sem, h_ini, h_fin, t_tipo_d, tol_m, nota_t),
                    )

        # Habilitar acceso al ponche para vigilantes ya creados (conservando mi_portal_horas)
        emps_u = cur.execute("SELECT id, permisos_json FROM usuarios WHERE rol = 'EMPLEADO'").fetchall()
        for ue in emps_u:
            try:
                p_d = json.loads(ue["permisos_json"]) if ue["permisos_json"] else {}
            except Exception:
                p_d = {}
            if isinstance(p_d, dict):
                p_d["marcaje_movil"] = True
                p_d["mi_portal_horas"] = True
                cur.execute(
                    "UPDATE usuarios SET permisos_json = ? WHERE id = ?",
                    (json.dumps(p_d), ue["id"]),
                )

        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('asistencia_ponche_v1', '1')"
        )

    _asegurar_turnos_empleado_nullable(conn)

    # Migración única e idempotente para Control de Operaciones (Puestos, Servicios y Cobertura 24/7)
    ya_mig_ops = cur.execute(
        "SELECT valor FROM configuracion_sistema WHERE clave = 'control_operaciones_v1'"
    ).fetchone()
    if not ya_mig_ops:
        sup_row = cur.execute(
            "SELECT id FROM usuarios WHERE rol IN ('SUPERVISOR', 'ADMIN_INTERNO', 'ADMIN') AND activo = 1 "
            "ORDER BY CASE WHEN rol = 'SUPERVISOR' THEN 0 WHEN rol = 'ADMIN_INTERNO' THEN 1 ELSE 2 END, id ASC LIMIT 1"
        ).fetchone()
        sup_def_id = int(sup_row["id"]) if sup_row else None
        hoy_ops = datetime.now().date()
        f_ini_def = (hoy_ops - timedelta(days=90)).isoformat()
        f_fin_def = (hoy_ops + timedelta(days=275)).isoformat()

        demo_puestos_ops = {
            "QR-LOG-01": (
                "Polígono Industrial La Isla, Nave 14, Sevilla",
                "Roberto Castillo (Jefe Logística)", "+34 612 345 101",
                "24 horas (06:00–18:00 / 18:00–06:00)", "24H_2X12", 1,
                "Control estricto de camiones, registro de precintos y rondas perimetrales cada 2 horas."
            ),
            "QR-TOR-02": (
                "Av. República Argentina 28, Córdoba",
                "Patricia Vega (Directora Operaciones)", "+34 612 345 202",
                "24 horas (06:00–18:00 / 18:00–06:00)", "24H_2X12", 1,
                "Uniforme formal completo, acreditación de visitantes en recepción y custodia de llaves."
            ),
            "QR-PLA-03": (
                "Ctra. Lucena-Rute km 4.2, Rute, Córdoba",
                "Fernando Ruiz (Gerente Planta)", "+34 612 345 303",
                "24 horas (06:00–18:00 / 18:00–06:00)", "24H_2X12", 1,
                "Verificación de báscula, chaleco reflectante obligatorio y reporte de relevo con foto."
            ),
        }

        p_rows_o = cur.execute(
            "SELECT p.id, p.codigo_qr, p.direccion, p.tarifa_cliente_hora, e.tarifa_hora_facturada "
            "FROM puestos_trabajo p JOIN empresas_cliente e ON p.empresa_id = e.id"
        ).fetchall()
        for pr_o in p_rows_o:
            qr_k = pr_o["codigo_qr"]
            if qr_k in demo_puestos_ops:
                dire, cnom, ctel, hcon, tcob, vreq, cond = demo_puestos_ops[qr_k]
                cur.execute(
                    """
                    UPDATE puestos_trabajo
                    SET direccion = CASE WHEN TRIM(COALESCE(direccion, '')) = '' THEN ? ELSE direccion END,
                        contacto_nombre = CASE WHEN TRIM(COALESCE(contacto_nombre, '')) = '' THEN ? ELSE contacto_nombre END,
                        contacto_telefono = CASE WHEN TRIM(COALESCE(contacto_telefono, '')) = '' THEN ? ELSE contacto_telefono END,
                        horario_contratado = CASE WHEN TRIM(COALESCE(horario_contratado, '')) = '' THEN ? ELSE horario_contratado END,
                        tipo_cobertura = CASE WHEN TRIM(COALESCE(tipo_cobertura, '')) = '' THEN ? ELSE tipo_cobertura END,
                        vigilantes_requeridos = COALESCE(NULLIF(vigilantes_requeridos, 0), ?),
                        supervisor_usuario_id = COALESCE(supervisor_usuario_id, ?),
                        tarifa_cliente_hora = COALESCE(NULLIF(tarifa_cliente_hora, 0), ?),
                        fecha_inicio_servicio = CASE WHEN TRIM(COALESCE(fecha_inicio_servicio, '')) = '' THEN ? ELSE fecha_inicio_servicio END,
                        fecha_fin_servicio = CASE WHEN TRIM(COALESCE(fecha_fin_servicio, '')) = '' THEN ? ELSE fecha_fin_servicio END,
                        condiciones_particulares = CASE WHEN TRIM(COALESCE(condiciones_particulares, '')) = '' THEN ? ELSE condiciones_particulares END,
                        estado_servicio = CASE WHEN TRIM(COALESCE(estado_servicio, '')) = '' THEN 'ACTIVO' ELSE estado_servicio END
                    WHERE id = ?
                    """,
                    (dire, cnom, ctel, hcon, tcob, vreq, sup_def_id, float(pr_o["tarifa_hora_facturada"]), f_ini_def, f_fin_def, cond, pr_o["id"]),
                )
            else:
                cur.execute(
                    """
                    UPDATE puestos_trabajo
                    SET supervisor_usuario_id = COALESCE(supervisor_usuario_id, ?),
                        tarifa_cliente_hora = COALESCE(NULLIF(tarifa_cliente_hora, 0), ?),
                        fecha_inicio_servicio = CASE WHEN TRIM(COALESCE(fecha_inicio_servicio, '')) = '' THEN ? ELSE fecha_inicio_servicio END,
                        fecha_fin_servicio = CASE WHEN TRIM(COALESCE(fecha_fin_servicio, '')) = '' THEN ? ELSE fecha_fin_servicio END,
                        estado_servicio = CASE WHEN TRIM(COALESCE(estado_servicio, '')) = '' THEN 'ACTIVO' ELSE estado_servicio END
                    WHERE id = ?
                    """,
                    (sup_def_id, float(pr_o["tarifa_hora_facturada"]), f_ini_def, f_fin_def, pr_o["id"]),
                )

        # Habilitar permiso control_operaciones en usuarios ADMIN, ADMIN_INTERNO, SUPERVISOR y CONTABLE existentes
        u_ops = cur.execute("SELECT id, rol, permisos_json FROM usuarios").fetchall()
        for uo in u_ops:
            try:
                p_u = json.loads(uo["permisos_json"]) if uo["permisos_json"] else {}
            except Exception:
                p_u = {}
            if isinstance(p_u, dict):
                p_u["control_operaciones"] = uo["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR", "CONTABLE")
                cur.execute("UPDATE usuarios SET permisos_json = ? WHERE id = ?", (json.dumps(p_u), uo["id"]))

        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('control_operaciones_v1', '1')"
        )

    # Migración única e idempotente para Gestión de Nómina, Anticipos/Préstamos y Comprobantes
    ya_mig_nom = cur.execute(
        "SELECT valor FROM configuracion_sistema WHERE clave = 'nomina_pagos_v1'"
    ).fetchone()
    if not ya_mig_nom:
        _m_p_now = cur.execute("SELECT valor FROM configuracion_sistema WHERE clave = 'moneda_codigo'").fetchone()
        if _m_p_now and str(_m_p_now["valor"]).upper() == "DOP":
            cur.executemany(
                "INSERT INTO configuracion_sistema (clave, valor) VALUES (?, ?) "
                "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
                [
                    ("nomina_perfil_legal", "RD"),
                    ("pct_ded_afp_ss", "2.87"),
                    ("pct_ded_sfs_salud", "3.04"),
                    ("pct_ded_isr_irpf", "0.0"),
                    ("nomina_usar_escala_isr_rd", "1"),
                    ("pct_ded_otras_legales", "0.0"),
                    ("pct_aporte_patronal", "16.29"),
                ],
            )

        emps_n = cur.execute("SELECT id, codigo, nombre, banco_nombre, cuenta_bancaria FROM empleados WHERE activo = 1 ORDER BY id").fetchall()
        hoy_n = datetime.now()
        if emps_n and cur.execute("SELECT COUNT(*) FROM anticipos_prestamos").fetchone()[0] == 0:
            e1 = emps_n[0]
            cur.execute(
                """
                INSERT INTO anticipos_prestamos
                (codigo, empleado_id, tipo, monto_total_eur, num_cuotas, cuota_fija_eur,
                 monto_pagado_eur, saldo_pendiente_eur, fecha_solicitud, fecha_aprobacion,
                 estado, motivo, solicitado_por, aprobado_por, nota_aprobacion)
                VALUES (?, ?, 'ANTICIPO', 77.52, 2, 38.76, 0.0, 77.52, ?, ?, 'APROBADO',
                        'Adelanto de salario para gastos familiares (2 cuotas)', ?, 'Administrador General',
                        'Aprobado para descuento en 2 nóminas consecutivas')
                """,
                (
                    f"ANT-{hoy_n.strftime('%Y%m')}-001",
                    e1["id"],
                    (hoy_n - timedelta(days=4)).isoformat(timespec="seconds"),
                    (hoy_n - timedelta(days=3)).isoformat(timespec="seconds"),
                    e1["nombre"],
                ),
            )
            if len(emps_n) > 2:
                e3 = emps_n[2]
                cur.execute(
                    """
                    INSERT INTO anticipos_prestamos
                    (codigo, empleado_id, tipo, monto_total_eur, num_cuotas, cuota_fija_eur,
                     monto_pagado_eur, saldo_pendiente_eur, fecha_solicitud, fecha_aprobacion,
                     estado, motivo, solicitado_por, aprobado_por, nota_aprobacion)
                    VALUES (?, ?, 'PRESTAMO', 180.00, 4, 45.00, 45.00, 135.00, ?, ?, 'APROBADO',
                            'Préstamo personal de emergencia (4 cuotas)', ?, 'Administrador General',
                            '1.ª cuota descontada el mes anterior')
                    """,
                    (
                        f"PRE-{hoy_n.strftime('%Y%m')}-002",
                        e3["id"],
                        (hoy_n - timedelta(days=25)).isoformat(timespec="seconds"),
                        (hoy_n - timedelta(days=24)).isoformat(timespec="seconds"),
                        e3["nombre"],
                    ),
                )

        if emps_n and cur.execute("SELECT COUNT(*) FROM nomina_novedades").fetchone()[0] == 0:
            cur.execute(
                """
                INSERT INTO nomina_novedades
                (empleado_id, fecha, tipo, concepto, monto_eur, estado, motivo, registrado_por, aprobado_por, fecha_registro)
                VALUES (?, ?, 'BONIFICACION', 'Bono de puntualidad y asistencia perfecta', 35.00, 'APROBADA',
                        'Cero tardanzas durante el período', 'admin', 'Administrador General', ?)
                """,
                (emps_n[0]["id"], hoy_n.date().isoformat(), hoy_n.isoformat(timespec="seconds")),
            )

        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('nomina_pagos_v1', '1')"
        )


    # ------------------------------------------------------------------
    # MÓDULO 6: GESTIÓN DE CLIENTES Y FACTURACIÓN (CRM/ERP)
    # ------------------------------------------------------------------
    cols_cli = {r["name"] for r in cur.execute("PRAGMA table_info(empresas_cliente)").fetchall()}
    nuevas_cols_cli = [
        ("razon_social", "TEXT DEFAULT ''"),
        ("rnc_cif", "TEXT DEFAULT ''"),
        ("direccion_fiscal", "TEXT DEFAULT ''"),
        ("email_facturacion", "TEXT DEFAULT ''"),
        ("telefono", "TEXT DEFAULT ''"),
        ("contacto_facturacion", "TEXT DEFAULT ''"),
        ("dia_facturacion", "INTEGER DEFAULT 1"),
        ("dias_credito", "INTEGER DEFAULT 30"),
        ("moneda_preferida", "TEXT DEFAULT 'DOP'"),
        ("iva_defecto", "REAL DEFAULT 18.0"),
        ("estado", "TEXT DEFAULT 'ACTIVO'"),
        ("fecha_alta", "TEXT DEFAULT ''"),
        ("notas", "TEXT DEFAULT ''"),
    ]
    for col_n, col_t in nuevas_cols_cli:
        if col_n not in cols_cli:
            cur.execute(f"ALTER TABLE empresas_cliente ADD COLUMN {col_n} {col_t}")

    cols_fac = {r["name"] for r in cur.execute("PRAGMA table_info(facturas_emitidas)").fetchall()}
    nuevas_cols_fac = [
        ("fecha_vencimiento", "TEXT DEFAULT ''"),
        ("monto_pagado", "REAL DEFAULT 0.0"),
        ("saldo_pendiente", "REAL DEFAULT 0.0"),
        ("periodo_clave", "TEXT DEFAULT ''"),
        ("contrato_id", "INTEGER"),
        ("origen", "TEXT DEFAULT 'MANUAL'"),
        ("notas", "TEXT DEFAULT ''"),
    ]
    for col_n, col_t in nuevas_cols_fac:
        if col_n not in cols_fac:
            cur.execute(f"ALTER TABLE facturas_emitidas ADD COLUMN {col_n} {col_t}")

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS contratos_clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            empresa_cliente_id INTEGER NOT NULL,
            titulo TEXT NOT NULL,
            modalidad_cobro TEXT NOT NULL DEFAULT 'HORAS_REALES',
            tarifa_acordada_eur REAL NOT NULL DEFAULT 18.0,
            horas_mensuales_base REAL NOT NULL DEFAULT 720.0,
            monto_mensual_fijo_eur REAL NOT NULL DEFAULT 0.0,
            dia_facturacion INTEGER NOT NULL DEFAULT 1,
            dias_credito INTEGER NOT NULL DEFAULT 30,
            iva_pct REAL NOT NULL DEFAULT 18.0,
            fecha_inicio TEXT NOT NULL,
            fecha_fin TEXT NOT NULL,
            estado TEXT NOT NULL DEFAULT 'ACEPTADO',
            notas TEXT DEFAULT '',
            creado_por TEXT DEFAULT 'admin',
            fecha_creacion TEXT NOT NULL,
            FOREIGN KEY (empresa_cliente_id) REFERENCES empresas_cliente(id)
        );

        CREATE TABLE IF NOT EXISTS pagos_clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            referencia TEXT NOT NULL,
            factura_id INTEGER NOT NULL,
            empresa_cliente_id INTEGER NOT NULL,
            fecha_pago TEXT NOT NULL,
            monto_recibido REAL NOT NULL,
            moneda_codigo TEXT NOT NULL DEFAULT 'DOP',
            tasa_aplicada REAL NOT NULL DEFAULT 1.0,
            metodo_pago TEXT NOT NULL DEFAULT 'Transferencia Bancaria',
            notas TEXT DEFAULT '',
            registrado_por TEXT DEFAULT 'admin',
            fecha_registro TEXT NOT NULL,
            FOREIGN KEY (factura_id) REFERENCES facturas_emitidas(id),
            FOREIGN KEY (empresa_cliente_id) REFERENCES empresas_cliente(id)
        );

        CREATE TABLE IF NOT EXISTS reclamaciones_clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            empresa_cliente_id INTEGER NOT NULL,
            factura_id INTEGER,
            fecha_reclamacion TEXT NOT NULL,
            tipo TEXT NOT NULL DEFAULT 'Reclamación de Pago',
            canal TEXT NOT NULL DEFAULT 'WhatsApp',
            estado TEXT NOT NULL DEFAULT 'ABIERTA',
            responsable TEXT DEFAULT '',
            descripcion TEXT NOT NULL,
            proxima_accion TEXT DEFAULT '',
            fecha_resolucion TEXT,
            FOREIGN KEY (empresa_cliente_id) REFERENCES empresas_cliente(id),
            FOREIGN KEY (factura_id) REFERENCES facturas_emitidas(id)
        );
        """
    )

    # Normalizar facturas antiguas (estado EMITIDA -> IMPAGA y calcular vencimiento/saldo si falta)
    facs_old = cur.execute(
        "SELECT id, fecha_emision, fecha_vencimiento, total_factura, monto_pagado, saldo_pendiente, estado FROM facturas_emitidas"
    ).fetchall()
    for fo in facs_old:
        est_o = str(fo["estado"] or "IMPAGA").upper()
        if est_o == "EMITIDA":
            est_o = "IMPAGA"
        fv_o = str(fo["fecha_vencimiento"] or "").strip()
        if not fv_o:
            try:
                fv_o = (datetime.fromisoformat(str(fo["fecha_emision"])[:10]).date() + timedelta(days=30)).isoformat()
            except Exception:
                fv_o = (datetime.now().date() + timedelta(days=30)).isoformat()
        tot_o = float(fo["total_factura"] or 0.0)
        pag_o = float(fo["monto_pagado"] or 0.0)
        sal_o = float(fo["saldo_pendiente"] or 0.0)
        if est_o == "PAGADA":
            pag_o = tot_o
            sal_o = 0.0
        elif sal_o <= 0.0 and pag_o < tot_o:
            sal_o = round(max(0.0, tot_o - pag_o), 2)
        cur.execute(
            "UPDATE facturas_emitidas SET estado = ?, fecha_vencimiento = ?, monto_pagado = ?, saldo_pendiente = ? WHERE id = ?",
            (est_o, fv_o, pag_o, sal_o, fo["id"]),
        )

    flag_cf = cur.execute("SELECT valor FROM configuracion_sistema WHERE clave = 'clientes_facturacion_v1'").fetchone()
    if not flag_cf:
        hoy_cf = datetime.now().date()
        mon_cfg_row = cur.execute("SELECT valor FROM configuracion_sistema WHERE clave = 'moneda_codigo'").fetchone()
        tasa_cfg_row = cur.execute("SELECT valor FROM configuracion_sistema WHERE clave = 'tasa_moneda'").fetchone()
        mon_cf = str(mon_cfg_row["valor"]) if mon_cfg_row else "DOP"
        tasa_cf = float(tasa_cfg_row["valor"]) if tasa_cfg_row else (64.5 if mon_cf == "DOP" else 1.0)
        iva_cf = 18.0 if mon_cf == "DOP" else 21.0

        clis_ex = cur.execute("SELECT * FROM empresas_cliente ORDER BY id ASC").fetchall()
        datos_seed_cli = [
            ("1-31-84520-1", "Av. Winston Churchill #1100, Torre Empresarial", "pagos@cliente1.com", "+18095550111", "Lic. Ana Morales", 1, 30),
            ("1-30-99412-4", "Parque Industrial Zona Franca, Nave 8", "cuentas@cliente2.com", "+18095550222", "Ing. Roberto Méndez", 5, 15),
            ("1-32-44781-9", "Blvd. Turístico del Este, Complejo VIP", "finanzas@cliente3.com", "+18095550333", "Dra. Sofía Castillo", 10, 30),
        ]
        for idx_c, c_row in enumerate(clis_ex):
            ds = datos_seed_cli[idx_c % len(datos_seed_cli)]
            f_alta_s = (hoy_cf - timedelta(days=90 if idx_c > 0 else 12)).isoformat()
            if not (c_row["rnc_cif"] or "").strip():
                cur.execute(
                    """
                    UPDATE empresas_cliente
                    SET razon_social = CASE WHEN TRIM(COALESCE(razon_social, '')) = '' THEN ? ELSE razon_social END,
                        rnc_cif = ?,
                        direccion_fiscal = ?,
                        email_facturacion = ?,
                        telefono = ?,
                        contacto_facturacion = ?,
                        dia_facturacion = ?,
                        dias_credito = ?,
                        moneda_preferida = ?,
                        iva_defecto = ?,
                        estado = 'ACTIVO',
                        fecha_alta = ?
                    WHERE id = ?
                    """,
                    (
                        f"{c_row['nombre']} S.R.L.",
                        ds[0], ds[1], ds[2], ds[3], ds[4], ds[5], ds[6],
                        mon_cf, iva_cf, f_alta_s, c_row["id"],
                    ),
                )

        if clis_ex and cur.execute("SELECT COUNT(*) FROM contratos_clientes").fetchone()[0] == 0:
            estados_ct = ["ACEPTADO", "ACEPTADO", "ENVIADO", "PENDIENTE"]
            for idx_c, c_row in enumerate(clis_ex):
                tar_c = float(c_row["tarifa_hora_facturada"] or 19.0)
                cur.execute(
                    """
                    INSERT INTO contratos_clientes
                    (codigo, empresa_cliente_id, titulo, modalidad_cobro, tarifa_acordada_eur,
                     horas_mensuales_base, monto_mensual_fijo_eur, dia_facturacion, dias_credito,
                     iva_pct, fecha_inicio, fecha_fin, estado, notas, creado_por, fecha_creacion)
                    VALUES (?, ?, ?, 'HORAS_REALES', ?, 720.0, ?, ?, 30, ?, ?, ?, ?, ?, 'admin', ?)
                    """,
                    (
                        f"CTR-{hoy_cf.strftime('%Y')}-{idx_c + 1:03d}",
                        c_row["id"],
                        f"Servicio Integral de Seguridad Física 24/7 — {c_row['nombre']}",
                        tar_c,
                        round(tar_c * 720.0, 2),
                        1 if idx_c == 0 else (5 if idx_c == 1 else 10),
                        iva_cf,
                        (hoy_cf - timedelta(days=120)).isoformat(),
                        (hoy_cf + timedelta(days=245)).isoformat(),
                        estados_ct[idx_c % len(estados_ct)],
                        "Cobertura continua con relevos 2x12h y supervisión GPS.",
                        datetime.now().isoformat(timespec="seconds"),
                    ),
                )

        if clis_ex and cur.execute("SELECT COUNT(*) FROM facturas_emitidas").fetchone()[0] == 0:
            c1 = clis_ex[0]
            c2 = clis_ex[1] if len(clis_ex) > 1 else c1
            c3 = clis_ex[2] if len(clis_ex) > 2 else c1
            mes_act_k = hoy_cf.strftime("%Y-%m")
            mes_prev_d = (hoy_cf.replace(day=1) - timedelta(days=1))
            mes_prev_k = mes_prev_d.strftime("%Y-%m")

            def _mk_fac(num, cli_r, f_em, f_ven, hrs, est, pag_ratio, per_k, orig, conc):
                tar_m = round(float(cli_r["tarifa_hora_facturada"] or 19.0) * tasa_cf, 2)
                sub_m = round(hrs * tar_m, 2)
                iva_m = round(sub_m * (iva_cf / 100.0), 2)
                tot_m = round(sub_m + iva_m, 2)
                pag_m = round(tot_m * pag_ratio, 2)
                sal_m = round(max(0.0, tot_m - pag_m), 2)
                cur.execute(
                    """
                    INSERT INTO facturas_emitidas
                    (numero_factura, empresa_cliente_id, fecha_emision, fecha_vencimiento, concepto,
                     horas_facturadas, tarifa_hora, subtotal, iva_pct, iva_importe, total_factura,
                     monto_pagado, saldo_pendiente, moneda_codigo, tasa_aplicada, estado,
                     periodo_clave, origen, notas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1.0, ?, ?, ?, '')
                    """,
                    (
                        num, cli_r["id"], f_em.isoformat(), f_ven.isoformat(), conc,
                        hrs, tar_m, sub_m, iva_cf, iva_m, tot_m,
                        pag_m, sal_m, mon_cf, est, per_k, orig,
                    ),
                )
                return cur.lastrowid, tot_m, pag_m

            fid1, _, pag1 = _mk_fac(
                f"FAC-{mes_prev_k.replace('-', '')}-001", c1,
                mes_prev_d.replace(day=1), mes_prev_d.replace(day=25),
                360.0, "PAGADA", 1.0, mes_prev_k, "AUTOMATICA",
                f"Servicios de vigilancia física 24/7 — Período {mes_prev_k}",
            )
            fid2, _, pag2 = _mk_fac(
                f"FAC-{mes_prev_k.replace('-', '')}-002", c2,
                hoy_cf - timedelta(days=48), hoy_cf - timedelta(days=18),
                320.0, "VENCIDA", 0.0, mes_prev_k, "AUTOMATICA",
                f"Custodia de instalaciones y control de accesos — Período {mes_prev_k}",
            )
            fid3, _, pag3 = _mk_fac(
                f"FAC-{mes_act_k.replace('-', '')}-003", c3,
                hoy_cf - timedelta(days=8), hoy_cf + timedelta(days=22),
                240.0, "PARCIAL", 0.50, mes_act_k, "AUTOMATICA",
                f"Seguridad VIP y rondas de garita — Período {mes_act_k}",
            )
            _mk_fac(
                f"FAC-{mes_act_k.replace('-', '')}-004", c1,
                hoy_cf - timedelta(days=2), hoy_cf + timedelta(days=28),
                180.0, "PENDIENTE", 0.0, mes_act_k, "AUTOMATICA",
                f"Servicios de seguridad física — Período {mes_act_k}",
            )

            # Registrar pagos correspondientes para fid1 y fid3
            cur.execute(
                """
                INSERT INTO pagos_clientes
                (referencia, factura_id, empresa_cliente_id, fecha_pago, monto_recibido,
                 moneda_codigo, tasa_aplicada, metodo_pago, notas, registrado_por, fecha_registro)
                VALUES (?, ?, ?, ?, ?, ?, 1.0, 'Transferencia Bancaria', 'Pago completo verificado en banco', 'admin', ?)
                """,
                (
                    f"PAG-{hoy_cf.strftime('%Y%m')}-001", fid1, c1["id"],
                    (hoy_cf - timedelta(days=6)).isoformat(), pag1, mon_cf,
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            cur.execute(
                """
                INSERT INTO pagos_clientes
                (referencia, factura_id, empresa_cliente_id, fecha_pago, monto_recibido,
                 moneda_codigo, tasa_aplicada, metodo_pago, notas, registrado_por, fecha_registro)
                VALUES (?, ?, ?, ?, ?, ?, 1.0, 'Transferencia Bancaria', 'Abono inicial 50% acordado', 'admin', ?)
                """,
                (
                    f"PAG-{hoy_cf.strftime('%Y%m')}-002", fid3, c3["id"],
                    (hoy_cf - timedelta(days=2)).isoformat(), pag3, mon_cf,
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )

            # Seed 1 reclamación de cobro sobre la factura vencida fid2
            cur.execute(
                """
                INSERT INTO reclamaciones_clientes
                (codigo, empresa_cliente_id, factura_id, fecha_reclamacion, tipo, canal,
                 estado, responsable, descripcion, proxima_accion)
                VALUES (?, ?, ?, ?, 'Reclamación de Pago', 'WhatsApp', 'EN_SEGUIMIENTO',
                        'Contabilidad', 'Se envió recordatorio formal por factura vencida; cliente confirmó revisión de tesorería.',
                        'Confirmar transferencia en 48 horas')
                """,
                (
                    f"REC-{hoy_cf.strftime('%Y%m')}-001",
                    c2["id"],
                    fid2,
                    (hoy_cf - timedelta(days=3)).isoformat(),
                ),
            )

        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('clientes_facturacion_v1', '1')"
        )


    # ------------------------------------------------------------------
    # MÓDULO 7: CONTABILIDAD Y FINANZAS (QuickBooks Business Overview)
    # ------------------------------------------------------------------
    _add_column_if_missing(cur, "pagos_clientes", "cuenta_bancaria_id", "INTEGER")
    _add_column_if_missing(cur, "pagos_clientes", "conciliado", "INTEGER NOT NULL DEFAULT 0")
    _add_column_if_missing(cur, "pagos_clientes", "revisado", "INTEGER NOT NULL DEFAULT 0")

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS cuentas_bancarias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL UNIQUE,
            tipo TEXT NOT NULL CHECK(tipo IN ('BANCO', 'CAJA', 'TARJETA')),
            entidad TEXT DEFAULT '',
            numero_enmascarado TEXT DEFAULT '',
            moneda_codigo TEXT NOT NULL DEFAULT 'DOP',
            saldo_inicial_eur REAL NOT NULL DEFAULT 0.0,
            saldo_banco_externo_eur REAL NOT NULL DEFAULT 0.0,
            ultima_actualizacion TEXT DEFAULT '',
            activa INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS gastos_operativos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            fecha TEXT NOT NULL,
            categoria TEXT NOT NULL,
            proveedor TEXT DEFAULT '',
            concepto TEXT NOT NULL,
            monto_eur REAL NOT NULL DEFAULT 0.0,
            metodo_pago TEXT NOT NULL DEFAULT 'Transferencia Bancaria',
            cuenta_bancaria_id INTEGER,
            puesto_id INTEGER,
            empresa_cliente_id INTEGER,
            estado TEXT NOT NULL DEFAULT 'PAGADO',
            referencia TEXT DEFAULT '',
            conciliado INTEGER NOT NULL DEFAULT 0,
            revisado INTEGER NOT NULL DEFAULT 1,
            registrado_por TEXT DEFAULT 'admin',
            fecha_registro TEXT NOT NULL,
            notas TEXT DEFAULT '',
            FOREIGN KEY (cuenta_bancaria_id) REFERENCES cuentas_bancarias(id),
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id),
            FOREIGN KEY (empresa_cliente_id) REFERENCES empresas_cliente(id)
        );

        CREATE TABLE IF NOT EXISTS cuentas_por_pagar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            proveedor TEXT NOT NULL,
            categoria TEXT NOT NULL,
            concepto TEXT NOT NULL,
            fecha_emision TEXT NOT NULL,
            fecha_vencimiento TEXT NOT NULL,
            monto_total_eur REAL NOT NULL DEFAULT 0.0,
            monto_pagado_eur REAL NOT NULL DEFAULT 0.0,
            saldo_pendiente_eur REAL NOT NULL DEFAULT 0.0,
            estado TEXT NOT NULL DEFAULT 'PENDIENTE',
            puesto_id INTEGER,
            cuenta_bancaria_id INTEGER,
            referencia TEXT DEFAULT '',
            notas TEXT DEFAULT '',
            registrado_por TEXT DEFAULT 'admin',
            fecha_registro TEXT NOT NULL,
            FOREIGN KEY (puesto_id) REFERENCES puestos_trabajo(id),
            FOREIGN KEY (cuenta_bancaria_id) REFERENCES cuentas_bancarias(id)
        );

        CREATE TABLE IF NOT EXISTS movimientos_bancarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cuenta_bancaria_id INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('OTRO_INGRESO', 'NOMINA_PAGO', 'IMPUESTO_PAGO', 'COMISION_BANCARIA', 'PAGO_CXP', 'TRANSFERENCIA_IN', 'TRANSFERENCIA_OUT', 'AJUSTE')),
            concepto TEXT NOT NULL,
            referencia TEXT DEFAULT '',
            monto_eur REAL NOT NULL DEFAULT 0.0,
            cxp_id INTEGER,
            conciliado INTEGER NOT NULL DEFAULT 0,
            revisado INTEGER NOT NULL DEFAULT 1,
            registrado_por TEXT DEFAULT 'admin',
            fecha_registro TEXT NOT NULL,
            FOREIGN KEY (cuenta_bancaria_id) REFERENCES cuentas_bancarias(id),
            FOREIGN KEY (cxp_id) REFERENCES cuentas_por_pagar(id)
        );

        CREATE TABLE IF NOT EXISTS activos_fijos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL,
            fecha_adquisicion TEXT NOT NULL,
            costo_adquisicion_eur REAL NOT NULL DEFAULT 0.0,
            valor_residual_eur REAL NOT NULL DEFAULT 0.0,
            vida_util_meses INTEGER NOT NULL DEFAULT 36,
            ubicacion_puesto_id INTEGER,
            estado TEXT NOT NULL DEFAULT 'ACTIVO',
            herramienta_ref_id INTEGER,
            notas TEXT DEFAULT '',
            registrado_por TEXT DEFAULT 'admin',
            FOREIGN KEY (ubicacion_puesto_id) REFERENCES puestos_trabajo(id),
            FOREIGN KEY (herramienta_ref_id) REFERENCES herramientas_personal(id)
        );

        CREATE TABLE IF NOT EXISTS presupuestos_mensuales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            periodo_clave TEXT NOT NULL,
            categoria TEXT NOT NULL,
            monto_presupuestado_eur REAL NOT NULL DEFAULT 0.0,
            UNIQUE(periodo_clave, categoria)
        );
        """
    )

    flag_ctb = cur.execute("SELECT valor FROM configuracion_sistema WHERE clave = 'contabilidad_finanzas_v1'").fetchone()
    if not flag_ctb:
        hoy_ctb = datetime.now().date()
        ahora_ctb_iso = datetime.now().isoformat(timespec="seconds")
        mon_ctb_row = cur.execute("SELECT valor FROM configuracion_sistema WHERE clave = 'moneda_codigo'").fetchone()
        mon_ctb = str(mon_ctb_row["valor"]) if mon_ctb_row else "EUR"

        if cur.execute("SELECT COUNT(*) FROM cuentas_bancarias").fetchone()[0] == 0:
            cur.executemany(
                """
                INSERT INTO cuentas_bancarias
                (nombre, tipo, entidad, numero_enmascarado, moneda_codigo,
                 saldo_inicial_eur, saldo_banco_externo_eur, ultima_actualizacion, activa)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
                """,
                [
                    ("Cuenta Corriente Principal", "BANCO", "Banco Principal", "•••• 4821", mon_ctb, 4800.00, 5120.00, ahora_ctb_iso),
                    ("Caja Chica Operativa", "CAJA", "Oficina Central", "CAJA-01", mon_ctb, 850.00, 590.00, ahora_ctb_iso),
                    ("Tarjeta Corporativa", "TARJETA", "Mastercard Empresas", "•••• 9034", mon_ctb, 0.00, -553.00, ahora_ctb_iso),
                ],
            )

        cta_rows = cur.execute("SELECT id, nombre FROM cuentas_bancarias ORDER BY id ASC").fetchall()
        id_banco = int(cta_rows[0]["id"]) if len(cta_rows) > 0 else None
        id_caja = int(cta_rows[1]["id"]) if len(cta_rows) > 1 else id_banco
        id_tarj = int(cta_rows[2]["id"]) if len(cta_rows) > 2 else id_banco

        if id_banco is not None:
            pgs_null = cur.execute("SELECT id FROM pagos_clientes WHERE cuenta_bancaria_id IS NULL ORDER BY id ASC").fetchall()
            for idx_pg, pgr in enumerate(pgs_null):
                cur.execute(
                    "UPDATE pagos_clientes SET cuenta_bancaria_id = ?, conciliado = ?, revisado = ? WHERE id = ?",
                    (id_banco, 1 if idx_pg == 0 else 0, 1 if idx_pg == 0 else 0, int(pgr["id"])),
                )

        pue_rows_c = cur.execute("SELECT id, empresa_id FROM puestos_trabajo ORDER BY id ASC").fetchall()
        p1_id = int(pue_rows_c[0]["id"]) if len(pue_rows_c) > 0 else None
        c1_id = int(pue_rows_c[0]["empresa_id"]) if len(pue_rows_c) > 0 else None
        p2_id = int(pue_rows_c[1]["id"]) if len(pue_rows_c) > 1 else p1_id
        c2_id = int(pue_rows_c[1]["empresa_id"]) if len(pue_rows_c) > 1 else c1_id
        p3_id = int(pue_rows_c[2]["id"]) if len(pue_rows_c) > 2 else p1_id
        c3_id = int(pue_rows_c[2]["empresa_id"]) if len(pue_rows_c) > 2 else c1_id

        if cur.execute("SELECT COUNT(*) FROM gastos_operativos").fetchone()[0] == 0:
            def _shift_mes(base_d, meses_atras, dia_m):
                y, m = base_d.year, base_d.month - meses_atras
                while m <= 0:
                    m += 12
                    y -= 1
                return f"{y:04d}-{m:02d}-{min(dia_m, 28):02d}"

            gastos_seed = [
                ("GAS-ACT-001", _shift_mes(hoy_ctb, 0, 2), "Alquiler y Servicios", "Inmobiliaria Central", "Alquiler oficina central y energía", 420.0, "Transferencia Bancaria", id_banco, None, None, "PAGADO", "TRF-ALQ-12", 1, 1),
                ("GAS-ACT-002", _shift_mes(hoy_ctb, 0, 5), "Combustible y Vehículos", "Estación Texaco / Repsol", "Combustible patrulla de supervisión", 195.0, "Tarjeta Empresarial", id_tarj, p1_id, c1_id, "PAGADO", "TC-COMB-12", 0, 0),
                ("GAS-ACT-003", _shift_mes(hoy_ctb, 0, 8), "Telecomunicaciones / 4G / GPS", "Operadora Móvil", "Planes de datos 4G lectores RFID garitas", 110.0, "Tarjeta Empresarial", id_tarj, p2_id, c2_id, "PAGADO", "TC-TEL-12", 0, 1),
                ("GAS-ACT-004", _shift_mes(hoy_ctb, 0, 10), "Uniformes y Equipos", "Dotaciones ProSeg", "Reposición chalecos reflectantes y linternas", 165.0, "Efectivo", id_caja, p3_id, c3_id, "PAGADO", "CAJA-044", 1, 0),
                ("GAS-ACT-005", _shift_mes(hoy_ctb, 0, 12), "Seguros y Fianzas", "Aseguradora Nacional", "Póliza mensual responsabilidad civil", 185.0, "Transferencia Bancaria", id_banco, None, None, "PAGADO", "TRF-SEG-12", 1, 1),
                ("GAS-M1-001", _shift_mes(hoy_ctb, 1, 3), "Alquiler y Servicios", "Inmobiliaria Central", "Alquiler oficina central y energía", 420.0, "Transferencia Bancaria", id_banco, None, None, "PAGADO", "TRF-ALQ-11", 1, 1),
                ("GAS-M1-002", _shift_mes(hoy_ctb, 1, 9), "Combustible y Vehículos", "Estación Texaco / Repsol", "Combustible rondas de supervisión", 230.0, "Tarjeta Empresarial", id_tarj, p1_id, c1_id, "PAGADO", "TC-COMB-11", 1, 1),
                ("GAS-M1-003", _shift_mes(hoy_ctb, 1, 15), "Telecomunicaciones / 4G / GPS", "Operadora Móvil", "Datos móviles 4G y rastreo GPS", 110.0, "Transferencia Bancaria", id_banco, p2_id, c2_id, "PAGADO", "TRF-TEL-11", 1, 1),
                ("GAS-M1-004", _shift_mes(hoy_ctb, 1, 20), "Mantenimiento", "Taller Electrónico Sur", "Revisión lector RFID Garita Norte", 95.0, "Efectivo", id_caja, p1_id, c1_id, "PAGADO", "CAJA-039", 1, 1),
                ("GAS-M2-001", _shift_mes(hoy_ctb, 2, 3), "Alquiler y Servicios", "Inmobiliaria Central", "Alquiler oficina central", 410.0, "Transferencia Bancaria", id_banco, None, None, "PAGADO", "TRF-ALQ-10", 1, 1),
                ("GAS-M2-002", _shift_mes(hoy_ctb, 2, 11), "Combustible y Vehículos", "Estación Texaco / Repsol", "Combustible supervisión", 215.0, "Tarjeta Empresarial", id_tarj, p3_id, c3_id, "PAGADO", "TC-COMB-10", 1, 1),
                ("GAS-M2-003", _shift_mes(hoy_ctb, 2, 19), "Honorarios / Legal", "Estudio Contable Ruiz", "Asesoría fiscal y auditoría mensual", 180.0, "Transferencia Bancaria", id_banco, None, None, "PAGADO", "TRF-LEG-10", 1, 1),
                ("GAS-M3-001", _shift_mes(hoy_ctb, 3, 4), "Alquiler y Servicios", "Inmobiliaria Central", "Alquiler oficina central", 410.0, "Transferencia Bancaria", id_banco, None, None, "PAGADO", "TRF-ALQ-09", 1, 1),
                ("GAS-M3-002", _shift_mes(hoy_ctb, 3, 14), "Uniformes y Equipos", "Dotaciones ProSeg", "Compra botas y camisas tácticas", 290.0, "Transferencia Bancaria", id_banco, None, None, "PAGADO", "TRF-UNI-09", 1, 1),
            ]
            for gs in gastos_seed:
                cur.execute(
                    """
                    INSERT INTO gastos_operativos
                    (codigo, fecha, categoria, proveedor, concepto, monto_eur, metodo_pago,
                     cuenta_bancaria_id, puesto_id, empresa_cliente_id, estado, referencia,
                     conciliado, revisado, registrado_por, fecha_registro, notas)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'admin', ?, '')
                    """,
                    (*gs, ahora_ctb_iso),
                )

        if cur.execute("SELECT COUNT(*) FROM cuentas_por_pagar").fetchone()[0] == 0:
            cur.executemany(
                """
                INSERT INTO cuentas_por_pagar
                (codigo, proveedor, categoria, concepto, fecha_emision, fecha_vencimiento,
                 monto_total_eur, monto_pagado_eur, saldo_pendiente_eur, estado,
                 puesto_id, cuenta_bancaria_id, referencia, notas, registrado_por, fecha_registro)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'admin', ?)
                """,
                [
                    ("CXP-2026-001", "Dotaciones ProSeg S.R.L.", "Uniformes y Equipos", "Lote trimestral uniformes operativos", (hoy_ctb - timedelta(days=38)).isoformat(), (hoy_ctb - timedelta(days=8)).isoformat(), 380.0, 0.0, 380.0, "VENCIDA", None, None, "PROV-8812", "Priorizar pago esta semana", ahora_ctb_iso),
                    ("CXP-2026-002", "Operadora Móvil Corporativa", "Telecomunicaciones / 4G / GPS", "Factura enlaces 4G y respaldo nube", (hoy_ctb - timedelta(days=10)).isoformat(), (hoy_ctb + timedelta(days=15)).isoformat(), 145.0, 0.0, 145.0, "PENDIENTE", p2_id, None, "TEL-2026-12", "Pago domiciliable", ahora_ctb_iso),
                    ("CXP-2026-003", "Taller Automotriz Norte", "Mantenimiento", "Mantenimiento preventivo vehículo supervisión", (hoy_ctb - timedelta(days=14)).isoformat(), (hoy_ctb + timedelta(days=16)).isoformat(), 260.0, 130.0, 130.0, "PARCIAL", p1_id, id_banco, "TALL-551", "50% abonado por transferencia", ahora_ctb_iso),
                ],
            )
        cxp3_row = cur.execute("SELECT id FROM cuentas_por_pagar WHERE codigo = 'CXP-2026-003'").fetchone()
        cxp3_id = int(cxp3_row["id"]) if cxp3_row else None

        if cur.execute("SELECT COUNT(*) FROM movimientos_bancarios").fetchone()[0] == 0 and id_banco is not None:
            cur.executemany(
                """
                INSERT INTO movimientos_bancarios
                (cuenta_bancaria_id, fecha, tipo, concepto, referencia, monto_eur, cxp_id, conciliado, revisado, registrado_por, fecha_registro)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'admin', ?)
                """,
                [
                    (id_banco, (hoy_ctb - timedelta(days=6)).isoformat(), "COMISION_BANCARIA", "Comisión mantenimiento cuenta y transferencias", "COM-BCO-12", 28.50, None, 0, 0, ahora_ctb_iso),
                    (id_tarj, (hoy_ctb - timedelta(days=4)).isoformat(), "COMISION_BANCARIA", "Seguro tarjeta corporativa", "TC-SEG-12", 18.00, None, 0, 0, ahora_ctb_iso),
                    (id_banco, (hoy_ctb - timedelta(days=14)).isoformat(), "PAGO_CXP", "Abono 50% Taller Automotriz Norte (CXP-2026-003)", "TRF-TALL-01", 130.00, cxp3_id, 1, 1, ahora_ctb_iso),
                    (id_banco, (hoy_ctb - timedelta(days=20)).isoformat(), "OTRO_INGRESO", "Intereses cuenta bancaria / reembolso menor", "INT-11-26", 42.00, None, 1, 1, ahora_ctb_iso),
                ],
            )

        if cur.execute("SELECT COUNT(*) FROM activos_fijos").fetchone()[0] == 0:
            cur.executemany(
                """
                INSERT INTO activos_fijos
                (codigo, nombre, categoria, fecha_adquisicion, costo_adquisicion_eur,
                 valor_residual_eur, vida_util_meses, ubicacion_puesto_id, estado, herramienta_ref_id, notas, registrado_por)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVO', NULL, ?, 'admin')
                """,
                [
                    ("ACT-001", "Vehículo / Moto de Supervisión", "Vehículos", (hoy_ctb - timedelta(days=270)).isoformat(), 4200.0, 600.0, 60, p1_id, "Asignado a rondas de supervisión"),
                    ("ACT-002", "Estación PC y Monitor Centro de Monitoreo", "Equipos de Cómputo", (hoy_ctb - timedelta(days=180)).isoformat(), 1350.0, 150.0, 36, None, "Central operativa"),
                    ("ACT-003", "Mobiliario de Oficina y Archivo Metálico", "Mobiliario", (hoy_ctb - timedelta(days=360)).isoformat(), 980.0, 80.0, 60, None, "Sede administrativa"),
                ],
            )

        per_act_ctb = hoy_ctb.strftime("%Y-%m")
        pres_seed = [
            (per_act_ctb, "Nómina y Aportes", 2200.0),
            (per_act_ctb, "Alquiler y Servicios", 450.0),
            (per_act_ctb, "Combustible y Vehículos", 240.0),
            (per_act_ctb, "Telecomunicaciones / 4G / GPS", 130.0),
            (per_act_ctb, "Uniformes y Equipos", 200.0),
            (per_act_ctb, "Seguros y Fianzas", 200.0),
            (per_act_ctb, "Mantenimiento", 120.0),
            (per_act_ctb, "Honorarios / Legal", 180.0),
        ]
        cur.executemany(
            "INSERT OR IGNORE INTO presupuestos_mensuales (periodo_clave, categoria, monto_presupuestado_eur) VALUES (?, ?, ?)",
            pres_seed,
        )

        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('contabilidad_finanzas_v1', '1')"
        )


    # ------------------------------------------------------------------
    # MÓDULO 8: CONTROL DE INCIDENCIAS Y DISCIPLINA LABORAL
    # ------------------------------------------------------------------
    _add_column_if_missing(cur, "faltas_disciplinarias", "codigo", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "faltas_disciplinarias", "supervisor_usuario_id", "INTEGER")
    _add_column_if_missing(cur, "faltas_disciplinarias", "supervisor_reporta", "TEXT DEFAULT 'Supervisión'")
    _add_column_if_missing(cur, "faltas_disciplinarias", "medida_adoptada", "TEXT DEFAULT 'Pendiente de definir'")
    _add_column_if_missing(cur, "faltas_disciplinarias", "detalle_medida", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "faltas_disciplinarias", "estado_seguimiento", "TEXT NOT NULL DEFAULT 'ABIERTA'")
    _add_column_if_missing(cur, "faltas_disciplinarias", "evidencia_ruta", "TEXT")
    _add_column_if_missing(cur, "faltas_disciplinarias", "evidencia_nombre", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "faltas_disciplinarias", "fecha_cierre", "TEXT")
    _add_column_if_missing(cur, "faltas_disciplinarias", "actualizado_por", "TEXT DEFAULT ''")
    _add_column_if_missing(cur, "faltas_disciplinarias", "fecha_actualizacion", "TEXT DEFAULT ''")

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS faltas_seguimiento_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            falta_id INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            autor TEXT NOT NULL,
            estado_nuevo TEXT NOT NULL,
            medida_adoptada TEXT DEFAULT '',
            comentario TEXT NOT NULL,
            FOREIGN KEY (falta_id) REFERENCES faltas_disciplinarias(id) ON DELETE CASCADE
        );
        """
    )

    # Completar catálogo estándar de incidencias laborales sin duplicar las existentes
    cur.executemany(
        "INSERT OR IGNORE INTO tipos_infraccion (nombre, activo) VALUES (?, 1)",
        [
            ("Ausencia injustificada",),
            ("Quejas del cliente",),
            ("Falta de respeto al supervisor",),
            ("Incumplimiento de instrucciones",),
            ("Pérdida o deterioro de equipos",),
        ],
    )

    flag_disc = cur.execute("SELECT valor FROM configuracion_sistema WHERE clave = 'disciplina_incidencias_v1'").fetchone()
    if not flag_disc:
        ahora_disc_iso = datetime.now().isoformat(timespec="seconds")
        rows_fd = cur.execute("SELECT * FROM faltas_disciplinarias ORDER BY id ASC").fetchall()
        for idx_fd, rfd in enumerate(rows_fd):
            fid_d = int(rfd["id"])
            cod_d = str(rfd["codigo"] or "").strip() or f"INC-LAB-{fid_d:04d}"
            sup_d = str(rfd["supervisor_reporta"] or "").strip()
            if not sup_d:
                sup_d = "Sistema (Geocerca GPS)" if "geocerca" in str(rfd["tipo"] or "").lower() else "Supervisor de Operaciones"
            med_d = str(rfd["medida_adoptada"] or "").strip()
            est_d = str(rfd["estado_seguimiento"] or "").strip().upper()
            f_cierre_d = rfd["fecha_cierre"]

            if not med_d or med_d == "Pendiente de definir":
                grav_fd = str(rfd["gravedad"] or "Leve")
                if grav_fd in ("Grave", "Muy Grave"):
                    med_d = "Amonestación escrita"
                    est_d = "EN_SEGUIMIENTO" if idx_fd == 0 else "MEDIDA_APLICADA"
                else:
                    med_d = "Llamado de atención verbal"
                    est_d = "CERRADA"
                    f_cierre_d = str(rfd["fecha"] or ahora_disc_iso)
            elif not est_d:
                est_d = "ABIERTA"

            cur.execute(
                """
                UPDATE faltas_disciplinarias
                SET codigo = ?,
                    supervisor_reporta = ?,
                    medida_adoptada = ?,
                    estado_seguimiento = ?,
                    fecha_cierre = COALESCE(fecha_cierre, ?),
                    actualizado_por = CASE WHEN TRIM(COALESCE(actualizado_por, '')) = '' THEN ? ELSE actualizado_por END,
                    fecha_actualizacion = CASE WHEN TRIM(COALESCE(fecha_actualizacion, '')) = '' THEN ? ELSE fecha_actualizacion END
                WHERE id = ?
                """,
                (cod_d, sup_d, med_d, est_d, f_cierre_d, sup_d, str(rfd["fecha"] or ahora_disc_iso), fid_d),
            )
            n_log = cur.execute("SELECT COUNT(*) FROM faltas_seguimiento_log WHERE falta_id = ?", (fid_d,)).fetchone()[0]
            if n_log == 0:
                cur.execute(
                    """
                    INSERT INTO faltas_seguimiento_log
                    (falta_id, fecha, autor, estado_nuevo, medida_adoptada, comentario)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        fid_d,
                        str(rfd["fecha"] or ahora_disc_iso),
                        sup_d,
                        est_d,
                        med_d,
                        f"Registro inicial: {rfd['tipo']} ({rfd['gravedad']}).",
                    ),
                )

        cur.execute(
            "INSERT OR REPLACE INTO configuracion_sistema (clave, valor) VALUES ('disciplina_incidencias_v1', '1')"
        )

    _asegurar_rol_admin_interno(conn)
    _rellenar_claves_visibles_iniciales(conn)
    _normalizar_usuarios_iniciales(conn)
    conn.commit()
    conn.close()
