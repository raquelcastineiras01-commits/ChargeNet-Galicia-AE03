-- =====================================================================
-- ChargeNet Galicia · Modelo operativo relacional (3FN) · PostgreSQL
-- Ejecutar en DBeaver con "Ejecutar script SQL" (en Mac: Option + X)
-- AVISO: borra y vuelve a crear SOLO el esquema "chargenet".
-- =====================================================================
CREATE EXTENSION IF NOT EXISTS btree_gist;

DROP SCHEMA IF EXISTS chargenet CASCADE;
CREATE SCHEMA chargenet;
SET search_path TO chargenet, public;

CREATE TABLE ciudades (
    ciudad_id   integer      PRIMARY KEY,
    nombre      varchar(60)  NOT NULL UNIQUE,
    provincia   varchar(20)  NOT NULL
        CHECK (provincia IN ('A Coruña', 'Lugo', 'Ourense', 'Pontevedra'))
);

CREATE TABLE ubicaciones (
    ubicacion_id integer      PRIMARY KEY,
    ciudad_id    integer      NOT NULL REFERENCES ciudades,
    nombre       varchar(80)  NOT NULL UNIQUE,
    tipo         varchar(10)  NOT NULL CHECK (tipo IN ('ciudad', 'carretera'))
);

CREATE TABLE modelos_cargador (
    modelo_id       integer      PRIMARY KEY,
    nombre          varchar(40)  NOT NULL UNIQUE,
    potencia_max_kw numeric(5,1) NOT NULL CHECK (potencia_max_kw > 0),
    tipo_corriente  char(2)      NOT NULL CHECK (tipo_corriente IN ('AC', 'DC'))
);

CREATE TABLE cargadores (
    cargador_id  integer     PRIMARY KEY,
    ubicacion_id integer     NOT NULL REFERENCES ubicaciones,
    modelo_id    integer     NOT NULL REFERENCES modelos_cargador,
    numero_serie varchar(20) NOT NULL UNIQUE,
    fecha_alta   date        NOT NULL
);

CREATE TABLE tarifas (
    tarifa_id      integer      PRIMARY KEY,
    tipo_corriente char(2)      NOT NULL CHECK (tipo_corriente IN ('AC', 'DC')),
    precio_kwh     numeric(5,3) NOT NULL CHECK (precio_kwh > 0),
    vigente_desde  date         NOT NULL,
    vigente_hasta  date,
    UNIQUE (tipo_corriente, vigente_desde),
    CHECK (vigente_hasta IS NULL OR vigente_hasta >= vigente_desde)
);

CREATE TABLE usuarios (
    usuario_id     integer      PRIMARY KEY,
    nombre         varchar(80)  NOT NULL,
    email          varchar(120) NOT NULL UNIQUE,
    tipo           varchar(10)  NOT NULL CHECK (tipo IN ('particular', 'empresa')),
    fecha_registro date         NOT NULL
);

CREATE TABLE vehiculos (
    vehiculo_id   integer      PRIMARY KEY,
    usuario_id    integer      NOT NULL REFERENCES usuarios,
    matricula     varchar(10)  NOT NULL UNIQUE,
    marca_modelo  varchar(40)  NOT NULL,
    capacidad_kwh numeric(5,1) NOT NULL CHECK (capacidad_kwh > 0)
);

CREATE TABLE sesiones_carga (
    sesion_id   integer      PRIMARY KEY,
    vehiculo_id integer      NOT NULL REFERENCES vehiculos,
    cargador_id integer      NOT NULL REFERENCES cargadores,
    tarifa_id   integer      NOT NULL REFERENCES tarifas,
    inicio      timestamptz  NOT NULL,
    fin         timestamptz  NOT NULL,
    energia_kwh numeric(7,3) NOT NULL CHECK (energia_kwh >= 0),
    CONSTRAINT ck_sesion_fechas CHECK (fin > inicio),
    -- Un cargador no puede tener dos sesiones solapadas en el tiempo
    CONSTRAINT ex_sesion_sin_solape
        EXCLUDE USING gist (cargador_id WITH =, tstzrange(inicio, fin) WITH &&)
);

CREATE TABLE pagos (
    pago_id    integer      PRIMARY KEY,
    sesion_id  integer      NOT NULL REFERENCES sesiones_carga,
    fecha_pago timestamptz  NOT NULL,
    importe    numeric(8,2) NOT NULL CHECK (importe >= 0),
    metodo     varchar(16)  NOT NULL
        CHECK (metodo IN ('tarjeta', 'app', 'factura_empresa')),
    estado     varchar(12)  NOT NULL
        CHECK (estado IN ('completado', 'fallido', 'reembolsado'))
);

-- Puede haber varios intentos de pago, pero solo uno completado por sesión
CREATE UNIQUE INDEX uq_un_pago_completado
    ON pagos (sesion_id) WHERE estado = 'completado';

CREATE INDEX ix_sesiones_vehiculo_inicio ON sesiones_carga (vehiculo_id, inicio);
CREATE INDEX ix_sesiones_inicio          ON sesiones_carga (inicio);
CREATE INDEX ix_pagos_sesion             ON pagos (sesion_id);

-- Comprobación para la captura
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'chargenet'
ORDER BY table_name;
