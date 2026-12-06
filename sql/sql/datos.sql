-- ChargeNet Galicia · Datos sintéticos para PostgreSQL (semilla fija)
-- Ejecutar DESPUÉS de relacional.sql, como script completo (Option + X).
-- Muestra de noviembre de 2026: 500 usuarios, 500 vehículos, 10 estaciones,
-- 100 cargadores, 5.000 sesiones y 5.000 pagos (uno por sesión).
SELECT setseed(0.42);

INSERT INTO usuario
SELECT i, 'usuario_' || lpad(i::text, 3, '0') FROM generate_series(1, 500) AS i;

INSERT INTO vehiculo
SELECT i, i,
       (ARRAY['Renault Zoe','Tesla Model 3','Nissan Leaf','Dacia Spring','MG4','Hyundai Kona'])[1 + (i % 6)]
FROM generate_series(1, 500) AS i;

INSERT INTO estacion
SELECT i, 'Estación ' || lpad(i::text, 2, '0'),
       (ARRAY['A Coruña','Santiago de Compostela','Ferrol','Lugo','Ourense',
              'Pontevedra','Vigo','Vilagarcía de Arousa','Ribeira','Monforte de Lemos'])[i]
FROM generate_series(1, 10) AS i;

INSERT INTO cargador
SELECT i, 1 + ((i - 1) % 10),
       (ARRAY[7.4, 11, 22, 50, 150])[1 + (((i - 1) / 10) % 5)]
FROM generate_series(1, 100) AS i;

-- 5.000 sesiones: los 20 primeros cargadores reciben más recargas.
-- Las sesiones de cada cargador se reparten por todo el mes y usan franjas
-- separadas del día, así que no hay sesiones solapadas.
INSERT INTO sesion
WITH base AS (
    SELECT n,
           1 + floor(random() * 500)::int AS id_vehiculo,
           CASE WHEN random() < 0.4 THEN 1 + floor(random() * 20)::int
                ELSE 21 + floor(random() * 80)::int END AS id_cargador,
           20 + floor(random() * 70)::int AS minutos,
           floor(random() * 30)::int AS desfase
    FROM generate_series(1, 5000) AS n
),
franjas AS (
    SELECT b.*, row_number() OVER (PARTITION BY id_cargador ORDER BY n) - 1 AS rn,
           count(*) OVER (PARTITION BY id_cargador) AS total
    FROM base b
),
horas AS (
    SELECT f.*,
           TIMESTAMP '2026-11-01 06:00'
             + floor(f.rn * 30.0 / f.total)::int * INTERVAL '1 day'
             + (f.rn % 6) * INTERVAL '150 minutes'
             + f.desfase * INTERVAL '1 minute' AS inicio
    FROM franjas f
)
SELECT h.n, h.id_vehiculo, h.id_cargador, h.inicio,
       h.inicio + h.minutos * INTERVAL '1 minute' AS fin,
       0 AS kwh
FROM horas h;

-- Energía coherente con la potencia del cargador y la duración
UPDATE sesion s
SET kwh = round((EXTRACT(EPOCH FROM (s.fin - s.inicio)) / 3600.0
                 * c.potencia_kw * 0.5)::numeric, 2)
FROM cargador c
WHERE c.id_cargador = s.id_cargador;

-- Un pago por sesión: 0,35 €/kWh en corriente lenta (<= 22 kW), 0,55 €/kWh en rápida
INSERT INTO pago
SELECT s.id_sesion, s.id_sesion,
       round((s.kwh * CASE WHEN c.potencia_kw <= 22 THEN 0.35 ELSE 0.55 END)::numeric, 2),
       s.fin + INTERVAL '1 minute'
FROM sesion s JOIN cargador c USING (id_cargador);

ANALYZE;

SELECT 'usuario' AS tabla, count(*) AS filas FROM usuario
UNION ALL SELECT 'vehiculo', count(*) FROM vehiculo
UNION ALL SELECT 'estacion', count(*) FROM estacion
UNION ALL SELECT 'cargador', count(*) FROM cargador
UNION ALL SELECT 'sesion', count(*) FROM sesion
UNION ALL SELECT 'pago', count(*) FROM pago;
