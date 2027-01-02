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
    """Las publicaciones de prueba: son fijas, así que agregar o quitar productos en config no cambia las pruebas."""
    with open(RAIZ / "pruebas/config/publicaciones.csv", encoding="utf-8") as f:
        todas = {p["publicacion_id"]: p for p in csv.DictReader(f)}
    return todas.__getitem__


@pytest.fixture
def copia(tmp_path):
    """Un proyecto de 5 productos con un solo día de precios: las pruebas no dependen del historial real ni lo tocan."""
    shutil.copytree(RAIZ / "pruebas/config", tmp_path / "config")
    shutil.copytree(RAIZ / "sql", tmp_path / "sql")
    shutil.copytree(RAIZ / "pruebas/datos", tmp_path / "datos/precios")
    return tmp_path
