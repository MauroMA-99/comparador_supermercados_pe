import itertools
import random
from decimal import Decimal as D

from canasta.gold import costo_minimo


def por_fuerza_bruta(ofertas, n):
    fijas = [(c, p) for c, p, tipo in ofertas if tipo != "escalon"]
    totales = [sum(k * p for k, (_, p) in zip(veces, fijas))
               for veces in itertools.product(*(range(n // c + 1) for c, _ in fijas))
               if sum(k * c for k, (c, _) in zip(veces, fijas)) == n]
    return min(totales, default=None)


def test_fideos_de_metro():
    ofertas = [(1, D("5.20"), "unidad"), (2, D("9.90"), "pack"), (3, D("14.30"), "pack"), (6, D("28.30"), "pack")]
    assert [costo_minimo(ofertas, n) for n in (1, 2, 3, 4, 6)] == [D("5.20"), D("9.90"), D("14.30"), D("19.50"), D("28.30")]


def test_precio_por_cantidad_de_makro():
    ofertas = [(6, D("33.00"), "pack"), (12, D("60.00"), "escalon")]
    assert [costo_minimo(ofertas, n) for n in (1, 3, 6, 12, 18)] == [None, None, D("33.00"), D("60.00"), D("90.00")]


def test_promo_de_dos_por_un_precio():
    """Suavizante en Tottus, 2 por 44.90: la tercera botella se paga a precio normal."""
    ofertas = [(1, D("29.90"), "unidad"), (2, D("44.90"), "promo")]
    assert [costo_minimo(ofertas, n) for n in (1, 2, 3, 4)] == [D("29.90"), D("44.90"), D("74.80"), D("89.80")]


def test_sin_ofertas():
    assert costo_minimo([], 3) is None


def test_contra_fuerza_bruta():
    azar = random.Random(7)
    for _ in range(300):
        ofertas = [(c, D(azar.randint(100, 9000)) / 100, "pack") for c in azar.sample(range(1, 7), azar.randint(1, 4))]
        n = azar.randint(1, 12)
        assert costo_minimo(ofertas, n) == por_fuerza_bruta(ofertas, n)
