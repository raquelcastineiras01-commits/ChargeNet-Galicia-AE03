
# ChargeNet Galicia - AE03

Proyecto final de Bases de Datos y Big Data.
Universidad Intercontinental de la Empresa (UIE).
Grado en Ingeniería de la Empresa.
Curso 2026/2027.
**Grupo 7:** Daniela Carrera Pérez de Juan · Raquel Castiñeiras Ameneiro · Tomás Hevia Pedrosa · Pedro Romero Comesaña

## 1. Descripción del proyecto

ChargeNet Galicia es una solución de almacenamiento y procesamiento de datos para una red ficticia de cargadores de vehículos eléctricos distribuida por Galicia.

El proyecto combina bases de datos relacionales, documentales y una arquitectura de lago de datos para analizar las sesiones de recarga, la facturación, el consumo energético, las incidencias técnicas y la disponibilidad de los cargadores.

## 2. Tecnologías utilizadas

- PostgreSQL (Neon): gestión de datos relacionales y transaccionales.
- DBeaver: ejecución de scripts SQL.
- MongoDB Atlas: almacenamiento de estados e incidencias técnicas.
- MongoDB Compass y mongosh: gestión y consulta de documentos.
- Python: generación, limpieza y transformación de datos.
- DuckDB: procesamiento y consultas analíticas.
- CSV, JSONL y Parquet: formatos de almacenamiento.

## 3. Estructura del repositorio

| Archivo | Contenido |
|---|---|
| sql/relacional.sql | Creación de tablas y restricciones |
| sql/datos.sql | Generación de datos sintéticos |
| sql/consultas.sql | Consultas P1 y P2 en PostgreSQL |
| mongo/mongo_01_validador.js | Creación de colecciones y validación |
| mongo/mongo_02_datos.js | Generación de documentos sintéticos |
| mongo/mongo_03_prueba_validador.js | Comprobación del validador |
| mongo/mongo_04_pipelines.js | Consultas mediante agregaciones |
| mongo/mongo_05_indice_explain.js | Creación de índice y análisis de rendimiento |
| python/prototipo.py | Generación, limpieza y análisis de datos |
| python/requirements.txt | Dependencias del prototipo |
| python/README_PYTHON.md | Documentación específica de Python |
| .gitignore | Exclusión de archivos innecesarios |
| README.md | Documentación general del proyecto |

- `sql/`: scripts SQL para la creación y consulta de la base de datos PostgreSQL.
- `mongo/`: documentos, validadores y consultas de agregación de MongoDB.
- `python/`: prototipo de procesamiento de datos con Python y DuckDB.

## 4. Ejecución de PostgreSQL

Conectarse mediante DBeaver a una base de datos PostgreSQL de Neon destinada a pruebas.

Ejecutar los archivos en el siguiente orden:

1. sql/relacional.sql
2. sql/datos.sql
3. sql/consultas.sql

El primer script elimina y vuelve a crear las tablas, por lo que debe ejecutarse exclusivamente en una base de datos de pruebas.

PostgreSQL gestiona los datos transaccionales, las relaciones entre entidades y las restricciones de integridad.

## 5. Ejecución de MongoDB

Conectarse a MongoDB Atlas mediante MongoDB Compass o mongosh, utilizando una base de datos de pruebas.

Ejecutar los scripts de la carpeta mongo en el siguiente orden:

1. mongo_01_validador.js
2. mongo_02_datos.js
3. mongo_03_prueba_validador.js
4. mongo_04_pipelines.js
5. mongo_05_indice_explain.js

Se utilizan dos colecciones principales:

- cargadores_estado: último estado registrado de cada cargador, ubicación, modelo y parámetros técnicos.
- incidencias: episodios de avería y pérdida de señal.

Resultados esperados:

- 2.000 documentos de estado de cargadores.
- 4.036 documentos de incidencias.
- Rechazo de documentos que incumplen el validador JSON Schema.
- 144 cargadores libres en Santiago de Compostela según el instante de referencia simulado.

Se crea un índice compuesto sobre ciudad, estado y fecha del último evento.

La consulta analizada pasa de examinar 2.000 documentos mediante COLLSCAN a examinar 144 documentos mediante IXSCAN y FETCH, reduciendo un 92,8 % el número de documentos examinados.

## 6. Ejecución del prototipo Python y DuckDB

Requisitos:

- Python 3.11 o superior.
- DuckDB 2.0.1.

Desde la raíz del repositorio:

```bash
cd python
python -m pip install -r requirements.txt
python prototipo.py
```

El programa se ejecuta de forma independiente, sin necesidad de conectarse a PostgreSQL ni a MongoDB Atlas.

Utiliza una semilla fija (42) para garantizar la reproducibilidad de los datos sintéticos.

## 7. Arquitectura del lago de datos

### Bronze

Almacenamiento de los datos originales en CSV y JSONL.

- 10 archivos.
- 131.295 registros originales.

### Silver

Limpieza, eliminación de duplicados y validación de datos.

- 10 archivos en formato Parquet.
- 60.000 sesiones de recarga válidas.
- 61.758 registros de pagos válidos.
- 2.000 estados de cargadores válidos.
- 4.036 incidencias válidas.
- 94 registros descartados en las cuatro tablas sometidas a limpieza.

### Gold

Materialización de tres tablas analíticas en formato Parquet:

- facturacion_semanal.parquet: 112 registros.
- indisponibilidad_mensual.parquet: 10 registros.
- estado_actual.parquet: 2.000 registros.

La carpeta lago se genera automáticamente al ejecutar el prototipo. Los archivos generados pueden reproducirse y no necesitan incluirse en el repositorio.

## 8. Consultas analíticas

| Consulta | Descripción |
|---|---|
| P1 | Historial de recargas de un usuario durante el último mes |
| P2 | Facturación y consumo energético por semana y ciudad durante el último trimestre |
| P3 | Porcentaje mensual de tiempo fuera de servicio por modelo de cargador |
| P4 | Estimación de pérdidas económicas por averías de cada cargador |
| P5 | Cargadores disponibles en una ciudad según su último estado registrado |

## 9. Resultados del prototipo Python

| Consulta | Registros obtenidos | Tiempo observado (ms) |
|---|---:|---:|
| P1 | 60 | 35,815 |
| P2 | 112 | 7,662 |
| P3 | 10 | 5,728 |
| P4 | 2.000 | 38,889 |
| P5 | 144 | 6,273 |

Tiempo total observado del prototipo: 3,057 segundos.

Resultados destacados:

- El modelo Electra HPC150 presenta el mayor porcentaje de indisponibilidad en octubre y noviembre de 2026.
- La pérdida económica estimada por averías en noviembre asciende a 1.788,11 euros.
- Se identifican 144 cargadores disponibles en Santiago de Compostela.
- Las consultas P3 y P5 reproducen los resultados obtenidos en MongoDB Atlas.

Los resultados completos de las cinco consultas se exportan automáticamente a archivos CSV.

Los tiempos corresponden a una ejecución local y pueden variar según el equipo utilizado.

## 10. Limitaciones y reproducibilidad

Todos los datos utilizados son sintéticos.

Las sesiones de recarga y los pagos del prototipo Python se generan independientemente de PostgreSQL. Por ello, sus resultados económicos no tienen por qué coincidir numéricamente.

Los estados e incidencias de Python reproducen los parámetros y el procedimiento de generación de MongoDB.

La telemetría del prototipo representa episodios de incidencia y últimos estados, no un histórico completo de eventos minuto a minuto.

La disponibilidad se calcula respecto al instante de referencia simulado del 1 de diciembre de 2026 a las 00:00, en horario peninsular español, con una antigüedad máxima de dos minutos.

Las pérdidas económicas son estimaciones basadas en las horas de avería y los ingresos medios por hora operativa.

El prototipo constituye una demostración funcional de la arquitectura propuesta, no un sistema desplegado en producción.

## 11. Seguridad

No se incluyen contraseñas, credenciales de conexión ni claves de acceso a PostgreSQL o MongoDB Atlas en el repositorio.

Los datos generados no corresponden a usuarios reales.

## 12. Código utilizado durante la presentación

### Modelo relacional: PostgreSQL

- [Creación del modelo relacional](sql/relacional.sql)
- [Generación de datos sintéticos](sql/datos.sql)
- [Consultas P1 y P2](sql/consultas.sql)

### Modelo documental: MongoDB Atlas

- [Creación de colecciones y validación JSON Schema](mongo/mongo_01_validador.js)
- [Generación de documentos](mongo/mongo_02_datos.js)
- [Comprobación del validador](mongo/mongo_03_prueba_validador.js)
- [Pipelines de agregación](mongo/mongo_04_pipelines.js)
- [Índices y análisis de rendimiento mediante explain](mongo/mongo_05_indice_explain.js)

### Demostración del prototipo: Python y DuckDB

El código utilizado para la demostración práctica se encuentra
en el archivo [prototipo.py](python/prototipo.py).

Para reproducir la demostración, ejecutar desde la raíz
del repositorio:

```bash
cd python
python -m pip install -r requirements.txt
python prototipo.py
```

La ejecución permite reproducir:

- Generación de datos sintéticos mediante la semilla 42.
- Construcción de las capas Bronze, Silver y Gold.
- Aplicación de las reglas de calidad.
- Ejecución de las cinco consultas de negocio.
- Exportación de los resultados a archivos CSV.
- Medición de los tiempos de ejecución.

Durante la presentación se mostraron especialmente:

**P4. Estimación de pérdidas económicas por averías**

Cruce de los datos comerciales de sesiones y pagos con
los datos técnicos de incidencias para estimar las pérdidas
económicas de cada cargador.

**P5. Disponibilidad de cargadores**

Identificación de los cargadores disponibles en Santiago
de Compostela, considerando su último estado y una
antigüedad máxima de dos minutos.

En la ejecución documentada se obtuvieron 144 cargadores
disponibles, con un tiempo de consulta de 6,273 ms en DuckDB.

La demostración se realiza localmente con datos sintéticos,
sin necesidad de conectarse a PostgreSQL ni MongoDB Atlas.

## 13. Distribución de la presentación

La exposición del proyecto ChargeNet Galicia se distribuyó
entre los cuatro integrantes del Grupo 7 de la siguiente manera:

| Integrante | Diapositivas | Contenido presentado |
|---|---|---|
| Daniela Carrera Pérez de Juan | 1-3 y 12-13 | Presentación del negocio, estimación del volumen de datos, cinco preguntas de negocio, alternativas tecnológicas descartadas, escalabilidad y conclusiones. |
| Tomás Hevia Pedrosa | 4-5 | Modelo relacional en PostgreSQL, modelo documental en MongoDB Atlas, consultas SQL, validación JSON Schema, pipelines de agregación, índices y análisis de rendimiento. |
| Raquel Castiñeiras Ameneiro | 6-8 | Arquitectura Big Data, integración de fuentes, capas Bronze, Silver y Gold, reglas de calidad, formatos de almacenamiento, procesamiento batch y streaming, particionado y latencia. |
| Pedro Romero Comesaña | 9-11 | Demostración del prototipo Python y DuckDB, ejecución del programa, generación y limpieza de datos, resultados de P4 y P5 e interpretación de los tiempos de respuesta. |

