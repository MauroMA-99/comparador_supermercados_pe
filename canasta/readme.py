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
GRUPOS = ["Menestras", "Lácteos", "Enlatados", "Galletas", "Limpieza"]  # el orden en que salen


def celda(fila, publicada, menor_venta):
    """menor_venta: (cantidad, precio por unidad) de lo mínimo que vende esa tienda ese día."""
    if not publicada:
        return "—<br><sub>no está en su web</sub>"
    if menor_venta is None:
        return f"—<br><sub>sin dato{NB}hoy</sub>"
    if fila["costo_total"] is None:
        return f"—<br><sub>solo pack{NB}de{NB}{menor_venta[0]}</sub>"
    texto = f"{fila['costo_total']:.2f}"
    texto = f"🟢{NB}<b>{texto}</b>" if fila["es_mas_barato"] else texto
    if fila["cantidad"] == 1:
        return texto
    flecha = f"{NB}↓" if fila["costo_unidad"] < menor_venta[1] else ""
    return f"{texto}<br><sub>{fila['costo_unidad']:.2f}{NB}c/u{flecha}</sub>"


def momento(carga_id, fecha):
    """'20270101-184512' -> '1 de enero de 2027, 6:45 p. m. (hora de Perú)'."""
    dia = f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"
    try:
        t = datetime.strptime(carga_id, "%Y%m%d-%H%M%S")
    except ValueError:  # precios anotados a mano: no tienen hora
        return dia
    return f"{dia}, {t.hour % 12 or 12}:{t:%M}{NB}{'a' if t.hour < 12 else 'p'}.{NB}m. (hora de Perú)"


def ancla(titulo):
    """El enlace interno que GitHub le pone a un título: 'Milo, 700 g' -> '#milo-700-g'."""
    return "#" + re.sub(r"[^\w\- ]", "", titulo.lower()).replace(" ", "-")


def fuente(paginas):
    """Enlaces a las páginas de un producto. paginas: {tienda: [(unidades, página)]}."""
    partes = []
    for tienda in TIENDAS:
        if paginas.get(tienda):
            sueltas = [f"[{tienda}]({pagina})" for n, pagina in paginas[tienda] if n == 1] or [tienda]
            packs = [f"[pack{NB}de{NB}{n}]({pagina})" for n, pagina in paginas[tienda] if n > 1]
            partes.append(sueltas[0] + (f" ({', '.join(packs)})" if packs else ""))
    return f"<sub>Fuente: {' · '.join(partes)}</sub>"


def y_lista(textos):
    return textos[0] if len(textos) == 1 else f"{', '.join(textos[:-1])} y {textos[-1]}"


def resumen_de_grupos(filas):
    """Por cada grupo, la tienda más barata y la más cara del día. Solo cuentan las que tienen los cinco productos."""
    grupos = {}
    for f in filas:
        grupos.setdefault(f["grupo"], []).append(f)
    lineas = ["| Grupo | El más barato | El más caro |", "|:--|:--|:--|"]
    for grupo, tiendas in grupos.items():
        completas = [t for t in tiendas if t["completa"]]
        if not completas:
            lineas.append(f"| **{grupo}** | sin datos completos | |")
            continue
        extremos = []
        for costo in (min(t["costo"] for t in completas), max(t["costo"] for t in completas)):
            iguales = [t for t in completas if t["costo"] == costo]
            nombres = y_lista([n for n in TIENDAS if n in {t["tienda"] for t in iguales}])
            sobre = f" <sub>(+{iguales[0]['pct_mas_caro']}{NB}%)</sub>" if iguales[0]["pct_mas_caro"] else ""
            extremos.append(f"{nombres}<br>S/{NB}{costo:.2f}{sobre}")
        lineas.append(f"| **{grupo}** | {extremos[0]} | {extremos[1]} |")
    return "\n".join(lineas)


def dibujo(p, n):
    """El dibujo del pack si existe (leche-6.svg); si no, el de una unidad."""
    pack = f"{p['dibujo']}-{n}.svg"
    return f"docs/dibujos/{pack if (DIBUJOS / pack).exists() else p['dibujo'] + '.svg'}"


def cuadro(p, costos, paginas, menores):
    """El cuadro de un producto: una fila por cantidad y una columna por tienda."""
    logos = " | ".join(f'<img src="{url}" width="{ancho}" alt="{t}">' for t, (url, ancho) in TIENDAS.items())
    filas = [f"### {p['titulo']}", "", f"| Llevas | {logos} |", "|:--:|" + ":--:|" * len(TIENDAS)]
    for n in p["cantidades"]:
        nombre = p["singular"] if n == 1 else p["plural"]
        celdas = [celda(costos[(p["producto"], n, t)], t in paginas, menores.get((p["producto"], t))) for t in TIENDAS]
        filas.append(f'| <img src="{dibujo(p, n)}" width="84" alt="{p["titulo"]}"><br><b>{n}{NB}{nombre}</b> | '
                     + " | ".join(celdas) + " |")
    return "\n".join(filas) + "\n\n" + fuente(paginas)


def escribir(motor, ruta, productos):
    fecha = motor.consultar("SELECT MAX(fecha) AS fecha FROM canasta_gold.costo_por_cantidad")[0]["fecha"]
    costos = {(f["producto"], f["cantidad"], f["tienda"]): f for f in motor.consultar(
        f"SELECT * FROM canasta_gold.costo_por_cantidad WHERE fecha = DATE '{fecha}'")}
    paginas = {producto: {} for producto in productos}
    publicaciones = motor.consultar("SELECT * FROM canasta_silver.publicaciones ORDER BY unidades_por_pack")
    for f in publicaciones:
        paginas[f["producto"]].setdefault(f["tienda"], []).append((f["unidades_por_pack"], f["pagina"]))
    ultima = motor.consultar(f"SELECT MAX(carga_id) AS id FROM canasta_silver.precios WHERE fecha = DATE '{fecha}'")[0]["id"]
    menores = {}
    for f in motor.consultar(f"""SELECT producto, tienda, cantidad, precio_unidad FROM canasta_silver.precios
                                 WHERE fecha = DATE '{fecha}' AND disponible AND tipo <> 'escalon' ORDER BY cantidad"""):
        menores.setdefault((f["producto"], f["tienda"]), (f["cantidad"], f["precio_unidad"]))

    grupos = [f for f in motor.consultar(f"SELECT * FROM canasta_gold.canasta_diaria WHERE fecha = DATE '{fecha}'") if f["grupo"] in GRUPOS]
    con_cuadro = sorted((p for p in productos.values() if p["orden_cuadro"]), key=lambda p: int(p["orden_cuadro"]))
    valores = {
        "actualizado": momento(ultima, fecha),
        "productos": len(productos),
        "paginas": len(publicaciones),
        "resumen_de_grupos": resumen_de_grupos(sorted(grupos, key=lambda f: GRUPOS.index(f["grupo"]))),
        "indice_de_cuadros": " · ".join(f"[{p['corto']}]({ancla(p['titulo'])})" for p in con_cuadro),
        "cuadros": "\n\n".join(cuadro(p, costos, paginas[p["producto"]], menores) for p in con_cuadro),
    }
    texto = re.sub(r"\{\{(\w+)\}\}", lambda m: str(valores[m.group(1)]), PLANTILLA.read_text(encoding="utf-8"))
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)
