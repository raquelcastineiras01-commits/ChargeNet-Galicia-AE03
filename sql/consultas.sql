-- ChargeNet Galicia · Consultas de la sección 2.4 de la memoria
-- Ejecutar cada consulta por separado: colocar el cursor dentro y pulsar Cmd + Enter

-- Consulta 1 (P1): periodo de demostración, noviembre de 2026
SELECT s.id_sesion,s.inicio,s.fin,s.kwh,p.importe
FROM usuario u JOIN vehiculo v USING(id_usuario) JOIN sesion s USING(id_vehiculo)
LEFT JOIN pago p USING(id_sesion)
WHERE u.id_usuario=1 AND s.inicio >= '2026-11-01' AND s.inicio < '2026-12-01'
ORDER BY s.inicio;

-- Consulta 2 (P2): top 5 estaciones por facturación en noviembre de 2026
WITH fact AS (SELECT e.id_estacion,e.nombre,SUM(p.importe) AS euros
FROM estacion e JOIN cargador c USING(id_estacion) JOIN sesion s USING(id_cargador)
JOIN pago p USING(id_sesion) WHERE p.fecha >= '2026-11-01' AND p.fecha < '2026-12-01'
GROUP BY e.id_estacion,e.nombre)
SELECT *,DENSE_RANK() OVER(ORDER BY euros DESC) AS posicion FROM fact ORDER BY euros DESC,id_estacion LIMIT 5;
