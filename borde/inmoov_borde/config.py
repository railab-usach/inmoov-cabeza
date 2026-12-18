"""Configuración del borde: variables del .env, validadas con pydantic al arrancar (ADR-0009)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

RAIZ = Path(__file__).resolve().parents[2]


class Ajustes(BaseModel):
    MQTT_HOST: str = "hp-node-01"
    MQTT_PORT: int = Field(1884, ge=1, le=65535)  # el broker del gemelo (GEMELO_MQTT_PORT) mientras no exista S-05
    SALIDA_SERVOS: Literal["gemelo", "registro", "nula", "serial"] = "gemelo"
    SERVOS_YAML: Path = RAIZ / "config" / "servos.yaml"
    ANIM_HZ: int = Field(50, ge=10, le=200)  # ritmo del mezclador (el firmware va a 50 Hz, RNF-02)
    POSE_HZ: int = Field(25, ge=1, le=50)  # ritmo de publicación al gemelo (contrato MQTT)
    ANIM_SEMILLA: int | None = None  # fija el azar para repetir una corrida
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING"] = "INFO"


def leer_env(ruta: Path) -> dict[str, str]:
    if not ruta.exists():
        return {}
    pares = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("#") and "=" in linea:
            k, v = linea.split("=", 1)
            pares[k.strip()] = v.strip()
    return pares


def cargar(ruta_env: Path | None = None) -> Ajustes:
    datos = leer_env(ruta_env or Path.cwd() / ".env")
    datos.update({k: v for k, v in os.environ.items() if k in Ajustes.model_fields})
    datos = {k: v for k, v in datos.items() if k in Ajustes.model_fields and v != ""}
    try:
        return Ajustes(**datos)
    except ValidationError as e:
        raise SystemExit(f"Configuración inválida en .env o en el entorno:\n{e}") from None
