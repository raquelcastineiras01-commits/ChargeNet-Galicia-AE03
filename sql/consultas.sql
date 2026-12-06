-- =====================================================================
-- ChargeNet Galicia · Consultas de la sección 2
-- Fecha de referencia fija: 01/12/2026 (para que el resultado se repita)
-- Ejecutar primero los dos SET y luego cada consulta por separado.
-- =====================================================================
SET search_path TO chargenet, public;
SET TIME ZONE 'Europe/Madrid';

-- ---------------------------------------------------------------------
-- CONSULTA 1 (P1, detalle): sesiones de un usuario en el último mes,
-- con cargador, energía e importe pagado.
-- ---------------------------------------------------------------------
WITH pagado AS (
    SELECT sesion_id, SUM(importe) AS importe_pagado
    FROM pagos
    WHERE estado = 'completado'
    GROUP BY sesion_id
)
SELECT s.sesion_id,
       to_char(s.inicio, 'DD/MM/YYYY HH24:MI') AS inicio,
       c.numero_serie                          AS cargador,
       ci.nombre                               AS ciudad,
       v.matricula,
       s.energia_kwh,
       COALESCE(p.importe_pagado, 0)           AS importe_pagado,
       SUM(COALESCE(p.importe_pagado, 0))
           OVER (ORDER BY s.inicio, s.sesion_id) AS gasto_acumulado
FROM usuarios us
INNER JOIN vehiculos v      ON v.usuario_id   = us.usuario_id
INNER JOIN sesiones_carga s ON s.vehiculo_id  = v.vehiculo_id
INNER JOIN cargadores c     ON c.cargador_id  = s.cargador_id
INNER JOIN ubicaciones ub   ON ub.ubicacion_id = c.ubicacion_id
INNER JOIN ciudades ci      ON ci.ciudad_id   = ub.ciudad_id
LEFT  JOIN pagado p         ON p.sesion_id    = s.sesion_id
WHERE us.usuario_id = 42
  AND s.inicio >= DATE '2026-11-01'
  AND s.inicio <  DATE '2026-12-01'
ORDER BY s.inicio, s.sesion_id;

-- ---------------------------------------------------------------------
-- CONSULTA 2 (P2, resumen): ingresos y kWh vendidos por semana y ciudad
-- en el último trimestre (septiembre a noviembre de 2026).
-- ---------------------------------------------------------------------
WITH pagado AS (
    SELECT sesion_id, SUM(importe) AS importe_pagado
    FROM pagos
    WHERE estado = 'completado'
    GROUP BY sesion_id
),
semanal AS (
    SELECT date_trunc('week', s.inicio)::date    AS semana,
           ci.nombre                             AS ciudad,
           COUNT(DISTINCT s.inicio::date)        AS dias_con_datos,
           COUNT(*)                              AS sesiones,
           SUM(s.energia_kwh)                    AS kwh_vendidos,
           SUM(COALESCE(p.importe_pagado, 0))    AS ingresos
    FROM sesiones_carga s
    INNER JOIN cargadores c   ON c.cargador_id   = s.cargador_id
    INNER JOIN ubicaciones ub ON ub.ubicacion_id = c.ubicacion_id
    INNER JOIN ciudades ci    ON ci.ciudad_id    = ub.ciudad_id
    LEFT  JOIN pagado p       ON p.sesion_id     = s.sesion_id
    WHERE s.inicio >= DATE '2026-09-01'
      AND s.inicio <  DATE '2026-12-01'
    GROUP BY 1, 2
)
SELECT semana, ciudad, dias_con_datos, sesiones, kwh_vendidos, ingresos,
       RANK() OVER (PARTITION BY semana ORDER BY ingresos DESC) AS puesto_semana
FROM semanal
ORDER BY semana, puesto_semana, ciudad;
