# ChargeNet Galicia - AE03

Proyecto final de Bases de Datos y Big Data.
Universidad Intercontinental de la Empresa (UIE).
Curso 2026/2027.

## 1. Descripción del proyecto

Diseño e implementación de una solución de almacenamiento
y procesamiento de datos para una red ficticia de
cargadores de vehículos eléctricos en Galicia.

El objetivo es analizar las sesiones de recarga, la
facturación, el consumo energético, las averías y la
disponibilidad de los cargadores.

## 2. Tecnologías utilizadas

- PostgreSQL (Neon): gestión de datos relacionales.
- DBeaver: ejecución de scripts SQL.
- MongoDB Atlas: almacenamiento de eventos técnicos.
- Python: generación y procesamiento de datos.
- DuckDB: ejecución de consultas analíticas.
- CSV, JSONL y Parquet: formatos de almacenamiento.

## 3. Archivos del repositorio

| Archivo | Contenido |
|---|---|
| sql/relacional.sql | Creación de tablas y restricciones |
| sql/datos.sql | Generación de datos sintéticos |
| sql/consultas.sql | Consultas P1 y P2 en PostgreSQL |
| mongodb.js | Validación, inserción, agregaciones e índices |
| prototipo.py | Generación, depuración y análisis de datos |
| .gitignore | Exclusión de archivos del repositorio |
| README.md | Documentación del proyecto |

## 4. Ejecución de PostgreSQL

Conectarse mediante DBeaver a una base de datos
PostgreSQL de Neon destinada a pruebas.

Ejecutar los archivos en el siguiente orden:

1. sql/relacional.sql
2. sql/datos.sql
3. sql/consultas.sql

El primer script elimina y vuelve a crear las tablas,
por lo que debe ejecutarse en una base de pruebas.

## 5. Ejecución de MongoDB

Conectarse a MongoDB Atlas mediante MongoDB Shell.

Ejecutar los comandos del archivo mongodb.js en orden.
El archivo incluye una prueba de inserción incorrecta
para comprobar el funcionamiento del validador.

## 6. Ejecución del prototipo Python

Versiones utilizadas:

- Python 3.13.7
- DuckDB 2.0.1

Instalar DuckDB:

```bash
python -m pip install duckdb
```

Ejecutar desde la carpeta del proyecto:

```bash
python prototipo.py
```

## 7. Capas del lago de datos

- Bronze: datos originales en CSV y JSONL.
- Silver: datos depurados en formato Parquet.
- Gold: tablas de facturación y estado de los cargadores.

La carpeta lago se genera automáticamente y se
sustituye cada vez que se ejecuta el prototipo.

## 8. Consultas analíticas

- P1: historial de recargas de un usuario.
- P2: cinco estaciones con mayor facturación.
- P3: consumo energético por hora de inicio.
- P4: estimación de pérdidas económicas por averías.
- P5: cargadores libres según su último estado registrado.

## 9. Limitaciones

Los datos utilizados son sintéticos. PostgreSQL, MongoDB
y el prototipo Python emplean muestras independientes.

La estimación de pérdidas por averías se limita a los
periodos observados. La disponibilidad de los cargadores
corresponde al último estado registrado en la muestra.

No se incluyen credenciales de acceso en el repositorio.
