-- =====================================================================
-- ChargeNet Galicia · Datos sintéticos (semilla fija)
-- Ejecutar DESPUÉS de relacional.sql, como script completo (Option + X)
-- Periodo: 01/09/2026 - 29/11/2026. Es una muestra, no el volumen real.
-- =====================================================================
SET search_path TO chargenet, public;
SET TIME ZONE 'Europe/Madrid';
SELECT setseed(0.42);

INSERT INTO ciudades VALUES
 (1,'A Coruña','A Coruña'), (2,'Santiago de Compostela','A Coruña'),
 (3,'Ferrol','A Coruña'),   (4,'Lugo','Lugo'),
 (5,'Ourense','Ourense'),   (6,'Pontevedra','Pontevedra'),
 (7,'Vigo','Pontevedra'),   (8,'Vilagarcía de Arousa','Pontevedra');

-- 200 ubicaciones repartidas entre las 8 ciudades
INSERT INTO ubicaciones
SELECT s, c.ciudad_id, c.nombre || ' - Punto ' || s,
       CASE WHEN s % 5 = 0 THEN 'carretera' ELSE 'ciudad' END
FROM generate_series(1, 200) AS s
JOIN ciudades c ON c.ciudad_id = ((s - 1) % 8) + 1;

INSERT INTO modelos_cargador VALUES
 (1,'Voltia A22',     22.0, 'AC'),
 (2,'Voltia R50',     50.0, 'DC'),
 (3,'Electra T22',    22.0, 'AC'),
 (4,'Electra HPC150', 150.0,'DC'),
 (5,'Norvolt Q60',    60.0, 'DC');

-- 2.000 cargadores (10 por ubicación)
INSERT INTO cargadores
SELECT i, ((i - 1) % 200) + 1, ((i - 1) % 5) + 1,
       'CN-' || lpad(i::text, 5, '0'),
       DATE '2024-01-01' + (i % 600)
FROM generate_series(1, 2000) AS i;

INSERT INTO tarifas VALUES
 (1,'AC',0.390,'2026-01-01','2026-10-31'),
 (2,'AC',0.420,'2026-11-01',NULL),
 (3,'DC',0.550,'2026-01-01','2026-10-31'),
 (4,'DC',0.590,'2026-11-01',NULL);

-- 400 particulares y 100 empresas con flota
INSERT INTO usuarios
SELECT u,
       CASE WHEN u <= 400 THEN 'Conductor ' || u ELSE 'Empresa flota ' || (u - 400) END,
       'usuario' || u || '@example.com',
       CASE WHEN u <= 400 THEN 'particular' ELSE 'empresa' END,
       DATE '2025-01-01' + (u % 500)
FROM generate_series(1, 500) AS u;

-- 1 vehículo por particular y 3 por empresa (700 en total)
INSERT INTO vehiculos
SELECT v,
       CASE WHEN v <= 400 THEN v ELSE 401 + (v - 401) / 3 END,
       lpad(v::text, 4, '0') || ' KLM',
       (ARRAY['Renault Zoe','Tesla Model 3','Kia EV6','Peugeot e-208'])[(v % 4) + 1],
       (ARRAY[52.0, 60.0, 77.4, 50.0])[(v % 4) + 1]
FROM generate_series(1, 700) AS v;

-- 60.000 sesiones: cada cargador, como mucho una cada 3 días (sin solapes)
WITH base AS (
    SELECT n,
           ((n - 1) % 2000) + 1          AS cargador_id,
           (n - 1) / 2000                AS k,
           1 + floor(random() * 700)::int AS vehiculo_id,
           floor(random() * 840)::int     AS minuto_dia,    -- entre 06:00 y 20:00
           15 + floor(random() * 166)::int AS duracion_min,
           0.4 + random() * 0.4           AS factor
    FROM generate_series(1, 60000) AS n
),
con_horas AS (
    SELECT b.*,
           (TIMESTAMP '2026-09-01 06:00'
              + make_interval(days => b.k * 3 + (((b.cargador_id - 1) / 8) % 3),
                              mins => b.minuto_dia))::timestamptz AS inicio
    FROM base b
)
INSERT INTO sesiones_carga
SELECT h.n, h.vehiculo_id, h.cargador_id, t.tarifa_id,
       h.inicio,
       h.inicio + make_interval(mins => h.duracion_min),
       round(LEAST(h.duracion_min / 60.0 * m.potencia_max_kw * h.factor,
                   v.capacidad_kwh * 0.8)::numeric, 3)
FROM con_horas h
JOIN cargadores c       ON c.cargador_id = h.cargador_id
JOIN modelos_cargador m ON m.modelo_id = c.modelo_id
JOIN vehiculos v        ON v.vehiculo_id = h.vehiculo_id
JOIN tarifas t          ON t.tipo_corriente = m.tipo_corriente
                       AND h.inicio::date >= t.vigente_desde
                       AND (t.vigente_hasta IS NULL OR h.inicio::date <= t.vigente_hasta)
ORDER BY h.n;

-- Pagos: ~3 % con un primer intento fallido, ~1 % sin cobrar, ~0,5 % reembolsados
WITH importes AS (
    SELECT s.sesion_id, s.fin, u.tipo,
           round(s.energia_kwh * t.precio_kwh, 2) AS importe
    FROM sesiones_carga s
    JOIN tarifas t   ON t.tarifa_id = s.tarifa_id
    JOIN vehiculos v ON v.vehiculo_id = s.vehiculo_id
    JOIN usuarios u  ON u.usuario_id = v.usuario_id
),
intentos AS (
    SELECT sesion_id, fin + interval '1 minute' AS fecha_pago, importe, tipo,
           CASE WHEN sesion_id % 100 = 7 THEN 'fallido'
                WHEN sesion_id % 200 = 11 THEN 'reembolsado'
                ELSE 'completado' END AS estado
    FROM importes
    UNION ALL
    SELECT sesion_id, fin, importe, tipo, 'fallido'
    FROM importes
    WHERE sesion_id % 33 = 5 AND sesion_id % 100 <> 7
)
INSERT INTO pagos
SELECT row_number() OVER (ORDER BY sesion_id, fecha_pago),
       sesion_id, fecha_pago, importe,
       CASE WHEN tipo = 'empresa' THEN 'factura_empresa'
            WHEN sesion_id % 2 = 0 THEN 'tarjeta'
            ELSE 'app' END,
       estado
FROM intentos;

ANALYZE;

-- Comprobación para la captura
SELECT 'ciudades' AS tabla, count(*) AS filas FROM ciudades
UNION ALL SELECT 'ubicaciones', count(*) FROM ubicaciones
UNION ALL SELECT 'modelos_cargador', count(*) FROM modelos_cargador
UNION ALL SELECT 'cargadores', count(*) FROM cargadores
UNION ALL SELECT 'tarifas', count(*) FROM tarifas
UNION ALL SELECT 'usuarios', count(*) FROM usuarios
UNION ALL SELECT 'vehiculos', count(*) FROM vehiculos
UNION ALL SELECT 'sesiones_carga', count(*) FROM sesiones_carga
UNION ALL SELECT 'pagos', count(*) FROM pagos;
