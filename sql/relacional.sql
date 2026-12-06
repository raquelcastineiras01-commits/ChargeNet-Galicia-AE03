-- ChargeNet Galicia · DDL PostgreSQL (Anexo A de la memoria)
-- Ejecutar con DBeaver: Option + X
DROP TABLE IF EXISTS pago, sesion, cargador, estacion, vehiculo, usuario CASCADE;

CREATE TABLE usuario(id_usuario INTEGER PRIMARY KEY, alias VARCHAR(80) NOT NULL);
CREATE TABLE vehiculo(id_vehiculo INTEGER PRIMARY KEY, id_usuario INTEGER NOT NULL REFERENCES usuario, modelo VARCHAR(80) NOT NULL);
CREATE TABLE estacion(id_estacion INTEGER PRIMARY KEY, nombre VARCHAR(80) NOT NULL, municipio VARCHAR(80) NOT NULL);
CREATE TABLE cargador(id_cargador INTEGER PRIMARY KEY, id_estacion INTEGER NOT NULL REFERENCES estacion, potencia_kw NUMERIC(8,2) NOT NULL CHECK(potencia_kw>0));
CREATE TABLE sesion(id_sesion INTEGER PRIMARY KEY, id_vehiculo INTEGER NOT NULL REFERENCES vehiculo, id_cargador INTEGER NOT NULL REFERENCES cargador, inicio TIMESTAMP NOT NULL, fin TIMESTAMP NOT NULL, kwh NUMERIC(10,2) NOT NULL CHECK(kwh>=0), CHECK(fin>inicio));
CREATE TABLE pago(id_pago INTEGER PRIMARY KEY, id_sesion INTEGER UNIQUE NOT NULL REFERENCES sesion, importe NUMERIC(10,2) NOT NULL CHECK(importe>=0), fecha TIMESTAMP NOT NULL);

SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public' AND table_name IN ('usuario','vehiculo','estacion','cargador','sesion','pago')
ORDER BY table_name;
