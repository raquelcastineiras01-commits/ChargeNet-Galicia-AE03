# ChargeNet Galicia – prototipo Python
Red ficticia de recarga de vehículos eléctricos. El prototipo genera datos sintéticos
y reproduce localmente un lago Bronze/Silver/Gold sin conexión a Neon ni Atlas.

## Ejecutar
Python 3.11 o superior (probado con 3.12.16), DuckDB 2.0.1.
```
cd python
python -m pip install -r requirements.txt
python prototipo.py
```
El segundo comando genera el lago desde cero si no existe. En ejecuciones
posteriores sobrescribe sus ficheros propios. No borrar archivos de otros proyectos.
No subir la carpeta lago/ ni credenciales al repositorio.

## Datos y coherencia
- Maestros analíticos: 2.000 cargadores, 200 ubicaciones, 8 ciudades, 5 modelos,
  500 usuarios y 700 vehículos. Identificadores de cargador, ubicación y modelo
  según mongo_02_datos.js de Pedro. Los maestros contienen solo los atributos
  necesarios para estas consultas, no todo el DDL operativo.
- Las sesiones y pagos se regeneran de forma independiente de Neon con semilla 42:
  60.000 sesiones sin solapes por cargador, septiembre-noviembre, varios intentos
  de pago posibles, como máximo un completado. Las tarifas son supuestos de esta
  muestra local, no una exportación de la base de Pedro. Se agregan únicamente
  los pagos completados, conservando sesiones sin cobro.
- La telemetría reproduce el PRNG, los parámetros y el orden de generación de
  mongo_02_datos.js: 2.000 últimos estados y 4.036 incidencias de octubre-noviembre.
  Es una representación reducida por episodios y estado final, no un histórico
  completo de eventos minuto a minuto. La instantánea es el 01/12/2026 00:00 CET.
- P3 incluye averías y pérdida de señal >=5 minutos; octubre tiene 44.700 minutos
  por el cambio horario y noviembre 43.200.
- P4 toma noviembre como referencia: horas operativas = 720 menos horas de avería
  y sin señal. Pérdida = horas de avería confirmada por ingreso medio por hora
  operativa. Es una estimación, no ingreso perdido observado.
- P5 filtra Santiago de Compostela, estado libre y edad <=2 minutos.

## Capas y evidencias
Bronze: CSV y JSONL con duplicados y filas inválidas deliberadas.
Silver: Parquet, deduplicación exacta, referencias y valores validados.
Gold: tres Parquet (facturacion_semanal, indisponibilidad_mensual, estado_actual).
Las consultas P1-P5 leen los Parquet y exportan los resultados completos a lago/.
El programa imprime el SQL, las primeras diez filas y el recuento total y tiempo.
La medida local no incluye la latencia de Atlas; su prueba remota es independiente.

## Resultados de comprobación
131.295 filas Bronze; 60.000 sesiones, 61.758 pagos, 2.000 estados y 4.036
incidencias válidas tras limpieza. P1: 60 filas; P2: 112 (14 semanas de calendario
incluidas las parciales x 8 ciudades); P3: 10; P4: 2.000; P5: 144.
Los tiempos varían según equipo. No reutilizar las cifras de ingresos de Neon
como si fueran las de esta muestra; P3 y P5 sí reproducen los valores de Atlas.
