"""Escribe el README.md. Los textos salen de plantilla_readme.md y las cifras, de gold."""
import re
from datetime import datetime
from pathlib import Path

PLANTILLA = Path(__file__).parent / "plantilla_readme.md"
DIBUJOS = Path(__file__).parent.parent / "docs/dibujos"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
NB = "\u00a0"  # espacio que no se parte en dos líneas
COMMONS = "https://upload.wikimedia.org/wikipedia/commons"
VEA = "https://plazavea.vteximg.com.br/arquivos"

TIENDAS = {  # tienda: (logo, ancho en pixeles). Este es el orden de las columnas.
    "Makro": (f"{VEA}/logo-makro-blue-inactive.svg", 84),
    "Plaza Vea": (f"{VEA}/LogoPlazaVeaV2.svg", 84),
    "Metro": (f"{COMMONS}/c/c0/Logo_Metro_Cencosud.png", 54),
    "Tottus": (f"{COMMONS}/d/d4/Logo_Tottus.png", 92),
    "Wong": (f"{COMMONS}/7/76/Logo_Wong_Cencosud.png", 54),
}
LOGOS = [f'<img src="{url}" width="{ancho}" alt="{t}">' for t, (url, ancho) in TIENDAS.items()]
GRUPOS = ["Menestras", "Lácteos", "Enlatados", "Galletas", "Limpieza"]  # el orden en que salen


# ---------- textos ----------

def dia(fecha):
    return f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"


def momento(carga_id, fecha):
    """'20270101-184512' -> '1 de enero de 2027, 6:45 p. m. (hora de Perú)'."""
    try:
        t = datetime.strptime(carga_id, "%Y%m%d-%H%M%S")
    except ValueError:  # precios anotados a mano: no tienen hora
        return dia(fecha)
    return f"{dia(fecha)}, {t.hour % 12 or 12}:{t:%M}{NB}{'a' if t.hour < 12 else 'p'}.{NB}m. (hora de Perú)"


def ancla(titulo):
    """El enlace interno que GitHub le pone a un título: 'Milo, 700 g' -> '#milo-700-g'."""
    return "#" + re.sub(r"[^\w\- ]", "", titulo.lower()).replace(" ", "-")


def y_lista(textos):
    return textos[0] if len(textos) == 1 else f"{', '.join(textos[:-1])} y {textos[-1]}"


def precio_en(costos, elegir):
    """El menor o el mayor de {tienda: costo}, con quién lo tiene: 'S/ 14.50 en Metro y Wong'."""
    if not costos:
        return "sin dato"
    costo = elegir(costos.values())
    return f"S/{NB}{costo:.2f} en {y_lista([t for t in TIENDAS if costos.get(t) == costo])}"


# ---------- celdas ----------

def dibujo(p, n):
    """El dibujo del pack si existe (leche-6.svg); si no, el de una unidad."""
    pack = f"{p['dibujo']}-{n}.svg"
    return f"docs/dibujos/{pack if (DIBUJOS / pack).exists() else p['dibujo'] + '.svg'}"


def etiqueta(p, n=1):
    """El inicio de una fila: dibujo, nombre, marca y tamaño. Si el nombre ya trae la marca ('Oreo'), no la repite."""
    nombre = p["corto"] if n == 1 else f"{p['corto']} ({n}{NB}{p['plural']})"
    tamano = p["titulo"].rsplit(", ", 1)[1].replace(" ", NB)
    detalle = tamano if p["marca"] in p["corto"] else f"{p['marca']}, {tamano}"
    return f'<img src="{dibujo(p, n)}" width="64" alt="{p["titulo"]}"><br><b>{nombre}</b><br><sub>{detalle}</sub>'


def celda(fila, publicada, menor_venta, agotado=False):
    """menor_venta: (cantidad, precio por unidad) de lo mínimo que vende esa tienda ese día."""
    if not publicada:
        return "—<br><sub>no está en su web</sub>"
    if menor_venta is None:
        return f"—<br><sub>{'agotado' if agotado else f'sin dato{NB}hoy'}</sub>"
    if fila["costo_total"] is None:
        return f"—<br><sub>solo pack{NB}de{NB}{menor_venta[0]}</sub>"
    texto = f"{fila['costo_total']:.2f}"
    texto = f"🟢{NB}<b>{texto}</b>" if fila["es_mas_barato"] else texto
    if fila["cantidad"] == 1:
        return texto
    flecha = f"{NB}↓" if fila["costo_unidad"] < menor_venta[1] else ""
    return f"{texto}<br><sub>{fila['costo_unidad']:.2f}{NB}c/u{flecha}</sub>"


def totales(canasta, tienen, de):
    """Lo que cuesta un grupo en cada tienda. canasta: {tienda: su fila de canasta_diaria}; tienen: {tienda: cuántos productos}."""
    menor, celdas = min((f["costo"] for f in canasta.values() if f["completa"]), default=None), []
    for tienda in TIENDAS:
        f = canasta[tienda]
        if not f["completa"]:
            celdas.append(f"—<br><sub>tiene{NB}{tienen[tienda]}{NB}de{NB}{de}</sub>")
        elif f["costo"] == menor:
            celdas.append(f"🟢{NB}<b>{menor:.2f}</b>")
        else:
            celdas.append(f"{f['costo']:.2f}<br><sub>+{f['pct_mas_caro']}{NB}%</sub>")
    return celdas


# ---------- cuadros ----------

def tabla(titulos, filas):
    lineas = [f"| {' | '.join(celdas)} |" for celdas in [titulos, *filas]]
    return "\n".join([lineas[0], "|" + ":--:|" * len(titulos), *lineas[1:]])


def fuente(paginas):
    """Enlaces a las páginas de un producto. paginas: {tienda: [(unidades, página)]}."""
    partes = []
    for tienda in TIENDAS:
        if paginas.get(tienda):
            sueltas = [f"[{tienda}]({pagina})" for n, pagina in paginas[tienda] if n == 1] or [tienda]
            packs = [f"[pack{NB}de{NB}{n}]({pagina})" for n, pagina in paginas[tienda] if n > 1]
            partes.append(sueltas[0] + (f" ({', '.join(packs)})" if packs else ""))
    return f"<sub>Fuente: {' · '.join(partes)}</sub>"


def escribir(motor, ruta, productos):
    fecha = motor.consultar("SELECT MAX(fecha) AS fecha FROM canasta_gold.costo_por_cantidad")[0]["fecha"]
    gold = {(f["producto"], f["cantidad"], f["tienda"]): f for f in motor.consultar(
        f"SELECT * FROM canasta_gold.costo_por_cantidad WHERE fecha = DATE '{fecha}'")}
    precios = motor.consultar(f"SELECT * FROM canasta_silver.precios WHERE fecha = DATE '{fecha}' ORDER BY cantidad")
    publicaciones = motor.consultar("SELECT * FROM canasta_silver.publicaciones ORDER BY unidades_por_pack")
    paginas, menores = {producto: {} for producto in productos}, {}
    for f in publicaciones:
        paginas[f["producto"]].setdefault(f["tienda"], []).append((f["unidades_por_pack"], f["pagina"]))
    for f in precios:
        if f["disponible"] and f["tipo"] != "escalon":
            menores.setdefault((f["producto"], f["tienda"]), (f["cantidad"], f["precio_unidad"]))
    agotados = {(f["producto"], f["tienda"]) for f in precios if not f["disponible"]}
    canastas = {}
    for f in motor.consultar(f"SELECT * FROM canasta_gold.canasta_diaria WHERE fecha = DATE '{fecha}'"):
        canastas.setdefault(f["grupo"], {})[f["tienda"]] = f

    def celdas(p, n):
        """Las cinco celdas de un producto en esa cantidad."""
        return [celda(gold[p["producto"], n, t], t in paginas[p["producto"]], menores.get((p["producto"], t)),
                      (p["producto"], t) in agotados) for t in TIENDAS]

    def costos(p, n, dato="costo_total"):
        return {t: gold[p["producto"], n, t][dato] for t in TIENDAS if gold[p["producto"], n, t][dato] is not None}

    def por_cantidad(p):
        """Una fila por cada cantidad del producto."""
        nombre = lambda n: f"{n}{NB}{p['singular'] if n == 1 else p['plural']}"
        filas = [[f'<img src="{dibujo(p, n)}" width="84" alt="{p["titulo"]}"><br><b>{nombre(n)}</b>', *celdas(p, n)] for n in p["cantidades"]]
        return f"### {p['titulo']}\n\n{tabla(['Llevas', *LOGOS], filas)}\n\n{fuente(paginas[p['producto']])}"

    cuadros_de_grupo, resumen = dict.fromkeys((f"cuadro_{g.lower()}" for g in GRUPOS), ""), []
    for grupo in (g for g in GRUPOS if g in canastas):
        suyos = [(p, int(p["cantidad_grupo"])) for p in productos.values() if p["grupo"] == grupo]
        juntos = totales(canastas[grupo], {t: sum(t in costos(p, n) for p, n in suyos) for t in TIENDAS}, len(suyos))
        cuadros_de_grupo[f"cuadro_{grupo.lower()}"] = tabla(
            ["Producto", *LOGOS], [[etiqueta(p, n), *celdas(p, n)] for p, n in suyos] + [["<b>Los cinco juntos</b>", *juntos]])
        resumen.append([f'<img src="{dibujo(suyos[0][0], 1)}" width="64" alt="{grupo}"><br>[**{grupo}**]({ancla(grupo)})', *juntos])

    def diferencia(p):
        """Cuánto más cuesta una unidad en la tienda más cara que en la más barata, en %."""
        una = costos(p, 1).values()
        return (max(una) / min(una) - 1) * 100 if una else 0

    lista = sorted((p for p in productos.values() if p["en_lista"]), key=diferencia, reverse=True)
    con_cuadro = sorted((p for p in productos.values() if p["orden_cuadro"]), key=lambda p: int(p["orden_cuadro"]))
    mayor, leche = lista[0], con_cuadro[0]
    cada_una = {n: costos(leche, n, "costo_unidad") for n in leche["cantidades"] if costos(leche, n)}
    conviene = min(cada_una, key=lambda n: min(cada_una[n].values()), default=1)
    valores = {
        "actualizado": momento(max(f["carga_id"] for f in precios), fecha),
        "dia": dia(fecha),
        "productos": len(productos),
        "paginas": len(publicaciones),
        "cuadro_de_grupos": tabla(["Grupo", *LOGOS], resumen),
        **cuadros_de_grupo,
        "lista": len(lista),
        "pasan_de_10": sum(diferencia(p) > 10 for p in lista),
        "mayor_diferencia": f"{mayor['corto']}{'' if mayor['marca'] in mayor['corto'] else ' ' + mayor['marca']}: "
                            f"{precio_en(costos(mayor, 1), min)} y {precio_en(costos(mayor, 1), max)}",
        "cuadro_de_la_lista": tabla(["1 unidad", *LOGOS, "Diferencia"],
                                    [[etiqueta(p), *celdas(p, 1), f"<b>{diferencia(p):.0f}{NB}%</b>"] for p in lista]),
        "leche_una": precio_en(costos(leche, 1), max),
        "leche_varias": f"{precio_en(cada_una.get(conviene, {}), min)} si llevas {conviene}",
        "indice_de_cuadros": " · ".join(f"[{p['corto']}]({ancla(p['titulo'])})" for p in con_cuadro),
        "cuadros": "\n\n".join(por_cantidad(p) for p in con_cuadro),
    }
    texto = re.sub(r"\{\{(\w+)\}\}", lambda m: str(valores[m.group(1)]), PLANTILLA.read_text(encoding="utf-8"))
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)
