from datetime import datetime, timedelta
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from database import get_connection

FEATURE_COLUMNS = [
    "antiguedad_meses",
    "distancia_domicilio_km",
    "horas_extra_30d",
    "turnos_nocturnos_30d",
    "faltas_30d",
    "fuera_geocerca_30d",
    "puestos_distintos_30d",
]

FEATURE_LABELS = {
    "antiguedad_meses": "Antigüedad (meses)",
    "distancia_domicilio_km": "Distancia domicilio-puesto (km)",
    "horas_extra_30d": "Horas extra acumuladas (30d)",
    "turnos_nocturnos_30d": "Turnos nocturnos (30d)",
    "faltas_30d": "Faltas disciplinarias (30d)",
    "fuera_geocerca_30d": "Fichajes fuera de geocerca (30d)",
    "puestos_distintos_30d": "Rotación de puestos asignados (30d)",
}


def _generar_dataset_historico_entrenamiento(n_samples: int = 500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    antiguedad = rng.uniform(1.0, 48.0, n_samples)
    distancia = rng.uniform(2.0, 45.0, n_samples)
    horas_extra = rng.gamma(shape=2.0, scale=8.0, size=n_samples).clip(0, 60)
    turnos_noche = rng.integers(0, 16, n_samples)
    faltas = rng.poisson(lam=0.9, size=n_samples).clip(0, 6)
    fuera_geo = rng.poisson(lam=0.4, size=n_samples).clip(0, 5)
    puestos_dist = rng.integers(1, 5, n_samples)

    logit = (
        -2.6
        - 0.055 * antiguedad
        + 0.055 * distancia
        + 0.085 * horas_extra
        + 0.14 * turnos_noche
        + 0.72 * faltas
        + 0.65 * fuera_geo
        + 0.35 * (puestos_dist - 1)
        + rng.normal(0, 0.45, n_samples)
    )
    prob = 1.0 / (1.0 + np.exp(-logit))
    abandono = (rng.uniform(0, 1, n_samples) < prob).astype(int)

    return pd.DataFrame(
        {
            "antiguedad_meses": np.round(antiguedad, 1),
            "distancia_domicilio_km": np.round(distancia, 1),
            "horas_extra_30d": np.round(horas_extra, 1),
            "turnos_nocturnos_30d": turnos_noche,
            "faltas_30d": faltas,
            "fuera_geocerca_30d": fuera_geo,
            "puestos_distintos_30d": puestos_dist,
            "abandono": abandono,
        }
    )


def entrenar_modelo_rotacion() -> Tuple[RandomForestClassifier, Dict[str, float], pd.DataFrame]:
    df_hist = _generar_dataset_historico_entrenamiento()
    X = df_hist[FEATURE_COLUMNS]
    y = df_hist["abandono"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )

    modelo = RandomForestClassifier(
        n_estimators=180,
        max_depth=7,
        min_samples_leaf=4,
        random_state=42,
    )
    modelo.fit(X_train, y_train)

    probs_test = modelo.predict_proba(X_test)[:, 1]
    auc = round(float(roc_auc_score(y_test, probs_test)), 3)
    accuracy = round(float(modelo.score(X_test, y_test)), 3)

    importancias = pd.DataFrame(
        {
            "variable": [FEATURE_LABELS[c] for c in FEATURE_COLUMNS],
            "importancia_pct": np.round(modelo.feature_importances_ * 100.0, 1),
        }
    ).sort_values("importancia_pct", ascending=False)

    metricas = {"roc_auc": auc, "accuracy": accuracy, "muestras_entrenamiento": len(df_hist)}
    return modelo, metricas, importancias


def extraer_features_empleados_sqlite() -> pd.DataFrame:
    conn = get_connection()
    empleados = pd.read_sql_query(
        """
        SELECT id AS empleado_id, codigo, nombre, antiguedad_meses, distancia_domicilio_km
        FROM empleados
        WHERE activo = 1
        """,
        conn,
    )
    fecha_corte = (datetime.now() - timedelta(days=30)).isoformat(timespec="seconds")

    fichajes = pd.read_sql_query(
        """
        SELECT empleado_id, puesto_id, en_geocerca, horas_extra, horas_nocturnas
        FROM fichajes
        WHERE entrada >= ?
        """,
        conn,
        params=(fecha_corte,),
    )
    faltas = pd.read_sql_query(
        """
        SELECT empleado_id, gravedad
        FROM faltas_disciplinarias
        WHERE fecha >= ?
        """,
        conn,
        params=(fecha_corte,),
    )
    conn.close()

    registros: List[Dict] = []
    for _, emp in empleados.iterrows():
        eid = emp["empleado_id"]
        f_emp = fichajes[fichajes["empleado_id"] == eid]
        fd_emp = faltas[faltas["empleado_id"] == eid]

        horas_extra_30d = float(f_emp["horas_extra"].fillna(0).sum()) if not f_emp.empty else 0.0
        turnos_nocturnos_30d = int((f_emp["horas_nocturnas"].fillna(0) > 0).sum()) if not f_emp.empty else 0
        fuera_geocerca_30d = int((f_emp["en_geocerca"] == 0).sum()) if not f_emp.empty else 0
        puestos_distintos_30d = int(f_emp["puesto_id"].nunique()) if not f_emp.empty else 1
        faltas_30d = int(len(fd_emp))

        registros.append(
            {
                "empleado_id": eid,
                "codigo": emp["codigo"],
                "nombre": emp["nombre"],
                "antiguedad_meses": float(emp["antiguedad_meses"]),
                "distancia_domicilio_km": float(emp["distancia_domicilio_km"]),
                "horas_extra_30d": round(horas_extra_30d, 1),
                "turnos_nocturnos_30d": turnos_nocturnos_30d,
                "faltas_30d": faltas_30d,
                "fuera_geocerca_30d": fuera_geocerca_30d,
                "puestos_distintos_30d": max(1, puestos_distintos_30d),
            }
        )

    return pd.DataFrame(registros)


def _diagnosticar_factores(row: pd.Series) -> str:
    motivos = []
    if row["horas_extra_30d"] >= 16:
        motivos.append(f"Fatiga por extras ({row['horas_extra_30d']:.0f} h)")
    if row["turnos_nocturnos_30d"] >= 4:
        motivos.append(f"Alta carga nocturna ({int(row['turnos_nocturnos_30d'])} turnos)")
    if row["distancia_domicilio_km"] >= 22:
        motivos.append(f"Traslado largo ({row['distancia_domicilio_km']:.0f} km)")
    if row["faltas_30d"] >= 2:
        motivos.append(f"Incidencias disciplinarias ({int(row['faltas_30d'])})")
    if row["fuera_geocerca_30d"] >= 1:
        motivos.append("Marcajes fuera de geocerca")
    if row["antiguedad_meses"] < 6:
        motivos.append("Periodo crítico inicial (<6 meses)")
    if row["puestos_distintos_30d"] >= 3:
        motivos.append("Rotación excesiva de puestos")
    return " | ".join(motivos) if motivos else "Parámetros operativos estables"


def _clasificar_riesgo(prob_pct: float) -> str:
    if prob_pct >= 75:
        return "🔴 Crítico"
    if prob_pct >= 50:
        return "🟠 Alto"
    if prob_pct >= 30:
        return "🟡 Medio"
    return "🟢 Bajo"


def predecir_riesgo_plantilla() -> Tuple[pd.DataFrame, Dict[str, float], pd.DataFrame, RandomForestClassifier]:
    modelo, metricas, importancias = entrenar_modelo_rotacion()
    df_emp = extraer_features_empleados_sqlite()

    if df_emp.empty:
        return df_emp, metricas, importancias, modelo

    probs = modelo.predict_proba(df_emp[FEATURE_COLUMNS])[:, 1] * 100.0
    df_emp["riesgo_rotacion_pct"] = np.round(probs, 1)
    df_emp["nivel_riesgo"] = df_emp["riesgo_rotacion_pct"].apply(_clasificar_riesgo)
    df_emp["factores_clave"] = df_emp.apply(_diagnosticar_factores, axis=1)
    df_emp = df_emp.sort_values("riesgo_rotacion_pct", ascending=False).reset_index(drop=True)

    return df_emp, metricas, importancias, modelo
