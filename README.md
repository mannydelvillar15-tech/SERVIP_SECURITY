# Control Operativo v3 — Seguridad Física B2B (Multi-Rol + Permisos + Garitas Wi-Fi/4G)

## Novedades de la versión 3.0
- **Inicio y cierre de sesión seguros** (`auth.py` con PBKDF2-SHA256) y separación de roles (`ADMIN`, `SUPERVISOR`, `EMPLEADO`).
- **Control granular de permisos por sección:** el administrador activa o desactiva en vivo qué módulos ve cada empleado o supervisor.
- **Portal del Vigilante (`💰 Mis Horas y Cobro Estimado`):** muestra sus horas acumuladas (ordinarias, extra y nocturnas), días, localidades/puestos y desglose exacto del importe estimado a cobrar.
- **Monitor de Garitas en Vivo (`🖥️`):** visible para supervisores y administradores con todos los fichajes recibidos automáticamente desde las máquinas RFID (indicando si entraron por `WIFI_CLIENTE`, `4G_AUTONOMO` u `OFFLINE_SYNC`).
- **Firmware híbrido Wi-Fi + 4G + Cola Offline** (`firmware/esp32_dual_wifi_4g_rfid.ino`) listo para placa **LILYGO T-SIM7600 + MFRC522**.

## Cuentas iniciales de demostración
- **Administrador:** `admin` / `admin123`
- **Supervisor:** `supervisor` / `super123`
- **Vigilante (Sevilla):** `carlos` / `vig123`
- **Vigilante (Rute):** `jorge` / `vig123`

## Instalación y ejecución
```bash
pip install -r requirements.txt
streamlit run app.py
```
En otra terminal para recibir fichajes automáticos desde las máquinas RFID de las garitas:
```bash
uvicorn api_hardware:app --host 0.0.0.0 --port 8000 --reload
```
