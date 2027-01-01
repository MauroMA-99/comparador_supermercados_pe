"""Dónde viven las tablas. Es lo único que cambia al pasar el proyecto a Databricks.

Equivalencias en un notebook de Databricks:
  ejecutar    spark.sql(sql)
  consultar   [fila.asDict() for fila in spark.sql(sql).collect()]
  agregar     spark.createDataFrame(filas, spark.table(tabla).schema).write.insertInto(tabla)
  reemplazar  INSERT INTO tabla REPLACE USING (claves) SELECT * FROM nuevas
              (Databricks Runtime 16.3 o superior; borra e inserta en un solo paso)
              https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-dml-insert-into
"""
import duckdb


def sentencias(ruta):
    """Separa un .sql en sentencias. Quita antes los comentarios, que pueden llevar punto y coma."""
    with open(ruta, encoding="utf-8") as f:
        sql = "".join(linea for linea in f if not linea.lstrip().startswith("--"))
    return [s for s in sql.split(";") if s.strip()]


class Motor:
    def __init__(self, ruta=":memory:"):
        self.con = duckdb.connect(ruta)

    def ejecutar(self, sql):
        self.con.execute(sql)

    def consultar(self, sql):
        """Devuelve las filas como lista de diccionarios."""
        cursor = self.con.execute(sql)
        columnas = [c[0] for c in cursor.description]
        return [dict(zip(columnas, fila)) for fila in cursor.fetchall()]

    def guion(self, ruta):
        """Ejecuta un archivo .sql con varias sentencias separadas por punto y coma."""
        for sentencia in sentencias(ruta):
            self.ejecutar(sentencia)

    def agregar(self, tabla, filas):
        """Agrega filas (diccionarios) a una tabla que ya existe."""
        if filas:
            columnas = list(filas[0])
            marcas = ", ".join("?" * len(columnas))
            self.con.executemany(
                f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES ({marcas})",
                [[fila[c] for c in columnas] for fila in filas])

    def reemplazar(self, tabla, filas, claves):
        """Cambia las filas que coinciden en las claves por las nuevas, todo o nada."""
        if not filas:
            return
        igual = " AND ".join(f"v.{c} = n.{c}" for c in claves)
        self.ejecutar("BEGIN")
        try:
            self.ejecutar(f"CREATE OR REPLACE TEMP TABLE nuevas AS SELECT * FROM {tabla} LIMIT 0")
            self.agregar("nuevas", filas)
            self.ejecutar(f"DELETE FROM {tabla} AS v WHERE EXISTS (SELECT 1 FROM nuevas AS n WHERE {igual})")
            self.ejecutar(f"INSERT INTO {tabla} SELECT * FROM nuevas")
            self.ejecutar("COMMIT")
        except Exception:
            self.ejecutar("ROLLBACK")
            raise
