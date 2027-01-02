"""El comando que muestra los enlaces de los 10 productos."""
import enlaces
from canasta import readme


def test_los_diez_productos_con_sus_enlaces(capsys):
    enlaces.main()
    texto = capsys.readouterr().out
    nombres = {p["producto"] for p in enlaces.productos_con_cuadro()}
    paginas = [p["pagina"] for p in enlaces.leer(enlaces.RAIZ / "config/publicaciones.csv") if p["producto"] in nombres]
    assert len(nombres) == 10
    assert sorted(l.strip() for l in texto.splitlines() if "https://" in l) == sorted(paginas)
    assert "sin precio guardado" not in texto
    assert enlaces.TIENDAS == list(readme.TIENDAS)


def test_elegir_por_numero_o_palabra():
    todos = enlaces.productos_con_cuadro()
    assert [p["orden_cuadro"] for p in enlaces.elegir(todos, "3")] == ["3"]
    assert {p["corto"] for p in enlaces.elegir(todos, "Leche")} == {"Leche", "Leche condensada"}
    assert enlaces.elegir(todos, "pan") == []


def test_texto_del_precio():
    lata = {"singular": "lata", "plural": "latas"}
    oferta = lambda n, tipo, total, hay="true": {"cantidad": n, "tipo": tipo, "precio_total": total, "disponible": hay}
    assert enlaces.texto_precio(oferta("1", "unidad", "4.00"), lata) == "1 lata: S/ 4.00"
    assert enlaces.texto_precio(oferta("6", "pack", "22.90"), lata) == "pack de 6 latas: S/ 22.90 (3.82 c/u)"
    assert enlaces.texto_precio(oferta("3", "escalon", "15.30", "false"), lata) == "llevando 3 latas: S/ 15.30 (5.10 c/u), agotado"
