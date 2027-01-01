import csv
import shutil
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))


@pytest.fixture
def respuesta():
    return lambda nombre: (RAIZ / f"pruebas/respuestas/{nombre}.json").read_text(encoding="utf-8")


@pytest.fixture
def pub():
    with open(RAIZ / "config/publicaciones.csv", encoding="utf-8") as f:
        todas = {p["publicacion_id"]: p for p in csv.DictReader(f)}
    return todas.__getitem__


@pytest.fixture
def copia(tmp_path):
    """Una copia del proyecto, para que las pruebas nunca toquen el historial real."""
    for carpeta in ("config", "sql", "datos/precios"):
        shutil.copytree(RAIZ / carpeta, tmp_path / carpeta)
    return tmp_path
