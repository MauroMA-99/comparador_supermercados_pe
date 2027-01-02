"""Dónde viven las tablas: DuckDB en GitHub Actions, Delta en Databricks.

Las dos clases tienen los mismos métodos, así que bronze, silver y gold no saben cuál usan.
"""


def sentencias(ruta):
    """Separa un .sql en sentencias. Quita antes los comentarios, que pueden llevar punto y coma."""
    with open(ruta, encoding="utf-8") as f:
        sql = "".join(linea for linea in f if not linea.lstrip().startswith("--"))
    return [s for s in sql.split(";") if s.strip()]


class Motor:
    """DuckDB: una base en memoria que se arma en cada corrida."""

    def __init__(self, ruta=":memory:"):
        import duckdb  # aquí y no arriba: en Databricks no hace falta instalarlo
        self.con = duckdb.connect(ruta)
        self.con.execute("CREATE TYPE TIMESTAMP_NTZ AS TIMESTAMP")  # fecha y hora sin zona, como se llama en Databricks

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

    def reemplazar(self, tabla, filas, claves=()):
        """Cambia las filas que coinciden en las claves por las nuevas, todo o nada. Sin claves, cambia la tabla entera."""
        if not filas:
            return
        igual = " AND ".join(f"v.{c} = n.{c}" for c in claves) or "TRUE"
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


class MotorDatabricks:
    """Tablas Delta: quedan guardadas entre una corrida y otra."""

    def __init__(self, spark):
        self.spark = spark

    def ejecutar(self, sql):
        self.spark.sql(sql)

    def consultar(self, sql):
        return [fila.asDict() for fila in self.spark.sql(sql).collect()]

    guion = Motor.guion

    def agregar(self, tabla, filas):
        if filas:
            self._vista(tabla, filas)
            self.ejecutar(f"INSERT INTO {tabla} SELECT * FROM nuevas")

    def reemplazar(self, tabla, filas, claves=()):
        """REPLACE USING borra e inserta en un solo paso.

        https://docs.databricks.com/aws/en/sql/language-manual/sql-ref-syntax-dml-insert-into
        """
        if filas:
            self._vista(tabla, filas)
            destino = f"INTO {tabla} REPLACE USING ({', '.join(claves)})" if claves else f"OVERWRITE {tabla}"
            self.ejecutar(f"INSERT {destino} SELECT * FROM nuevas")

    def _vista(self, tabla, filas):
        self.spark.createDataFrame(filas, self.spark.table(tabla).schema).createOrReplaceTempView("nuevas")
