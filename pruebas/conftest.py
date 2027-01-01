import csv
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


@pytest.fixture
def respuesta():
    return lambda nombre: next((RAIZ / "pruebas/respuestas").glob(f"{nombre}.*")).read_text(encoding="utf-8")


@pytest.fixture
def pub():
    with open(RAIZ / "config/publicaciones.csv", encoding="utf-8") as f:
        todas = {p["publicacion_id"]: p for p in csv.DictReader(f)}
    return todas.__getitem__


@pytest.fixture
def copia(tmp_path):
    """Una copia del proyecto con un solo día de precios fijo: las pruebas no dependen del historial real ni lo tocan."""
    for carpeta in ("config", "sql"):
        shutil.copytree(RAIZ / carpeta, tmp_path / carpeta)
    shutil.copytree(RAIZ / "pruebas/datos", tmp_path / "datos/precios")
    return tmp_path
