import unicodedata
import math
import os
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple


def calcular_distancia_haversine(
    lat1: float, lon1: float, lat2: float, lon2: float
) -> float:
    """Devuelve la distancia geodésica en metros entre dos coordenadas GPS."""
    radio_tierra_m = 6_371_000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return round(radio_tierra_m * c, 2)


def validar_geocerca(
    lat_emp: float,
    lon_emp: float,
    lat_puesto: float,
    lon_puesto: float,
    radio_metros: float,
) -> Tuple[bool, float]:
    """Evalúa si el empleado está dentro del radio autorizado del puesto."""
    distancia = calcular_distancia_haversine(lat_emp, lon_emp, lat_puesto, lon_puesto)
    return (distancia <= radio_metros), distancia


def guardar_selfie(image_bytes: Optional[bytes], prefijo: str, empleado_id: int) -> Optional[str]:
    """Guarda la foto de verificación en data/selfies y retorna la ruta relativa."""
    if not image_bytes:
        return None
    carpeta = os.path.join("data", "selfies")
    os.makedirs(carpeta, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta = os.path.join(carpeta, f"{prefijo}_emp{empleado_id}_{ts}.jpg")
    with open(ruta, "wb") as f:
        f.write(image_bytes)
    return ruta


def calcular_horas_y_costes(
    entrada: datetime,
    salida: datetime,
    tarifa_hora_base: float,
    tarifa_hora_facturada: float,
    jornada_estandar_h: float = 8.0,
    factor_hora_extra: float = 1.35,
    plus_nocturnidad: float = 0.25,
    minutos_descanso: int = 0,
) -> Dict[str, float]:
    """
    Desglosa horas ordinarias, extras y nocturnas (22:00-06:00),
    descontando opcionalmente los minutos de descanso registrados,
    y devuelve el detalle de pago al empleado, coste laboral total,
    ingreso facturado al cliente B2B y margen neto.
    """
    if salida <= entrada:
        raise ValueError("La hora de salida debe ser posterior a la hora de entrada.")

    total_minutos_brutos = int((salida - entrada).total_seconds() // 60)
    descanso_efectivo = max(0, min(int(minutos_descanso or 0), max(0, total_minutos_brutos - 1)))
    total_minutos = max(0, total_minutos_brutos - descanso_efectivo)
    limite_ordinario_min = int(jornada_estandar_h * 60)

    min_ordinarios = 0
    min_extra = 0
    min_nocturnos_brutos = 0

    for i in range(total_minutos_brutos):
        instante = entrada + timedelta(minutes=i)
        if instante.hour >= 22 or instante.hour < 6:
            min_nocturnos_brutos += 1

    if total_minutos <= limite_ordinario_min:
        min_ordinarios = total_minutos
        min_extra = 0
    else:
        min_ordinarios = limite_ordinario_min
        min_extra = total_minutos - limite_ordinario_min

    # Ajustar minutos nocturnos proporcionalmente si se descontó descanso
    if total_minutos_brutos > 0 and descanso_efectivo > 0:
        min_nocturnos = int(round(min_nocturnos_brutos * (total_minutos / total_minutos_brutos)))
    else:
        min_nocturnos = min_nocturnos_brutos

    h_ord = round(min_ordinarios / 60.0, 2)
    h_ext = round(min_extra / 60.0, 2)
    h_noc = round(min_nocturnos / 60.0, 2)
    h_totales = round(h_ord + h_ext, 2)

    pago_ordinario = round(h_ord * tarifa_hora_base, 2)
    pago_extra = round(h_ext * tarifa_hora_base * factor_hora_extra, 2)
    pago_nocturno = round(h_noc * tarifa_hora_base * plus_nocturnidad, 2)

    coste_laboral = round(pago_ordinario + pago_extra + pago_nocturno, 2)
    ingreso_facturado = round(h_totales * tarifa_hora_facturada, 2)
    margen_neto = round(ingreso_facturado - coste_laboral, 2)

    return {
        "horas_ordinarias": h_ord,
        "horas_extra": h_ext,
        "horas_nocturnas": h_noc,
        "minutos_descanso": descanso_efectivo,
        "pago_ordinario": pago_ordinario,
        "pago_extra": pago_extra,
        "pago_nocturno": pago_nocturno,
        "coste_laboral": coste_laboral,
        "ingreso_facturado": ingreso_facturado,
        "margen_neto": margen_neto,
    }


def generar_factura_pdf_bytes(
    numero_factura: str,
    fecha_emision: str,
    emisor_nombre: str,
    cliente_nombre: str,
    concepto: str,
    horas: float,
    tarifa_hora: float,
    subtotal: float,
    iva_pct: float,
    iva_importe: float,
    total: float,
    moneda_codigo: str = "EUR",
    nota_tasa: str = "",
    cliente_rnc: str = "",
    cliente_direccion: str = "",
    fecha_vencimiento: str = "",
    monto_pagado: float = 0.0,
    saldo_pendiente: Optional[float] = None,
    estado_factura: str = "",
) -> bytes:
    """Genera un PDF de factura B2B válido sin dependencias externas pesadas."""
    def _esc(texto: str) -> str:
        s = unicodedata.normalize("NFKD", str(texto))
        s = "".join(ch for ch in s if not unicodedata.combining(ch))
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    mon_lbl = _esc((moneda_codigo or "EUR").strip().upper())
    lineas = [
        f"{_esc(emisor_nombre)} - FACTURA B2B",
        f"N. Factura: {_esc(numero_factura)}   |   Emision: {_esc(fecha_emision)}   |   Moneda: {mon_lbl}",
    ]
    if fecha_vencimiento and str(fecha_vencimiento).strip():
        est_txt = f"   |   Estado: {_esc(estado_factura)}" if estado_factura else ""
        lineas.append(f"Fecha de Vencimiento: {_esc(fecha_vencimiento)}{est_txt}")
    lineas.append("------------------------------------------------------------------")
    rnc_txt = f"   |   RNC/CIF: {_esc(cliente_rnc)}" if (cliente_rnc and str(cliente_rnc).strip()) else ""
    lineas.append(f"Cliente: {_esc(cliente_nombre)}{rnc_txt}")
    if cliente_direccion and str(cliente_direccion).strip():
        lineas.append(f"Direccion Fiscal: {_esc(cliente_direccion)[:78]}")
    lineas.extend([
        f"Concepto: {_esc(concepto)[:78]}",
        "------------------------------------------------------------------",
        f"Horas de servicio: {horas:.2f} h   |   Tarifa: {tarifa_hora:,.2f} {mon_lbl}/h",
        f"Base imponible (Subtotal): {subtotal:,.2f} {mon_lbl}",
        f"Impuesto IVA/ITBIS ({iva_pct:.1f}%): {iva_importe:,.2f} {mon_lbl}",
        f"TOTAL FACTURA: {total:,.2f} {mon_lbl}",
    ])
    pag_val = 0.0
    if monto_pagado is not None:
        try:
            _pv = float(monto_pagado)
            pag_val = 0.0 if math.isnan(_pv) else max(0.0, _pv)
        except (TypeError, ValueError):
            pag_val = 0.0
    if pag_val > 0:
        if saldo_pendiente is not None:
            try:
                _sv = float(saldo_pendiente)
                sal_val = max(0.0, float(total) - pag_val) if math.isnan(_sv) else max(0.0, _sv)
            except (TypeError, ValueError):
                sal_val = max(0.0, float(total) - pag_val)
        else:
            sal_val = max(0.0, float(total) - pag_val)
        lineas.append(f"Pagado a la fecha: {pag_val:,.2f} {mon_lbl}   |   Saldo pendiente: {sal_val:,.2f} {mon_lbl}")
    if nota_tasa and str(nota_tasa).strip():
        lineas.append(f"Referencia cambiaria: {_esc(nota_tasa)}")
    lineas.extend([
        "------------------------------------------------------------------",
        "Documento generado por Portal Operativo SERVIP SECURITY",
    ])

    stream_ops = ["BT", "/F1 11 Tf", "50 740 Td", "18 TL"]
    for idx, ln in enumerate(lineas):
        if idx == 0:
            stream_ops.append("/F2 15 Tf")
            stream_ops.append(f"({ln}) Tj")
            stream_ops.append("/F1 11 Tf")
        elif ln.startswith("TOTAL FACTURA:"):
            stream_ops.append("T*")
            stream_ops.append("/F2 13 Tf")
            stream_ops.append(f"({ln}) Tj")
            stream_ops.append("/F1 11 Tf")
        else:
            stream_ops.append(f"T* ({ln}) Tj")
    stream_ops.append("ET")
    content_stream = "\n".join(stream_ops).encode("latin-1", errors="replace")

    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>\nendobj\n",
        b"6 0 obj\n<< /Length " + str(len(content_stream)).encode("ascii") + b" >>\nstream\n" + content_stream + b"\nendstream\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def guardar_acta_firmada(
    file_bytes: bytes,
    nombre_original: str,
    codigo_acta: str,
    empleado_id: int,
) -> str:
    """Guarda el acta firmada (PDF o imagen) en data/actas_herramientas y devuelve su ruta relativa."""
    carpeta = os.path.join("data", "actas_herramientas")
    os.makedirs(carpeta, exist_ok=True)
    _, ext = os.path.splitext(nombre_original or "")
    ext_limpia = ext.lower() if ext.lower() in (".pdf", ".png", ".jpg", ".jpeg") else ".pdf"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    cod_safe = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in (codigo_acta or "ACTA"))
    nombre_archivo = f"{cod_safe}_emp{int(empleado_id)}_{ts}{ext_limpia}"
    ruta = os.path.join(carpeta, nombre_archivo)
    with open(ruta, "wb") as f:
        f.write(file_bytes)
    return ruta


def generar_acta_herramientas_pdf_bytes(
    codigo_acta: str,
    fecha_emision: str,
    empresa_emisora: str,
    vigilante_codigo: str,
    vigilante_nombre: str,
    vigilante_telefono: str,
    vigilante_rfid: str,
    herramientas: list,
    responsable_entrega: str = "Administración",
    observaciones: str = "",
) -> bytes:
    """
    Genera un PDF formal de Acta de Entrega y Recepción de Herramientas y Dotación
    con espacio de firmas, sin dependencias externas (PDF 1.4 con WinAnsiEncoding).
    """
    def _esc(texto: str) -> str:
        s = str(texto if texto is not None else "")
        # Reemplazar caracteres fuera de cp1252 por equivalentes seguros
        s = (
            s.replace("—", "-")
            .replace("–", "-")
            .replace("“", '"')
            .replace("”", '"')
            .replace("’", "'")
            .replace("•", "-")
        )
        encoded = s.encode("cp1252", errors="replace").decode("cp1252")
        return encoded.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def _wrap(texto: str, max_chars: int) -> list:
        palabras = str(texto or "").split()
        if not palabras:
            return [""]
        lineas = []
        actual = palabras[0]
        for p in palabras[1:]:
            if len(actual) + 1 + len(p) <= max_chars:
                actual += " " + p
            else:
                lineas.append(actual)
                actual = p
        lineas.append(actual)
        return lineas

    def _trunc(texto: str, max_chars: int) -> str:
        s = str(texto or "").strip()
        if len(s) <= max_chars:
            return s
        return s[: max(1, max_chars - 3)] + "..."

    ops = []

    def draw_rect(x, y, w, h, fill_rgb=None, stroke_rgb=None, line_w=0.8):
        ops.append("q")
        if fill_rgb:
            ops.append(f"{fill_rgb[0]:.3f} {fill_rgb[1]:.3f} {fill_rgb[2]:.3f} rg")
        if stroke_rgb:
            ops.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG")
            ops.append(f"{line_w:.2f} w")
        ops.append(f"{x:.1f} {y:.1f} {w:.1f} {h:.1f} re")
        if fill_rgb and stroke_rgb:
            ops.append("B")
        elif fill_rgb:
            ops.append("f")
        elif stroke_rgb:
            ops.append("S")
        ops.append("Q")

    def draw_line(x1, y1, x2, y2, stroke_rgb=(0.80, 0.84, 0.89), line_w=0.8):
        ops.append("q")
        ops.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG")
        ops.append(f"{line_w:.2f} w")
        ops.append(f"{x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S")
        ops.append("Q")

    def draw_text(x, y, texto, font="F1", size=10, rgb=(0.06, 0.09, 0.16)):
        ops.append("q")
        ops.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg")
        ops.append(f"BT /{font} {size} Tf {x:.1f} {y:.1f} Td ({_esc(texto)}) Tj ET")
        ops.append("Q")

    # Encabezado corporativo (azul marino + acento dorado)
    draw_rect(36, 718, 540, 56, fill_rgb=(0.06, 0.15, 0.28))
    draw_rect(36, 714, 540, 4, fill_rgb=(0.96, 0.62, 0.04))
    draw_text(50, 750, empresa_emisora.upper(), font="F2", size=15, rgb=(1.0, 1.0, 1.0))
    draw_text(
        50,
        732,
        "ACTA FORMAL DE ENTREGA Y RECEPCIÓN DE HERRAMIENTAS Y DOTACIÓN",
        font="F1",
        size=10,
        rgb=(0.90, 0.94, 0.98),
    )
    draw_text(425, 752, f"Acta N.º: {codigo_acta}", font="F2", size=9.5, rgb=(0.99, 0.88, 0.55))
    draw_text(425, 735, f"Fecha: {fecha_emision}", font="F1", size=9.5, rgb=(1.0, 1.0, 1.0))

    # Bloque de datos del vigilante y entrega
    draw_rect(36, 632, 540, 72, fill_rgb=(0.97, 0.98, 0.99), stroke_rgb=(0.82, 0.86, 0.91), line_w=0.8)
    draw_text(48, 688, "DATOS DEL VIGILANTE RECEPTOR", font="F2", size=10, rgb=(0.00, 0.31, 0.54))
    draw_text(48, 670, f"Nombre completo: {vigilante_nombre}", font="F2", size=9.5)
    draw_text(340, 670, f"Código empleado: {vigilante_codigo}", font="F1", size=9.5)
    draw_text(48, 654, f"Teléfono: {vigilante_telefono or 'No registrado'}", font="F1", size=9.5)
    draw_text(340, 654, f"Token / RFID: {vigilante_rfid or 'No asignado'}", font="F1", size=9.5)
    draw_text(48, 639, f"Entregado por: {responsable_entrega}", font="F1", size=9, rgb=(0.28, 0.33, 0.41))
    total_unidades_acta = sum(max(1, int(h.get("cantidad") or 1)) for h in herramientas)
    draw_text(340, 639, f"Total unidades entregadas: {total_unidades_acta} ({len(herramientas)} ref.)", font="F2", size=9, rgb=(0.06, 0.15, 0.28))

    # Tabla de herramientas entregadas
    y = 610
    draw_text(36, y, "DETALLE DE HERRAMIENTAS Y EQUIPO SUMINISTRADO", font="F2", size=10, rgb=(0.00, 0.31, 0.54))
    y -= 20

    # Cabecera de tabla
    draw_rect(36, y, 540, 20, fill_rgb=(0.00, 0.31, 0.54))
    draw_text(42, y + 6, "Código", font="F2", size=8.5, rgb=(1.0, 1.0, 1.0))
    draw_text(98, y + 6, "Herramienta / Equipo", font="F2", size=8.5, rgb=(1.0, 1.0, 1.0))
    draw_text(235, y + 6, "Marca / Modelo", font="F2", size=8.5, rgb=(1.0, 1.0, 1.0))
    draw_text(335, y + 6, "N.º Serie", font="F2", size=8.5, rgb=(1.0, 1.0, 1.0))
    draw_text(408, y + 6, "Cant.", font="F2", size=8.5, rgb=(1.0, 1.0, 1.0))
    draw_text(446, y + 6, "Fecha", font="F2", size=8.5, rgb=(1.0, 1.0, 1.0))
    draw_text(512, y + 6, "Estado", font="F2", size=8.5, rgb=(1.0, 1.0, 1.0))

    max_filas = 14
    items_mostrar = herramientas[:max_filas]
    for idx, h in enumerate(items_mostrar):
        y -= 20
        bg = (0.98, 0.99, 1.0) if idx % 2 == 1 else (1.0, 1.0, 1.0)
        cant_h = max(1, int(h.get("cantidad") or 1))
        draw_rect(36, y, 540, 20, fill_rgb=bg, stroke_rgb=(0.86, 0.89, 0.93), line_w=0.5)
        draw_text(42, y + 6, _trunc(h.get("codigo", "—"), 9), font="F2", size=8.5)
        draw_text(98, y + 6, _trunc(h.get("nombre", "—"), 25), font="F1", size=8.5)
        draw_text(235, y + 6, _trunc(h.get("marca_modelo") or "—", 18), font="F1", size=8.5)
        draw_text(335, y + 6, _trunc(h.get("numero_serie") or "—", 12), font="F1", size=8.5)
        draw_text(412, y + 6, f"{cant_h} ud.", font="F2", size=8.5)
        draw_text(446, y + 6, _trunc(h.get("fecha_asignacion") or fecha_emision[:10], 11), font="F1", size=8.5)
        draw_text(512, y + 6, _trunc(h.get("estado") or "Asignada", 11), font="F1", size=8.5)

    if len(herramientas) > max_filas:
        y -= 16
        draw_text(
            42,
            y,
            f"* Se muestran {max_filas} de {len(herramientas)} artículos asignados. Ver anexo del portal para detalle completo.",
            font="F1",
            size=8,
            rgb=(0.45, 0.50, 0.58),
        )

    # Observaciones y accesorios
    y -= 26
    obs_texto = (observaciones or "").strip()
    notas_items = [
        f"{h.get('codigo')}: {h.get('notas')}"
        for h in items_mostrar
        if str(h.get("notas") or "").strip()
    ]
    bloque_obs = obs_texto
    if notas_items:
        anexo = "Accesorios / Notas de equipo: " + " | ".join(notas_items)
        bloque_obs = f"{obs_texto}  {anexo}".strip() if obs_texto else anexo
    if not bloque_obs:
        bloque_obs = "Equipos verificados y entregados en condiciones operativas al vigilante."

    obs_lineas = _wrap(bloque_obs, 92)[:4]
    h_obs_box = 22 + len(obs_lineas) * 12
    draw_rect(36, y - h_obs_box + 12, 540, h_obs_box, fill_rgb=(0.98, 0.99, 1.0), stroke_rgb=(0.82, 0.86, 0.91), line_w=0.7)
    draw_text(46, y - 2, "OBSERVACIONES Y ACCESORIOS INCLUIDOS", font="F2", size=8.5, rgb=(0.00, 0.31, 0.54))
    y_obs = y - 15
    for ln in obs_lineas:
        draw_text(46, y_obs, ln, font="F1", size=8.5, rgb=(0.20, 0.25, 0.33))
        y_obs -= 12

    # Cláusula formal de custodia y responsabilidad
    y = min(y - h_obs_box - 12, 235)
    clausula = (
        "DECLARACIÓN DE RECEPCIÓN Y CUSTODIA: El vigilante abajo firmante declara recibir conforme y en buen estado "
        "de funcionamiento las herramientas y dotación detalladas en la presente acta, comprometiéndose a darles un uso "
        "exclusivamente laboral, velar por su custodia y conservación, reportar de inmediato cualquier avería, pérdida "
        "o incidencia, y devolver la totalidad del equipo a requerimiento de la empresa o al finalizar su relación laboral."
    )
    clausula_lineas = _wrap(clausula, 96)
    draw_text(36, y, "COMPROMISO Y CONFORMIDAD", font="F2", size=9.5, rgb=(0.06, 0.15, 0.28))
    y -= 14
    for ln in clausula_lineas:
        draw_text(36, y, ln, font="F1", size=8.5, rgb=(0.20, 0.25, 0.33))
        y -= 11.5

    # Bloques de firma en la parte inferior
    y_firma = 92
    draw_rect(36, 48, 255, 86, stroke_rgb=(0.78, 0.82, 0.88), line_w=0.8)
    draw_line(56, y_firma, 271, y_firma, stroke_rgb=(0.20, 0.25, 0.33), line_w=0.9)
    draw_text(56, y_firma - 14, "Firma del Vigilante (Recibí Conforme)", font="F2", size=8.5)
    draw_text(56, y_firma - 26, f"Nombre: {_trunc(vigilante_nombre, 34)}", font="F1", size=8)
    draw_text(56, y_firma - 37, "DNI / N.º Documento: ________________________", font="F1", size=8)

    draw_rect(321, 48, 255, 86, stroke_rgb=(0.78, 0.82, 0.88), line_w=0.8)
    draw_line(341, y_firma, 556, y_firma, stroke_rgb=(0.20, 0.25, 0.33), line_w=0.9)
    draw_text(341, y_firma - 14, f"Firma y Sello — {empresa_emisora}", font="F2", size=8.5)
    draw_text(341, y_firma - 26, f"Entregado por: {_trunc(responsable_entrega, 30)}", font="F1", size=8)
    draw_text(341, y_firma - 37, f"Fecha de firma: _____ / _____ / {fecha_emision[:4]}", font="F1", size=8)

    # Pie de página
    draw_text(
        36,
        28,
        f"Documento oficial generado por Portal Operativo {empresa_emisora}  |  Folio: {codigo_acta}  |  Subir copia firmada al portal para archivo.",
        font="F1",
        size=7.5,
        rgb=(0.45, 0.50, 0.58),
    )

    content_stream = "\n".join(ops).encode("cp1252", errors="replace")

    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>\nendobj\n",
        b"6 0 obj\n<< /Length " + str(len(content_stream)).encode("ascii") + b" >>\nstream\n" + content_stream + b"\nendstream\nendobj\n",
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)



def turno_aplica_en_fecha(turno_row: dict, fecha_obj) -> bool:
    """Determina si un turno programado (fecha específica o patrón semanal) aplica en `fecha_obj`."""
    if int(turno_row.get("activo", 1) or 0) != 1:
        return False
    f_esp = str(turno_row.get("fecha") or "").strip()
    if f_esp:
        return f_esp[:10] == fecha_obj.isoformat()
    dias_str = str(turno_row.get("dias_semana") or "").strip()
    if not dias_str:
        return False
    dias_set = {d.strip() for d in dias_str.split(",") if d.strip().isdigit()}
    return str(fecha_obj.weekday()) in dias_set


def clasificar_tipo_turno(hora_inicio: str, hora_fin: str = "") -> str:
    """
    Clasifica un turno normal como 'NOCTURNO' o 'DIURNO' de forma independiente a las horas extra.
    Un turno es 'NOCTURNO' si inicia desde las 18:00 hasta antes de las 06:00 o si cruza medianoche.
    """
    try:
        h1, m1 = [int(x) for x in str(hora_inicio).strip().split(":")[:2]]
    except (ValueError, IndexError):
        return "DIURNO"
    if h1 >= 18 or h1 < 6:
        return "NOCTURNO"
    if (hora_fin or "").strip():
        try:
            h2, m2 = [int(x) for x in str(hora_fin).strip().split(":")[:2]]
            if (h2 * 60 + m2) <= (h1 * 60 + m1):
                return "NOCTURNO"
        except (ValueError, IndexError):
            pass
    return "DIURNO"


def calcular_minutos_esperados_turno(hora_inicio: str, hora_fin: str) -> int:
    """Calcula la duración programada en minutos (soporta turnos nocturnos que cruzan medianoche)."""
    try:
        h1, m1 = [int(x) for x in str(hora_inicio).strip().split(":")[:2]]
        h2, m2 = [int(x) for x in str(hora_fin).strip().split(":")[:2]]
    except (ValueError, IndexError):
        return 480
    t1 = h1 * 60 + m1
    t2 = h2 * 60 + m2
    if t2 <= t1:
        t2 += 24 * 60
    return max(30, t2 - t1)


def calcular_tardanza_entrada(
    entrada_dt: datetime,
    hora_inicio_prog: str,
    tolerancia_min: int = 15,
) -> Tuple[int, bool]:
    """
    Devuelve `(minutos_retraso, es_tardanza)`.
    Solo cuenta retraso si el ponche ocurre después de `hora_inicio_prog` y dentro de una ventana
    razonable de ese mismo turno (hasta 6 horas después del inicio esperado).
    """
    try:
        h1, m1 = [int(x) for x in str(hora_inicio_prog).strip().split(":")[:2]]
    except (ValueError, IndexError):
        return 0, False
    esperada_dt = entrada_dt.replace(hour=h1, minute=m1, second=0, microsecond=0)
    diff_min = int((entrada_dt - esperada_dt).total_seconds() // 60)
    if diff_min <= 0 or diff_min > 360:
        return 0, False
    return diff_min, (diff_min > max(0, int(tolerancia_min or 0)))


def _enviar_telegram_alerta_ausencia(bot_token: str, chat_id: str, texto: str) -> bool:
    """Envía una alerta silenciosa vía Telegram Bot API usando urllib (sin dependencias extra)."""
    if not (bot_token or "").strip() or not (chat_id or "").strip():
        return False
    import json
    import urllib.request

    url = f"https://api.telegram.org/bot{bot_token.strip()}/sendMessage"
    payload = json.dumps({"chat_id": chat_id.strip(), "text": texto}).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=4) as resp:
            return resp.status == 200
    except Exception:
        return False


def verificar_alertas_ausencia_automaticas(
    conn,
    ahora: Optional[datetime] = None,
    tolerancia_default: int = 15,
    bot_token: str = "",
    chat_id_alertas: str = "",
) -> list:
    """
    Verifica los turnos programados de hoy cuya hora de entrada + tolerancia (ej. 15 min) ya venció.
    - Si el empleado ya ponchó hoy, cierra automáticamente cualquier alerta ACTIVA como ATENDIDA.
    - Si tiene permiso/vacación/licencia APROBADA hoy, la marca como JUSTIFICADA (sin alertar).
    - Si no ponchó y no tiene permiso, crea/mantiene la alerta ACTIVA en `alertas_ausencia_log`
      y notifica por Telegram si está configurado.
    Devuelve la lista de alertas ACTIVAS de hoy.
    """
    ahora_dt = ahora or datetime.now()
    hoy_d = ahora_dt.date()
    hoy_iso = hoy_d.isoformat()

    turnos = conn.execute(
        """
        SELECT tp.*, e.nombre AS empleado_nombre, e.codigo AS empleado_codigo,
               e.telefono AS empleado_telefono, p.nombre AS puesto_nombre, p.localidad
        FROM turnos_programados tp
        JOIN empleados e ON tp.empleado_id = e.id
        JOIN puestos_trabajo p ON tp.puesto_id = p.id
        WHERE tp.activo = 1 AND e.activo = 1
          AND COALESCE(e.estado_laboral, 'Activo') NOT IN ('Desvinculado', 'De baja', 'Suspendido')
        ORDER BY tp.hora_inicio ASC
        """
    ).fetchall()

    fichajes_hoy = {
        int(r["empleado_id"])
        for r in conn.execute(
            "SELECT DISTINCT empleado_id FROM fichajes WHERE substr(entrada, 1, 10) = ?",
            (hoy_iso,),
        ).fetchall()
    }

    permisos_hoy = {
        int(r["empleado_id"])
        for r in conn.execute(
            """
            SELECT DISTINCT empleado_id FROM permisos_ausencias
            WHERE estado = 'APROBADO' AND fecha_inicio <= ? AND fecha_fin >= ?
            """,
            (hoy_iso, hoy_iso),
        ).fetchall()
    }

    cambios = False
    for t in turnos:
        td = dict(t)
        if not turno_aplica_en_fecha(td, hoy_d):
            continue

        emp_id = int(td["empleado_id"])
        tid = int(td["id"])
        tol = int(td.get("tolerancia_min") if td.get("tolerancia_min") is not None else tolerancia_default)

        try:
            hh, mm = [int(x) for x in str(td["hora_inicio"]).split(":")[:2]]
        except (ValueError, IndexError):
            continue

        inicio_dt = ahora_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
        limite_dt = inicio_dt + timedelta(minutes=tol)

        # Si ya ponchó hoy, resolver cualquier alerta ACTIVA previa de este turno
        if emp_id in fichajes_hoy:
            cur_u = conn.execute(
                """
                UPDATE alertas_ausencia_log
                SET estado = 'ATENDIDA',
                    atendida_por = CASE WHEN TRIM(COALESCE(atendida_por, '')) = '' THEN 'Sistema (Ponche recibido)' ELSE atendida_por END,
                    fecha_atencion = COALESCE(fecha_atencion, ?)
                WHERE turno_programado_id = ? AND fecha = ? AND estado = 'ACTIVA'
                """,
                (ahora_dt.isoformat(timespec="seconds"), tid, hoy_iso),
            )
            if cur_u.rowcount:
                cambios = True
            continue

        if ahora_dt < limite_dt:
            continue

        # Si tiene permiso aprobado hoy, marcar justificada y no alertar como desatendido
        if emp_id in permisos_hoy:
            cur_j = conn.execute(
                """
                UPDATE alertas_ausencia_log
                SET estado = 'JUSTIFICADA',
                    atendida_por = 'Sistema (Permiso aprobado)',
                    fecha_atencion = COALESCE(fecha_atencion, ?)
                WHERE turno_programado_id = ? AND fecha = ? AND estado = 'ACTIVA'
                """,
                (ahora_dt.isoformat(timespec="seconds"), tid, hoy_iso),
            )
            if cur_j.rowcount:
                cambios = True
            continue

        # No ponchó tras tolerancia y no tiene permiso -> crear alerta única si no existe
        existente = conn.execute(
            "SELECT id, estado, notificada_telegram FROM alertas_ausencia_log WHERE turno_programado_id = ? AND fecha = ?",
            (tid, hoy_iso),
        ).fetchone()
        if not existente:
            conn.execute(
                """
                INSERT OR IGNORE INTO alertas_ausencia_log
                (turno_programado_id, empleado_id, puesto_id, fecha, hora_esperada,
                 tolerancia_min, detectada_en, estado, notificada_telegram)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'ACTIVA', 0)
                """,
                (tid, emp_id, int(td["puesto_id"]), hoy_iso, td["hora_inicio"], tol, ahora_dt.isoformat(timespec="seconds")),
            )
            cambios = True
            existente = conn.execute(
                "SELECT id, estado, notificada_telegram FROM alertas_ausencia_log WHERE turno_programado_id = ? AND fecha = ?",
                (tid, hoy_iso),
            ).fetchone()

        if existente and existente["estado"] == "ACTIVA" and int(existente["notificada_telegram"] or 0) == 0:
            if (bot_token or "").strip() and (chat_id_alertas or "").strip():
                min_pasados = max(tol, int((ahora_dt - inicio_dt).total_seconds() // 60))
                msg_tg = (
                    f"🚨 ALERTA DE AUSENCIA (+{min_pasados} min)\n"
                    f"Vigilante: {td['empleado_nombre']} ({td['empleado_codigo']})\n"
                    f"Puesto: [{td['localidad']}] {td['puesto_nombre']}\n"
                    f"Entrada programada: {td['hora_inicio']} (tolerancia {tol} min)\n"
                    f"Sin ponche registrado hasta las {ahora_dt.strftime('%H:%M')}."
                )
                if _enviar_telegram_alerta_ausencia(bot_token, chat_id_alertas, msg_tg):
                    conn.execute(
                        "UPDATE alertas_ausencia_log SET notificada_telegram = 1 WHERE id = ?",
                        (existente["id"],),
                    )
                    cambios = True

    if cambios:
        conn.commit()

    activas = conn.execute(
        """
        SELECT a.*, e.nombre AS empleado_nombre, e.codigo AS empleado_codigo,
               e.telefono AS empleado_telefono, p.nombre AS puesto_nombre, p.localidad
        FROM alertas_ausencia_log a
        JOIN empleados e ON a.empleado_id = e.id
        JOIN puestos_trabajo p ON a.puesto_id = p.id
        WHERE a.fecha = ? AND a.estado = 'ACTIVA'
        ORDER BY a.hora_esperada ASC
        """,
        (hoy_iso,),
    ).fetchall()
    return [dict(r) for r in activas]



COBERTURAS_SERVICIO = {
    "24H_2X12": {
        "label": "24 horas — 2 turnos de 12 h (06:00–18:00 y 18:00–06:00)",
        "horario_texto": "24 horas (06:00–18:00 / 18:00–06:00)",
        "franjas": [("06:00", "18:00", "DIURNO"), ("18:00", "06:00", "NOCTURNO")],
    },
    "24H_3X8": {
        "label": "24 horas — 3 turnos de 8 h (06–14 / 14–22 / 22–06)",
        "horario_texto": "24 horas (06:00–14:00 / 14:00–22:00 / 22:00–06:00)",
        "franjas": [("06:00", "14:00", "DIURNO"), ("14:00", "22:00", "DIURNO"), ("22:00", "06:00", "NOCTURNO")],
    },
    "DIURNO": {
        "label": "Turno Diurno (06:00–18:00)",
        "horario_texto": "Diurno (06:00–18:00)",
        "franjas": [("06:00", "18:00", "DIURNO")],
    },
    "NOCTURNO": {
        "label": "Turno Nocturno (18:00–06:00)",
        "horario_texto": "Nocturno (18:00–06:00)",
        "franjas": [("18:00", "06:00", "NOCTURNO")],
    },
    "PERSONALIZADO": {
        "label": "Personalizado (según horario contratado)",
        "horario_texto": "Personalizado",
        "franjas": [("06:00", "18:00", "DIURNO")],
    },
}


def esquema_franjas_servicio(tipo_cobertura: str, horario_contratado: str = "") -> list:
    """
    Devuelve la lista de franjas requeridas [(hora_inicio, hora_fin, tipo_turno), ...]
    para un puesto/servicio contratado. Si es PERSONALIZADO intenta extraer pares HH:MM–HH:MM.
    """
    import re
    tc = str(tipo_cobertura or "24H_2X12").strip().upper()
    if tc != "PERSONALIZADO" and tc in COBERTURAS_SERVICIO:
        return list(COBERTURAS_SERVICIO[tc]["franjas"])
    pares = re.findall(r"(\d{1,2}:\d{2})\s*[–\-aA]\s*(\d{1,2}:\d{2})", str(horario_contratado or ""))
    if pares:
        res = []
        for h1, h2 in pares:
            p1 = f"{int(h1.split(':')[0]):02d}:{int(h1.split(':')[1]):02d}"
            p2 = f"{int(h2.split(':')[0]):02d}:{int(h2.split(':')[1]):02d}"
            res.append((p1, p2, clasificar_tipo_turno(p1, p2)))
        return res
    return list(COBERTURAS_SERVICIO["DIURNO"]["franjas"])



PERFILES_DEDUCCIONES_LEGALES = {
    "RD": {
        "nombre": "República Dominicana (TSS / DGII)",
        "pct_afp_ss": 2.87,
        "pct_sfs_salud": 3.04,
        "pct_isr_irpf": 0.0,
        "usar_escala_isr_rd": True,
        "pct_otras_legales": 0.0,
        "pct_aporte_patronal": 16.29,
        "lbl_afp_ss": "AFP (2.87%)",
        "lbl_sfs_salud": "SFS (3.04%)",
        "lbl_isr_irpf": "ISR (DGII)",
        "lbl_otras": "Otras Legales",
        "lbl_patronal": "Aporte Patronal TSS / INFOTEP",
        "obligaciones": [
            ("AFP", "AFP (Fondo de Pensiones)"),
            ("SFS", "SFS (Seguro Familiar de Salud)"),
            ("ISR", "ISR (Retención DGII)"),
            ("SRL", "SRL (Riesgos Laborales)"),
            ("INFOTEP", "INFOTEP (1% Patronal)"),
        ],
    },
    "ES": {
        "nombre": "España (Seguridad Social / IRPF)",
        "pct_afp_ss": 6.35,
        "pct_sfs_salud": 0.0,
        "pct_isr_irpf": 12.0,
        "usar_escala_isr_rd": False,
        "pct_otras_legales": 0.0,
        "pct_aporte_patronal": 30.0,
        "lbl_afp_ss": "SS Empleado (6.35%)",
        "lbl_sfs_salud": "Cotiz. Adicional",
        "lbl_isr_irpf": "IRPF (Retención)",
        "lbl_otras": "Otras Legales",
        "lbl_patronal": "SS Empresa (Patronal)",
        "obligaciones": [
            ("SS_EMP", "Seguridad Social Empresa"),
            ("SS_TRAB", "Seguridad Social Trabajador"),
            ("IRPF", "Retención IRPF (Mod. 111)"),
            ("CONT_PROF", "Contingencias Profesionales"),
            ("FOGASA", "Formación y FOGASA"),
        ],
    },
}


def calcular_isr_rd_mensual_dop(ingreso_gravable_dop: float) -> float:
    """
    Escala progresiva mensual del ISR en República Dominicana (DGII):
      - Hasta RD$34,685.00: Exento
      - RD$34,685.01 a RD$52,027.42: 15% del excedente de RD$34,685.00
      - RD$52,027.43 a RD$72,260.25: RD$2,601.33 + 20% del excedente de RD$52,027.42
      - Más de RD$72,260.25: RD$6,647.92 + 25% del excedente de RD$72,260.25
    """
    ing = max(0.0, float(ingreso_gravable_dop or 0.0))
    if ing <= 34_685.00:
        return 0.0
    if ing <= 52_027.42:
        return round((ing - 34_685.00) * 0.15, 2)
    if ing <= 72_260.25:
        return round(2_601.33 + (ing - 52_027.42) * 0.20, 2)
    return round(6_647.92 + (ing - 72_260.25) * 0.25, 2)


def calcular_deducciones_legales_empleado(
    total_devengado_eur: float,
    pct_afp_ss: float,
    pct_sfs_salud: float,
    pct_isr_irpf: float,
    pct_otras_legales: float,
    pct_aporte_patronal: float,
    usar_escala_isr_rd: bool = False,
    tasa_moneda: float = 1.0,
    moneda_codigo: str = "EUR",
    factor_periodo: float = 1.0,
) -> Dict[str, float]:
    """
    Calcula las deducciones legales del trabajador y el aporte patronal en moneda base (EUR).
    Si `usar_escala_isr_rd` está activo y `pct_isr_irpf == 0`, aplica la escala progresiva DGII
    sobre el salario gravable (después de AFP y SFS), ajustada por `factor_periodo`.
    """
    dev = max(0.0, float(total_devengado_eur or 0.0))
    ded_afp = round(dev * (max(0.0, float(pct_afp_ss)) / 100.0), 2)
    ded_sfs = round(dev * (max(0.0, float(pct_sfs_salud)) / 100.0), 2)
    ded_otras = round(dev * (max(0.0, float(pct_otras_legales)) / 100.0), 2)

    if usar_escala_isr_rd and float(pct_isr_irpf or 0.0) <= 0.0:
        base_grav_eur = max(0.0, dev - ded_afp - ded_sfs)
        tasa_dop = float(tasa_moneda) if str(moneda_codigo).upper() == "DOP" and float(tasa_moneda) > 0 else 64.50
        f_per = max(0.25, float(factor_periodo or 1.0))
        base_grav_dop_mes = (base_grav_eur * tasa_dop) / f_per
        isr_dop_mes = calcular_isr_rd_mensual_dop(base_grav_dop_mes)
        ded_isr = round((isr_dop_mes * f_per) / tasa_dop, 2)
    else:
        base_isr = max(0.0, dev - ded_afp - ded_sfs) if usar_escala_isr_rd else dev
        ded_isr = round(base_isr * (max(0.0, float(pct_isr_irpf)) / 100.0), 2)

    aporte_pat = round(dev * (max(0.0, float(pct_aporte_patronal)) / 100.0), 2)
    return {
        "deduccion_ss_afp": ded_afp,
        "deduccion_salud_sfs": ded_sfs,
        "deduccion_isr_irpf": ded_isr,
        "otras_deducciones_legales": ded_otras,
        "aporte_patronal": aporte_pat,
        "total_legales": round(ded_afp + ded_sfs + ded_isr + ded_otras, 2),
    }


def generar_comprobante_pago_pdf_bytes(
    codigo_nomina: str,
    periodo_nombre: str,
    fecha_emision: str,
    empresa_emisora: str,
    empleado_codigo: str,
    empleado_nombre: str,
    empleado_cedula: str,
    empleado_cargo: str,
    banco_nombre: str,
    cuenta_bancaria: str,
    dias_trabajados: int,
    horas_ordinarias: float,
    horas_extra: float,
    horas_nocturnas: float,
    sueldo_base: float,
    pago_horas_extra: float,
    recargo_nocturno: float,
    bonificaciones: float,
    total_devengado: float,
    deduccion_ss_afp: float,
    deduccion_salud_sfs: float,
    deduccion_isr_irpf: float,
    otras_deducciones_legales: float,
    descuentos_autorizados: float,
    descuento_anticipos: float,
    descuento_prestamos: float,
    total_deducciones: float,
    salario_neto: float,
    saldo_pendiente_anticipos: float,
    moneda_simbolo: str = "€",
    moneda_codigo: str = "EUR",
    perfil_legal: str = "ES",
) -> bytes:
    """Genera un PDF profesional de Comprobante de Pago / Volante de Nómina (PDF 1.4 WinAnsiEncoding)."""
    def _esc(texto: str) -> str:
        s = str(texto if texto is not None else "")
        s = (
            s.replace("—", "-")
            .replace("–", "-")
            .replace("“", '"')
            .replace("”", '"')
            .replace("’", "'")
            .replace("•", "-")
            .replace("€", "EUR")
        )
        encoded = s.encode("cp1252", errors="replace").decode("cp1252")
        return encoded.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def _trunc(texto: str, max_chars: int) -> str:
        s = str(texto or "").strip()
        return s if len(s) <= max_chars else (s[: max(1, max_chars - 3)] + "...")

    sim_pdf = "EUR" if moneda_simbolo == "€" else str(moneda_simbolo)

    def _m(v: float) -> str:
        return f"{float(v or 0.0):,.2f} {sim_pdf}"

    prof = PERFILES_DEDUCCIONES_LEGALES.get(str(perfil_legal).upper(), PERFILES_DEDUCCIONES_LEGALES["ES"])
    ops = []

    def draw_rect(x, y, w, h, fill_rgb=None, stroke_rgb=None, line_w=0.8):
        ops.append("q")
        if fill_rgb:
            ops.append(f"{fill_rgb[0]:.3f} {fill_rgb[1]:.3f} {fill_rgb[2]:.3f} rg")
        if stroke_rgb:
            ops.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG")
            ops.append(f"{line_w:.2f} w")
        ops.append(f"{x:.1f} {y:.1f} {w:.1f} {h:.1f} re")
        if fill_rgb and stroke_rgb:
            ops.append("B")
        elif fill_rgb:
            ops.append("f")
        elif stroke_rgb:
            ops.append("S")
        ops.append("Q")

    def draw_line(x1, y1, x2, y2, stroke_rgb=(0.80, 0.84, 0.89), line_w=0.8):
        ops.append("q")
        ops.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG")
        ops.append(f"{line_w:.2f} w")
        ops.append(f"{x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S")
        ops.append("Q")

    def draw_text(x, y, texto, font="F1", size=9.5, rgb=(0.06, 0.09, 0.16)):
        ops.append("q")
        ops.append(f"{rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg")
        ops.append(f"BT /{font} {size} Tf {x:.1f} {y:.1f} Td ({_esc(texto)}) Tj ET")
        ops.append("Q")

    draw_rect(36, 718, 540, 56, fill_rgb=(0.06, 0.15, 0.28))
    draw_rect(36, 714, 540, 4, fill_rgb=(0.96, 0.62, 0.04))
    draw_text(50, 750, empresa_emisora.upper(), font="F2", size=15, rgb=(1.0, 1.0, 1.0))
    draw_text(50, 732, f"COMPROBANTE OFICIAL DE PAGO DE NÓMINA — {periodo_nombre}", font="F1", size=10, rgb=(0.90, 0.94, 0.98))
    draw_text(415, 752, f"Folio: {codigo_nomina}", font="F2", size=9.2, rgb=(0.99, 0.88, 0.55))
    draw_text(415, 735, f"Fecha: {fecha_emision} ({moneda_codigo})", font="F1", size=9.0, rgb=(1.0, 1.0, 1.0))

    draw_rect(36, 622, 540, 82, fill_rgb=(0.97, 0.98, 0.99), stroke_rgb=(0.82, 0.86, 0.91), line_w=0.8)
    draw_text(48, 689, "DATOS DEL COLABORADOR Y RESUMEN DE ASISTENCIA", font="F2", size=9.5, rgb=(0.00, 0.31, 0.54))
    draw_text(48, 672, f"Nombre: {_trunc(empleado_nombre, 34)}", font="F2", size=9.5)
    draw_text(335, 672, f"Código: {empleado_codigo}  |  ID: {empleado_cedula or '—'}", font="F1", size=9.0)
    draw_text(48, 656, f"Cargo: {_trunc(empleado_cargo or 'Vigilante de Seguridad', 34)}", font="F1", size=9.0)
    draw_text(335, 656, f"Banco: {_trunc(banco_nombre or 'Pago en caja/banco', 28)}", font="F1", size=9.0)
    draw_text(48, 640, f"Cuenta / IBAN: {_trunc(cuenta_bancaria or 'No registrada', 38)}", font="F1", size=8.8, rgb=(0.28, 0.33, 0.41))
    draw_text(335, 640, f"Días trab.: {dias_trabajados} d  |  Ord: {horas_ordinarias:.1f}h  Ext: {horas_extra:.1f}h  Noc: {horas_nocturnas:.1f}h", font="F2", size=8.6, rgb=(0.06, 0.15, 0.28))

    y_top = 594
    draw_rect(36, y_top, 264, 22, fill_rgb=(0.05, 0.46, 0.36))
    draw_text(46, y_top + 7, "INGRESOS / DEVENGOS", font="F2", size=9.0, rgb=(1.0, 1.0, 1.0))
    draw_text(225, y_top + 7, "IMPORTE", font="F2", size=9.0, rgb=(1.0, 1.0, 1.0))

    draw_rect(312, y_top, 264, 22, fill_rgb=(0.75, 0.20, 0.22))
    draw_text(322, y_top + 7, "DEDUCCIONES Y RETENCIONES", font="F2", size=9.0, rgb=(1.0, 1.0, 1.0))
    draw_text(502, y_top + 7, "IMPORTE", font="F2", size=9.0, rgb=(1.0, 1.0, 1.0))

    ingresos_rows = [
        ("Sueldo base (horas ordinarias)", sueldo_base),
        ("Horas extras laboradas", pago_horas_extra),
        ("Recargo nocturno (22:00-06:00)", recargo_nocturno),
        ("Bonificaciones aprobadas", bonificaciones),
    ]
    deducciones_rows = [
        (prof["lbl_afp_ss"], deduccion_ss_afp),
        (prof["lbl_sfs_salud"], deduccion_salud_sfs),
        (prof["lbl_isr_irpf"], deduccion_isr_irpf),
        (prof["lbl_otras"], otras_deducciones_legales),
        ("Descuentos autorizados", descuentos_autorizados),
        ("Descuento anticipo de salario", descuento_anticipos),
        ("Cuota préstamo a empleado", descuento_prestamos),
    ]
    deducciones_vis = [(k, v) for k, v in deducciones_rows if float(v or 0.0) > 0.0] or [("Sin deducciones aplicadas", 0.0)]

    n_filas = max(len(ingresos_rows), len(deducciones_vis))
    y = y_top
    for i in range(n_filas):
        y -= 21
        bg = (0.98, 0.99, 1.0) if i % 2 == 1 else (1.0, 1.0, 1.0)
        draw_rect(36, y, 264, 21, fill_rgb=bg, stroke_rgb=(0.88, 0.90, 0.93), line_w=0.5)
        draw_rect(312, y, 264, 21, fill_rgb=bg, stroke_rgb=(0.88, 0.90, 0.93), line_w=0.5)
        if i < len(ingresos_rows):
            draw_text(44, y + 6, _trunc(ingresos_rows[i][0], 30), font="F1", size=8.6)
            draw_text(208, y + 6, _m(ingresos_rows[i][1]), font="F2", size=8.6)
        if i < len(deducciones_vis):
            draw_text(320, y + 6, _trunc(deducciones_vis[i][0], 30), font="F1", size=8.6)
            draw_text(484, y + 6, _m(deducciones_vis[i][1]), font="F2", size=8.6)

    y -= 24
    draw_rect(36, y, 264, 24, fill_rgb=(0.93, 0.98, 0.96), stroke_rgb=(0.05, 0.46, 0.36), line_w=0.9)
    draw_text(44, y + 8, "TOTAL DEVENGADO", font="F2", size=9.0, rgb=(0.04, 0.36, 0.28))
    draw_text(200, y + 8, _m(total_devengado), font="F2", size=9.2, rgb=(0.04, 0.36, 0.28))

    draw_rect(312, y, 264, 24, fill_rgb=(0.99, 0.94, 0.94), stroke_rgb=(0.75, 0.20, 0.22), line_w=0.9)
    draw_text(320, y + 8, "TOTAL DEDUCCIONES", font="F2", size=9.0, rgb=(0.65, 0.14, 0.16))
    draw_text(476, y + 8, _m(total_deducciones), font="F2", size=9.2, rgb=(0.65, 0.14, 0.16))

    y -= 52
    draw_rect(36, y, 540, 40, fill_rgb=(0.06, 0.15, 0.28))
    draw_text(52, y + 15, "SALARIO NETO A PAGAR", font="F2", size=12.5, rgb=(1.0, 1.0, 1.0))
    draw_text(385, y + 15, _m(salario_neto), font="F2", size=14.0, rgb=(0.99, 0.88, 0.55))

    y -= 36
    draw_rect(36, y, 540, 26, fill_rgb=(0.98, 0.97, 0.92), stroke_rgb=(0.90, 0.78, 0.45), line_w=0.7)
    draw_text(48, y + 9, "ESTADO DE ANTICIPOS Y PRÉSTAMOS (SALDO PENDIENTE TRAS ESTA NÓMINA):", font="F2", size=8.5, rgb=(0.45, 0.32, 0.04))
    draw_text(435, y + 9, _m(saldo_pendiente_anticipos), font="F2", size=9.5, rgb=(0.45, 0.32, 0.04))

    y_f = 95
    draw_rect(36, 52, 255, 82, stroke_rgb=(0.78, 0.82, 0.88), line_w=0.8)
    draw_line(56, y_f, 271, y_f, stroke_rgb=(0.20, 0.25, 0.33), line_w=0.9)
    draw_text(56, y_f - 14, "Recibí Conforme (Colaborador)", font="F2", size=8.5)
    draw_text(56, y_f - 26, f"Nombre: {_trunc(empleado_nombre, 34)}", font="F1", size=8)

    draw_rect(321, 52, 255, 82, stroke_rgb=(0.78, 0.82, 0.88), line_w=0.8)
    draw_line(341, y_f, 556, y_f, stroke_rgb=(0.20, 0.25, 0.33), line_w=0.9)
    draw_text(341, y_f - 14, f"Autorizado por — {empresa_emisora}", font="F2", size=8.5)
    draw_text(341, y_f - 26, "Departamento de Finanzas y Nómina", font="F1", size=8)

    draw_text(
        36, 28,
        f"Comprobante generado por Portal Operativo {empresa_emisora}  |  Folio {codigo_nomina}  |  Documento válido como constancia de pago.",
        font="F1", size=7.5, rgb=(0.45, 0.50, 0.58),
    )

    content_stream = "\n".join(ops).encode("cp1252", errors="replace")
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>\nendobj\n",
        b"6 0 obj\n<< /Length " + str(len(content_stream)).encode("ascii") + b" >>\nstream\n" + content_stream + b"\nendstream\nendobj\n",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)



def _limpiar_texto_reporte(texto) -> str:
    """Limpia emojis y caracteres especiales para PDF/Excel manteniendo tildes y eñes."""
    if texto is None:
        return ""
    s = str(texto)
    if s.strip().lower() in ("nan", "none", "nat"):
        return ""
    reemplazos = {
        "—": "-",
        "–": "-",
        "“": '"',
        "”": '"',
        "’": "'",
        "•": "-",
        "€": "EUR",
        "→": "->",
        "↑": "+",
        "↓": "-",
        "✓": "OK",
    }
    for k_r, v_r in reemplazos.items():
        s = s.replace(k_r, v_r)
    # Conservar caracteres imprimibles cp1252 (incluye tildes, ñ, RD$, %, etc.)
    out_chars = []
    for ch in s:
        try:
            b = ch.encode("cp1252")
            if b and (b[0] >= 32 or ch in ("\n", "\t")):
                out_chars.append(ch)
        except UnicodeEncodeError:
            pass
    return " ".join("".join(out_chars).split()).strip()


def generar_reporte_pdf_bytes(
    titulo: str,
    subtitulo: str = "",
    secciones: Optional[list] = None,
    kpis: Optional[list] = None,
    empresa_emisora: str = "SERVIP SECURITY",
    orientacion: str = "AUTO",
) -> bytes:
    """
    Genera un reporte tabular corporativo en PDF 1.4 multipágina (sin dependencias externas).
    - `secciones`: lista de dicts {"titulo": str, "headers": [str], "rows": [[val, ...]], "col_weights": [float] (opc.)}
    - `kpis`: lista opcional de tuplas (etiqueta, valor)
    - `orientacion`: 'AUTO' (Landscape si > 6 columnas, Portrait si <= 6), 'LANDSCAPE' o 'PORTRAIT'.
    """
    secciones = secciones or []
    max_cols = max((len(sec.get("headers") or []) for sec in secciones), default=0)
    ori = str(orientacion or "AUTO").strip().upper()
    if ori == "AUTO":
        es_landscape = max_cols > 6
    else:
        es_landscape = (ori == "LANDSCAPE")

    page_w = 792.0 if es_landscape else 612.0
    page_h = 612.0 if es_landscape else 792.0
    margin_x = 30.0
    usable_w = page_w - 2.0 * margin_x
    fecha_gen = datetime.now().strftime("%d/%m/%Y %H:%M")

    def _esc(texto) -> str:
        s = _limpiar_texto_reporte(texto)
        encoded = s.encode("cp1252", errors="replace").decode("cp1252")
        return encoded.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    def _trunc(texto, max_chars: int) -> str:
        s = _limpiar_texto_reporte(texto)
        mc = max(4, int(max_chars))
        return s if len(s) <= mc else (s[: mc - 2] + "..")

    pages_ops = []

    def _new_page(is_first: bool = False):
        ops = []
        pages_ops.append(ops)
        # Encabezado corporativo
        hdr_h = 52.0 if is_first else 36.0
        hdr_y = page_h - 24.0 - hdr_h
        ops.append("q 0.060 0.150 0.280 rg")
        ops.append(f"{margin_x:.1f} {hdr_y:.1f} {usable_w:.1f} {hdr_h:.1f} re f Q")
        ops.append("q 0.960 0.620 0.040 rg")
        ops.append(f"{margin_x:.1f} {hdr_y - 3.5:.1f} {usable_w:.1f} 3.5 re f Q")

        if is_first:
            ops.append(f"q 1 1 1 rg BT /F2 13 Tf {margin_x + 12:.1f} {hdr_y + 30:.1f} Td ({_esc(empresa_emisora.upper())}) Tj ET Q")
            ops.append(f"q 0.90 0.94 0.98 rg BT /F2 10.5 Tf {margin_x + 12:.1f} {hdr_y + 13:.1f} Td ({_esc(titulo)}) Tj ET Q")
            sub_txt = _trunc(subtitulo or "Reporte Operativo y Financiero", 55)
            ops.append(f"q 0.99 0.88 0.55 rg BT /F2 8.5 Tf {page_w - margin_x - 220:.1f} {hdr_y + 31:.1f} Td ({_esc(sub_txt)}) Tj ET Q")
            ops.append(f"q 1 1 1 rg BT /F1 8.2 Tf {page_w - margin_x - 220:.1f} {hdr_y + 15:.1f} Td (Generado: {_esc(fecha_gen)}) Tj ET Q")
        else:
            ops.append(f"q 1 1 1 rg BT /F2 10.5 Tf {margin_x + 12:.1f} {hdr_y + 14:.1f} Td ({_esc(empresa_emisora.upper())} - {_esc(titulo)}) Tj ET Q")
            ops.append(f"q 0.99 0.88 0.55 rg BT /F1 8.2 Tf {page_w - margin_x - 160:.1f} {hdr_y + 14:.1f} Td (Fecha: {_esc(fecha_gen)}) Tj ET Q")
        return ops, hdr_y - 16.0

    def _draw_rect(ops, x, y, w, h, fill_rgb=None, stroke_rgb=None, lw=0.5):
        ops.append("q")
        if fill_rgb:
            ops.append(f"{fill_rgb[0]:.3f} {fill_rgb[1]:.3f} {fill_rgb[2]:.3f} rg")
        if stroke_rgb:
            ops.append(f"{stroke_rgb[0]:.3f} {stroke_rgb[1]:.3f} {stroke_rgb[2]:.3f} RG {lw:.2f} w")
        ops.append(f"{x:.1f} {y:.1f} {w:.1f} {h:.1f} re")
        if fill_rgb and stroke_rgb:
            ops.append("B")
        elif fill_rgb:
            ops.append("f")
        elif stroke_rgb:
            ops.append("S")
        ops.append("Q")

    def _draw_text(ops, x, y, txt, font="F1", size=8.0, rgb=(0.06, 0.09, 0.16)):
        ops.append(f"q {rgb[0]:.3f} {rgb[1]:.3f} {rgb[2]:.3f} rg BT /{font} {size:.1f} Tf {x:.1f} {y:.1f} Td ({_esc(txt)}) Tj ET Q")

    ops, y = _new_page(is_first=True)

    # Franja opcional de KPIs en primera página
    if kpis:
        kpis_vis = list(kpis)[:5]
        gap = 8.0
        kw = (usable_w - gap * (len(kpis_vis) - 1)) / max(1, len(kpis_vis))
        kh = 38.0
        y -= kh
        for idx_k, (klbl, kval) in enumerate(kpis_vis):
            kx = margin_x + idx_k * (kw + gap)
            _draw_rect(ops, kx, y, kw, kh, fill_rgb=(0.97, 0.98, 0.99), stroke_rgb=(0.82, 0.86, 0.91), lw=0.7)
            _draw_text(ops, kx + 7, y + 24, _trunc(klbl, int(kw / 4.6)), font="F1", size=7.4, rgb=(0.35, 0.42, 0.50))
            _draw_text(ops, kx + 7, y + 9, _trunc(kval, int(kw / 5.4)), font="F2", size=9.6, rgb=(0.06, 0.15, 0.28))
        y -= 16.0

    bottom_limit = 42.0

    for sec in secciones:
        sec_tit = str(sec.get("titulo") or "").strip()
        headers = [str(h) for h in (sec.get("headers") or [])]
        rows = sec.get("rows") or []
        if not headers:
            continue

        n_cols = len(headers)
        # Calcular pesos de columna adaptados al contenido
        raw_weights = sec.get("col_weights")
        if raw_weights and len(raw_weights) == n_cols:
            weights = [max(0.5, float(w)) for w in raw_weights]
        else:
            weights = []
            for ci in range(n_cols):
                max_len = len(_limpiar_texto_reporte(headers[ci]))
                for r in rows[:40]:
                    if ci < len(r):
                        max_len = max(max_len, min(32, len(_limpiar_texto_reporte(r[ci]))))
                weights.append(max(6.0, float(max_len)))
        tot_w = sum(weights) or 1.0
        col_ws = [(w / tot_w) * usable_w for w in weights]

        font_sz = 6.8 if n_cols >= 11 else (7.4 if n_cols >= 8 else 8.2)
        hdr_font_sz = min(8.2, font_sz + 0.3)
        row_h = 17.5 if n_cols >= 10 else 19.0
        hdr_row_h = 20.0
        char_w_est = font_sz * 0.54

        def _draw_section_title_and_header(cur_ops, cur_y, draw_title=True):
            if draw_title and sec_tit:
                if cur_y - 45.0 < bottom_limit:
                    cur_ops, cur_y = _new_page(is_first=False)
                _draw_text(cur_ops, margin_x, cur_y - 2, sec_tit, font="F2", size=9.8, rgb=(0.00, 0.31, 0.54))
                cur_y -= 14.0
            if cur_y - hdr_row_h - row_h < bottom_limit:
                cur_ops, cur_y = _new_page(is_first=False)
            cur_y -= hdr_row_h
            _draw_rect(cur_ops, margin_x, cur_y, usable_w, hdr_row_h, fill_rgb=(0.00, 0.31, 0.54))
            cx = margin_x
            for ci, h_txt in enumerate(headers):
                cw = col_ws[ci]
                max_c = int(max(4, (cw - 6.0) / (hdr_font_sz * 0.56)))
                _draw_text(cur_ops, cx + 3.5, cur_y + 6.5, _trunc(h_txt, max_c), font="F2", size=hdr_font_sz, rgb=(1.0, 1.0, 1.0))
                cx += cw
            return cur_ops, cur_y

        ops, y = _draw_section_title_and_header(ops, y, draw_title=True)

        if not rows:
            y -= row_h
            _draw_rect(ops, margin_x, y, usable_w, row_h, fill_rgb=(0.98, 0.99, 1.0), stroke_rgb=(0.86, 0.89, 0.93), lw=0.4)
            _draw_text(ops, margin_x + 6, y + 5.5, "Sin registros para mostrar en esta sección.", font="F1", size=8.0, rgb=(0.45, 0.50, 0.58))
        else:
            for r_idx, row_vals in enumerate(rows):
                if y - row_h < bottom_limit:
                    ops, y = _new_page(is_first=False)
                    ops, y = _draw_section_title_and_header(ops, y, draw_title=False)
                y -= row_h
                first_txt = _limpiar_texto_reporte(row_vals[0]) if row_vals else ""
                es_total_row = first_txt.upper().startswith("TOTAL") or first_txt.startswith("(=)")
                if es_total_row:
                    bg_rgb = (0.91, 0.96, 0.99)
                else:
                    bg_rgb = (0.975, 0.985, 0.995) if (r_idx % 2 == 1) else (1.0, 1.0, 1.0)
                _draw_rect(ops, margin_x, y, usable_w, row_h, fill_rgb=bg_rgb, stroke_rgb=(0.86, 0.89, 0.93), lw=0.45)

                cx = margin_x
                for ci in range(n_cols):
                    cw = col_ws[ci]
                    val = row_vals[ci] if ci < len(row_vals) else ""
                    max_c = int(max(4, (cw - 6.0) / char_w_est))
                    fnt = "F2" if (es_total_row or ci == 0) else "F1"
                    _draw_text(ops, cx + 3.5, y + 5.5, _trunc(val, max_c), font=fnt, size=font_sz, rgb=(0.06, 0.09, 0.16))
                    cx += cw

        y -= 16.0

    # Añadir pie de página con numeración a cada página
    total_pages = len(pages_ops)
    for p_idx, p_ops in enumerate(pages_ops):
        p_ops.append("q 0.80 0.84 0.89 RG 0.6 w")
        p_ops.append(f"{margin_x:.1f} 32.0 m {page_w - margin_x:.1f} 32.0 l S Q")
        _draw_text(
            p_ops,
            margin_x,
            20.0,
            f"Documento oficial generado por Portal Operativo {empresa_emisora} | {fecha_gen}",
            font="F1",
            size=7.4,
            rgb=(0.45, 0.50, 0.58),
        )
        _draw_text(
            p_ops,
            page_w - margin_x - 68.0,
            20.0,
            f"Página {p_idx + 1} de {total_pages}",
            font="F2",
            size=7.6,
            rgb=(0.30, 0.36, 0.44),
        )

    # Ensamblar PDF 1.4 multipágina
    # Objetos fijos: 1=Catalog, 2=Pages, 3=Font F1, 4=Font F2; por cada página: page_obj y content_obj
    objs = []
    page_obj_nums = []
    next_obj_num = 5
    page_entries = []
    for p_ops in pages_ops:
        p_num = next_obj_num
        c_num = next_obj_num + 1
        next_obj_num += 2
        page_obj_nums.append(p_num)
        c_bytes = "\n".join(p_ops).encode("cp1252", errors="replace")
        page_entries.append((p_num, c_num, c_bytes))

    kids_str = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    objs.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {total_pages} >>\nendobj\n".encode("ascii"))
    objs.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>\nendobj\n")
    objs.append(b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>\nendobj\n")

    for p_num, c_num, c_bytes in page_entries:
        objs.append(
            f"{p_num} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {int(page_w)} {int(page_h)}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {c_num} 0 R >>\nendobj\n".encode("ascii")
        )
        objs.append(
            f"{c_num} 0 obj\n<< /Length {len(c_bytes)} >>\nstream\n".encode("ascii")
            + c_bytes
            + b"\nendstream\nendobj\n"
        )

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objs) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)


def _col_letter_xlsx(idx_1based: int) -> str:
    res = ""
    n = int(idx_1based)
    while n > 0:
        n, rem = divmod(n - 1, 26)
        res = chr(65 + rem) + res
    return res


def _generar_excel_stdlib_fallback(titulo: str, subtitulo: str, hojas: list, empresa_emisora: str) -> bytes:
    """Generador OOXML (.xlsx) 100% puro en biblioteca estándar como respaldo si openpyxl no está instalado."""
    import io as _io_x
    import zipfile as _zf_x
    from xml.sax.saxutils import escape as _xesc

    def _sheet_name(raw, idx):
        clean = "".join(ch for ch in str(raw or f"Hoja{idx}") if ch not in r'[]:*?\/')
        return (clean.strip() or f"Hoja{idx}")[:31]

    sheet_names = [_sheet_name(h.get("nombre"), i + 1) for i, h in enumerate(hojas)]
    buf = _io_x.BytesIO()
    fecha_gen = datetime.now().strftime("%d/%m/%Y %H:%M")

    with _zf_x.ZipFile(buf, "w", compression=_zf_x.ZIP_DEFLATED) as zf:
        overrides = [
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
        ]
        wb_sheets = []
        wb_rels = []
        for idx in range(len(hojas)):
            s_i = idx + 1
            overrides.append(
                f'<Override PartName="/xl/worksheets/sheet{s_i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            )
            wb_sheets.append(f'<sheet name="{_xesc(sheet_names[idx])}" sheetId="{s_i}" r:id="rId{s_i}"/>')
            wb_rels.append(
                f'<Relationship Id="rId{s_i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{s_i}.xml"/>'
            )
        wb_rels.append(
            f'<Relationship Id="rId{len(hojas) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        )

        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            + "".join(overrides)
            + "</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            "<sheets>" + "".join(wb_sheets) + "</sheets></workbook>",
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(wb_rels)
            + "</Relationships>",
        )
        # Styles: 0=default, 1=title banner, 2=subtitle, 3=table header, 4=zebra/normal text, 5=number 2 dec
        zf.writestr(
            "xl/styles.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<numFmts count="1"><numFmt numFmtId="164" formatCode="#,##0.00"/></numFmts>'
            '<fonts count="4">'
            '<font><sz val="10"/><name val="Calibri"/></font>'
            '<font><b/><sz val="13"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            '<font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            '<font><i/><sz val="9"/><color rgb="FF475569"/><name val="Calibri"/></font>'
            "</fonts>"
            '<fills count="4">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF0F2647"/></patternFill></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF004E89"/></patternFill></fill>'
            "</fills>"
            '<borders count="2">'
            "<border><left/><right/><top/><bottom/><diagonal/></border>"
            '<border><left style="thin"><color rgb="FFCBD5E1"/></left><right style="thin"><color rgb="FFCBD5E1"/></right>'
            '<top style="thin"><color rgb="FFCBD5E1"/></top><bottom style="thin"><color rgb="FFCBD5E1"/></bottom></border>'
            "</borders>"
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="6">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>'
            '<xf numFmtId="0" fontId="3" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
            '<xf numFmtId="0" fontId="2" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1"/>'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1"/>'
            '<xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1"/>'
            "</cellXfs></styleSheet>",
        )

        for idx, h in enumerate(hojas):
            df_h = h.get("df")
            cols = list(df_h.columns) if (df_h is not None and len(df_h.columns) > 0) else ["Detalle"]
            rows_xml = []

            def _cell_str(r_i, c_i, val, style_id=4):
                ref = f"{_col_letter_xlsx(c_i)}{r_i}"
                return f'<c r="{ref}" t="inlineStr" s="{style_id}"><is><t>{_xesc(str(val))}</t></is></c>'

            def _cell_auto(r_i, c_i, val, style_txt=4, style_num=5):
                ref = f"{_col_letter_xlsx(c_i)}{r_i}"
                if isinstance(val, bool):
                    return _cell_str(r_i, c_i, "Sí" if val else "No", style_txt)
                if isinstance(val, (int, float)) and not math.isnan(float(val)):
                    return f'<c r="{ref}" t="n" s="{style_num}"><v>{val}</v></c>'
                s_val = "" if (val is None or str(val).strip().lower() in ("nan", "none", "nat")) else str(val)
                return _cell_str(r_i, c_i, s_val, style_txt)

            r_num = 1
            tit_h = h.get("titulo") or f"{empresa_emisora} — {titulo}"
            rows_xml.append(f'<row r="{r_num}">{_cell_str(r_num, 1, tit_h, 1)}</row>')
            r_num += 1
            sub_h = f"{subtitulo} · Generado: {fecha_gen}" if subtitulo else f"Generado: {fecha_gen}"
            rows_xml.append(f'<row r="{r_num}">{_cell_str(r_num, 1, sub_h, 2)}</row>')
            r_num += 2

            hdr_cells = "".join(_cell_str(r_num, ci + 1, c_n, 3) for ci, c_n in enumerate(cols))
            rows_xml.append(f'<row r="{r_num}">{hdr_cells}</row>')
            r_num += 1

            col_widths = [max(14, len(str(c)) + 4) for c in cols]
            if df_h is not None and not df_h.empty:
                for row_t in df_h.itertuples(index=False, name=None):
                    c_xml = []
                    for ci, val in enumerate(row_t):
                        col_widths[ci] = min(45, max(col_widths[ci], len(str(val or "")) + 3))
                        c_xml.append(_cell_auto(r_num, ci + 1, val))
                    rows_xml.append(f'<row r="{r_num}">{"".join(c_xml)}</row>')
                    r_num += 1

            cols_xml = "<cols>" + "".join(
                f'<col min="{ci+1}" max="{ci+1}" width="{w}" customWidth="1"/>'
                for ci, w in enumerate(col_widths)
            ) + "</cols>"
            ws_xml = (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
                f"{cols_xml}<sheetData>{''.join(rows_xml)}</sheetData></worksheet>"
            )
            zf.writestr(f"xl/worksheets/sheet{idx + 1}.xml", ws_xml)

    return buf.getvalue()


def generar_reporte_excel_bytes(
    titulo: str,
    subtitulo: str = "",
    hojas: Optional[list] = None,
    empresa_emisora: str = "SERVIP SECURITY",
) -> bytes:
    """
    Genera un libro Excel (.xlsx) corporativo y estilizado listo para análisis.
    Usa `openpyxl` si está instalado; en caso contrario usa un generador OOXML estándar sin dependencias.
    - `hojas`: lista de dicts {"nombre": str, "df": pd.DataFrame, "titulo": str (opc.), "kpis": [(lbl, val)] (opc.)}
    """
    hojas = hojas or []
    if not hojas:
        hojas = [{"nombre": "Reporte", "df": None}]

    try:
        import io as _io_xl
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return _generar_excel_stdlib_fallback(titulo, subtitulo, hojas, empresa_emisora)

    wb = Workbook()
    wb.remove(wb.active)
    fecha_gen = datetime.now().strftime("%d/%m/%Y %H:%M")

    fill_title = PatternFill("solid", fgColor="0F2647")
    fill_hdr = PatternFill("solid", fgColor="004E89")
    fill_zebra = PatternFill("solid", fgColor="F8FAFC")
    fill_kpi = PatternFill("solid", fgColor="EFF6FF")
    fill_total = PatternFill("solid", fgColor="E0F2FE")

    font_title = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    font_sub = Font(name="Calibri", size=9.5, italic=True, color="475569")
    font_hdr = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    font_cell = Font(name="Calibri", size=10, color="0F172A")
    font_bold = Font(name="Calibri", size=10, bold=True, color="0F172A")
    font_kpi_l = Font(name="Calibri", size=8.5, bold=True, color="475569")
    font_kpi_v = Font(name="Calibri", size=11, bold=True, color="0F2647")

    thin_s = Side(border_style="thin", color="CBD5E1")
    border_cell = Border(left=thin_s, right=thin_s, top=thin_s, bottom=thin_s)

    used_names = set()
    for idx_h, h in enumerate(hojas):
        raw_n = "".join(ch for ch in str(h.get("nombre") or f"Hoja{idx_h + 1}") if ch not in r'[]:*?\/').strip() or f"Hoja{idx_h + 1}"
        sname = raw_n[:31]
        while sname in used_names:
            sname = f"{raw_n[:28]}_{idx_h + 1}"
        used_names.add(sname)

        ws = wb.create_sheet(title=sname)
        ws.views.sheetView[0].showGridLines = True

        df_h = h.get("df")
        cols = list(df_h.columns) if (df_h is not None and len(df_h.columns) > 0) else ["Detalle"]
        n_cols = max(2, len(cols))

        # Banner de título
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=n_cols)
        c_tit = ws.cell(row=1, column=1, value=f"{empresa_emisora.upper()} — {h.get('titulo') or titulo}")
        c_tit.font = font_title
        c_tit.fill = fill_title
        c_tit.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[1].height = 28

        # Subtítulo
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=n_cols)
        sub_txt = f"{subtitulo}  |  Generado: {fecha_gen}" if subtitulo else f"Generado: {fecha_gen}"
        c_sub = ws.cell(row=2, column=1, value=sub_txt)
        c_sub.font = font_sub
        c_sub.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[2].height = 18

        row_cursor = 4
        kpis_h = h.get("kpis") or []
        if kpis_h:
            for ki, (klbl, kval) in enumerate(kpis_h[:n_cols]):
                col_k = ki + 1
                c_kl = ws.cell(row=row_cursor, column=col_k, value=str(klbl))
                c_kl.font = font_kpi_l
                c_kl.fill = fill_kpi
                c_kl.border = border_cell
                c_kl.alignment = Alignment(horizontal="center", vertical="center")
                c_kv = ws.cell(row=row_cursor + 1, column=col_k, value=str(kval))
                c_kv.font = font_kpi_v
                c_kv.fill = fill_kpi
                c_kv.border = border_cell
                c_kv.alignment = Alignment(horizontal="center", vertical="center")
            ws.row_dimensions[row_cursor].height = 17
            ws.row_dimensions[row_cursor + 1].height = 21
            row_cursor += 3

        hdr_row = row_cursor
        ws.row_dimensions[hdr_row].height = 23
        for ci, col_name in enumerate(cols, start=1):
            ch = ws.cell(row=hdr_row, column=ci, value=str(col_name))
            ch.font = font_hdr
            ch.fill = fill_hdr
            ch.border = border_cell
            ch.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

        col_lens = [max(12, len(str(c)) + 4) for c in cols]
        data_row = hdr_row + 1
        if df_h is not None and not df_h.empty:
            for r_i, row_t in enumerate(df_h.itertuples(index=False, name=None)):
                first_s = str(row_t[0] or "").strip().upper() if row_t else ""
                es_tot = first_s.startswith("TOTAL") or first_s.startswith("(=)")
                ws.row_dimensions[data_row].height = 19.5
                for ci, val in enumerate(row_t, start=1):
                    col_n_low = str(cols[ci - 1]).lower()
                    if isinstance(val, bool):
                        v_clean = "Sí" if val else "No"
                    elif isinstance(val, (int, float)):
                        v_clean = None if math.isnan(float(val)) else val
                    else:
                        s_v = "" if val is None else str(val)
                        v_clean = "" if s_v.strip().lower() in ("nan", "none", "nat") else s_v

                    cell = ws.cell(row=data_row, column=ci, value=v_clean)
                    cell.font = font_bold if (es_tot or ci == 1) else font_cell
                    cell.border = border_cell
                    if es_tot:
                        cell.fill = fill_total
                    elif r_i % 2 == 1:
                        cell.fill = fill_zebra

                    if isinstance(v_clean, (int, float)):
                        if "%" in col_n_low or "pct" in col_n_low:
                            cell.number_format = '0.0"%"'
                        elif isinstance(v_clean, int) and not any(w in col_n_low for w in ("ingreso", "factur", "cobrad", "cost", "gasto", "margen", "benefic", "valor", "importe", "saldo", "salario", "aporte")):
                            cell.number_format = "#,##0"
                        else:
                            cell.number_format = "#,##0.00"
                        cell.alignment = Alignment(horizontal="right", vertical="center")
                    else:
                        cell.alignment = Alignment(horizontal="left", vertical="center")

                    col_lens[ci - 1] = min(46, max(col_lens[ci - 1], len(str(v_clean or "")) + 3))
                data_row += 1

        for ci, w_est in enumerate(col_lens, start=1):
            ws.column_dimensions[get_column_letter(ci)].width = max(13, w_est)

        ws.freeze_panes = ws.cell(row=hdr_row + 1, column=1)
        if df_h is not None and not df_h.empty:
            ws.auto_filter.ref = f"A{hdr_row}:{get_column_letter(len(cols))}{data_row - 1}"

    out_buf = _io_xl.BytesIO()
    wb.save(out_buf)
    return out_buf.getvalue()
