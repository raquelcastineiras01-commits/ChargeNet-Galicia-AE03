"""ChargeNet Galicia - prototipo local reproducible (AE03).
Python 3.11+, DuckDB. Datos sintéticos; no requiere credenciales.
Referencia: 01/12/2026 00:00 CET. Fechas guardadas en UTC.
"""
import csv
import json
import random
import time
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import duckdb

ROOT = Path(__file__).resolve().parent / "lago"
B, S, G = (ROOT / name for name in ("bronze", "silver", "gold"))
UTC = timezone.utc
REF = datetime(2026, 11, 30, 23, tzinfo=UTC)
SEP = datetime(2026, 8, 31, 22, tzinfo=UTC)
OCT = datetime(2026, 9, 30, 22, tzinfo=UTC)
NOV = datetime(2026, 10, 31, 23, tzinfo=UTC)
CIUDADES = ["A Coruña", "Santiago de Compostela", "Ferrol", "Lugo",
            "Ourense", "Pontevedra", "Vigo", "Vilagarcía de Arousa"]
MODELOS = ["Voltia A22", "Voltia R50", "Electra T22", "Electra HPC150", "Norvolt Q60"]
POTENCIAS = [22, 50, 22, 150, 60]
FALLOS = [.6, 1., .8, 1.6, 1.1]
CODIGOS = ["E01_CONECTOR", "E02_SOBRETEMP", "E03_COMUNICACION", "E04_PAGO", "E05_TENSION"]
R = random.Random(42)
# Mismo PRNG y orden de llamadas que mongo_02_datos.js (Pedro).
semilla = 42
def azar():
    global semilla
    mask = 0xffffffff
    semilla = (semilla + 0x6D2B79F5) & mask
    t = ((semilla ^ (semilla >> 15)) * (1 | semilla)) & mask
    t = ((t + (((t ^ (t >> 7)) * (61 | t)) & mask)) ^ t) & mask
    return ((t ^ (t >> 14)) & mask) / 4294967296
def entero(a,b):
    return a + int(azar() * (b-a+1))
def decimal(a,b):
    return int((a+azar()*(b-a))*10 + .5)/10
def iso(t):
    return t.isoformat()
def csvwrite(name, cols, rows):
    with (B / (name+".csv")).open("w", newline="", encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(cols); w.writerows(rows)
    print(f"{name:22} {len(rows):>8,} filas")
    return len(rows)
def jsonwrite(name, rows):
    with (B / (name+".jsonl")).open("w",encoding="utf-8") as f:
        for row in rows: f.write(json.dumps(row,ensure_ascii=False)+"\n")
    print(f"{name:22} {len(rows):>8,} filas")
    return len(rows)

def generar():
    print("\n=== BRONZE: datos originales, semilla 42 ===")
    ubicaciones=[(i,CIUDADES[(i-1)%8],f"{CIUDADES[(i-1)%8]} - Punto {i}") for i in range(1,201)]
    cargadores=[(i,(i-1)%200+1,(i-1)%5+1,f"CN-{i:05d}") for i in range(1,2001)]
    modelos=[(j+1,n,"AC" if j in (0,2) else "DC",POTENCIAS[j]) for j,n in enumerate(MODELOS)]
    total=csvwrite("ubicaciones",["ubicacion_id","ciudad","nombre"],ubicaciones)
    total+=csvwrite("modelos_cargador",["modelo_id","nombre","tipo_corriente","potencia_kw"],modelos)
    total+=csvwrite("cargadores",["cargador_id","ubicacion_id","modelo_id","numero_serie"],cargadores)
    total+=csvwrite("usuarios",["usuario_id"],[(i,) for i in range(1,501)])
    total+=csvwrite("vehiculos",["vehiculo_id","usuario_id"],[(i,(i-1)%500+1) for i in range(1,701)])
    total+=csvwrite("tarifas",["tarifa_id","tipo_corriente","precio_kwh"],[(1,"AC",.32),(2,"DC",.48)])
    # Estado final e incidencias: réplica del generador Atlas, sin conectarse a él.
    estados=[]; incidencias=[]
    por_cargador={}
    for i,u,m,serie in cargadores:
        j=m-1; tipo_corriente=modelos[j][2]; kw=POTENCIAS[j]
        r=azar(); estado="libre" if r<.62 else "cargando" if r<.96 else "averiado"
        edad=entero(1,60) if azar()<.95 else entero(300,7200)
        potencia=decimal(kw*.4,kw*.9) if estado=="cargando" else 0
        temperatura=decimal(8,45)
        errores=[CODIGOS[entero(0,4)]] if estado=="averiado" else []
        extra={"refrigeracion":"liquida" if azar()<.5 else "aire","tension_v":entero(380,820)} if tipo_corriente=="DC" else {"fases":3 if azar()<.8 else 1}
        estados.append(dict(cargador_id=i,instante=iso(REF-timedelta(seconds=edad)),
            estado=estado,potencia_kw=potencia,temperatura_c=temperatura,errores=errores,extra=extra))
        por_cargador[i]=[]
        for comienzo,dias in [(OCT,31),(NOV,30)]:
            mitad=dias*1440//2
            for q in (0,1):
                if azar()>=FALLOS[j]/2: continue
                tipo="averia" if azar()<.7 else "sin_senal"
                dur=entero(15,720) if tipo=="averia" else entero(5,180)
                inicio=comienzo+timedelta(minutes=q*mitad+entero(0,mitad-dur-1))
                fin=inicio+timedelta(minutes=dur)
                lecturas=[]
                if tipo=="averia":
                    n=entero(1,4); codigo=CODIGOS[entero(0,4)]
                    for k in range(n):
                        lecturas.append(dict(ts=iso(inicio+timedelta(minutes=k)),codigo_error=codigo,temperatura_c=decimal(20,80)))
                incidencias.append(dict(incidencia_id=len(incidencias)+1,cargador_id=i,
                    modelo_id=m,ciudad=ubicaciones[u-1][1],tipo=tipo,inicio=iso(inicio),fin=iso(fin),duracion_min=dur,lecturas=lecturas))
                por_cargador[i].append((inicio,fin))
    assert len(incidencias)==4036, "La réplica de Atlas no coincide"
    assert sum(x["estado"]=="libre" and x["cargador_id"]%8==2 and datetime.fromisoformat(x["instante"])>=REF-timedelta(minutes=2) for x in estados)==144
    # Muestra transaccional independiente de Neon. 60.000 sesiones sin solapes.
    sesiones=[]; pagos=[]
    for i,u,m,serie in cargadores:
        # 30 sesiones distintas por cargador, a lo largo del trimestre.
        dias=R.sample(range(91),30)
        tarifa=1 if modelos[m-1][2]=="AC" else 2
        for dia in sorted(dias):
            inicio=SEP+timedelta(days=dia,hours=R.randint(7,20),minutes=R.randrange(60))
            dur=R.randint(25,60); fin=inicio+timedelta(minutes=dur)
            if any(inicio<b and fin>a for a,b in por_cargador[i]):
                # Reubicar dentro de un día sin incidencias.
                for h in range(24):
                    inicio=SEP+timedelta(days=dia,hours=h)
                    fin=inicio+timedelta(minutes=dur)
                    if not any(inicio<b and fin>a for a,b in por_cargador[i]): break
                else: raise RuntimeError("Día sin hueco operativo")
            energia=round(R.uniform(.35,.85)*POTENCIAS[m-1]*dur/60,3)
            sid=len(sesiones)+1; v=R.randint(1,700)
            sesiones.append((sid,v,i,tarifa,iso(inicio),iso(fin),energia))
            importe=round(energia*(.32 if tarifa==1 else .48),2)
            metodo=R.choice(["tarjeta","app","factura_empresa"])
            if R.random()<.03:
                pagos.append((len(pagos)+1,sid,iso(fin),importe,metodo,"fallido"))
            estado_pago="completado" if R.random()<.97 else "fallido"
            pagos.append((len(pagos)+1,sid,iso(fin),importe,metodo,estado_pago))
    # Suciedad controlada: duplicados exactos y referencias/valores inválidos.
    sesiones+=sesiones[:50]
    sesiones.append((60001,1,99999,1,iso(NOV),iso(NOV+timedelta(hours=1)),10))
    sesiones.append((60002,1,1,1,iso(NOV),iso(NOV+timedelta(hours=1)),-1))
    pagos+=pagos[:20]
    pagos.append((999999,999999,iso(NOV),10,"app","completado"))
    estados+=estados[:10]
    estados.append(dict(estados[0],cargador_id=99999))
    incidencias+=incidencias[:10]
    total+=csvwrite("sesiones_carga",["sesion_id","vehiculo_id","cargador_id","tarifa_id","inicio","fin","energia_kwh"],sesiones)
    total+=csvwrite("pagos",["pago_id","sesion_id","fecha_pago","importe","metodo","estado"],pagos)
    total+=jsonwrite("eventos_estado",estados)
    total+=jsonwrite("incidencias",incidencias)
    assert 10000<=total<=1000000
    print(f"TOTAL BRONZE: {total:,} filas")
    print("Telemetría reducida: episodios con duración y último evento, no todos los minutos.")
    return total

def ruta(p): return str(p).replace("'","''")
def guardar(con,n,sql,layer=S):
    con.execute(f"CREATE TABLE {n} AS {sql}")
    con.execute(f"COPY {n} TO '{ruta(layer/(n+'.parquet'))}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    return con.execute(f"SELECT count(*) FROM {n}").fetchone()[0]
def silver(con):
    print("\n=== SILVER: limpieza y Parquet ===")
    for n in ("ubicaciones","modelos_cargador","cargadores","usuarios","vehiculos","tarifas","sesiones_carga","pagos"):
        con.execute(f"CREATE TABLE raw_{n} AS SELECT * FROM read_csv_auto('{ruta(B/(n+'.csv'))}', header=true)")
    for n in ("eventos_estado","incidencias"):
        con.execute(f"CREATE TABLE raw_{n} AS SELECT * FROM read_json_auto('{ruta(B/(n+'.jsonl'))}', format='newline_delimited')")
    for n in ("ubicaciones","modelos_cargador","cargadores","usuarios","vehiculos","tarifas"):
        guardar(con,n,f"SELECT DISTINCT * FROM raw_{n}")
    reglas={
        "sesiones_carga":"""SELECT DISTINCT s.sesion_id,s.vehiculo_id,s.cargador_id,s.tarifa_id,
        CAST(s.inicio AS TIMESTAMPTZ) inicio,CAST(s.fin AS TIMESTAMPTZ) fin,
        CAST(s.energia_kwh AS DECIMAL(12,3)) energia_kwh
        FROM raw_sesiones_carga s JOIN vehiculos USING(vehiculo_id)
        JOIN cargadores USING(cargador_id) JOIN tarifas USING(tarifa_id)
        WHERE s.energia_kwh>=0 AND CAST(s.fin AS TIMESTAMPTZ)>CAST(s.inicio AS TIMESTAMPTZ)""",
        "pagos":"""SELECT DISTINCT p.pago_id,p.sesion_id,CAST(p.fecha_pago AS TIMESTAMPTZ) fecha_pago,
        CAST(p.importe AS DECIMAL(12,2)) importe,p.metodo,p.estado
        FROM raw_pagos p JOIN sesiones_carga USING(sesion_id)
        WHERE p.importe>=0 AND p.estado IN ('completado','fallido','reembolsado')""",
        "eventos_estado":"""SELECT DISTINCT e.cargador_id,CAST(e.instante AS TIMESTAMPTZ) instante,e.estado,e.potencia_kw,e.temperatura_c
        FROM raw_eventos_estado e JOIN cargadores c USING(cargador_id)
        WHERE e.estado IN ('libre','cargando','averiado') AND e.temperatura_c BETWEEN -40 AND 100
        AND CAST(e.instante AS TIMESTAMPTZ)<=TIMESTAMPTZ '2026-11-30 23:00:00+00'""",
        "incidencias":"""SELECT DISTINCT i.incidencia_id,i.cargador_id,i.modelo_id,i.ciudad,i.tipo,
        CAST(i.inicio AS TIMESTAMPTZ) inicio,CAST(i.fin AS TIMESTAMPTZ) fin,i.duracion_min
        FROM raw_incidencias i JOIN cargadores c USING(cargador_id)
        WHERE i.modelo_id=c.modelo_id AND i.tipo IN ('averia','sin_senal')
        AND i.duracion_min>0 AND (i.tipo='averia' OR i.duracion_min>=5)
        AND date_diff('minute',CAST(i.inicio AS TIMESTAMPTZ),CAST(i.fin AS TIMESTAMPTZ))=i.duracion_min"""
    }
    for n,sql in reglas.items():
        before=con.execute(f"SELECT count(*) FROM raw_{n}").fetchone()[0]
        after=guardar(con,n,sql)
        print(f"{n:22} entrada={before:6}  validas={after:6}  descartadas={before-after}")
    assert con.execute("SELECT count(*) FROM sesiones_carga").fetchone()[0]==60000
    assert con.execute("SELECT count(*) FROM incidencias").fetchone()[0]==4036
    assert con.execute("SELECT count(*) FROM eventos_estado").fetchone()[0]==2000
    assert con.execute("SELECT count(*) FROM (SELECT sesion_id FROM pagos WHERE estado='completado' GROUP BY sesion_id HAVING count(*)>1)").fetchone()[0]==0
    print("Controles de integridad: OK")

def gold(con):
    print("\n=== GOLD: tablas analiticas Parquet ===")
    # Preagregar cobros para no multiplicar energía por intentos de pago.
    con.execute("""CREATE VIEW cobros AS SELECT sesion_id,sum(importe) importe
        FROM pagos WHERE estado='completado' GROUP BY sesion_id""")
    consultas={
    "facturacion_semanal":"""SELECT CAST(date_trunc('week',s.inicio AT TIME ZONE 'Europe/Madrid') AS DATE) semana,
        u.ciudad,round(sum(s.energia_kwh),3) kwh,round(sum(coalesce(p.importe,0)),2) ingresos_eur,
        count(DISTINCT CAST(s.inicio AT TIME ZONE 'Europe/Madrid' AS DATE)) dias_con_datos
        FROM sesiones_carga s JOIN cargadores c USING(cargador_id)
        JOIN ubicaciones u USING(ubicacion_id) LEFT JOIN cobros p USING(sesion_id)
        WHERE s.inicio>=TIMESTAMPTZ '2026-09-01 00:00:00+02' AND s.inicio<TIMESTAMPTZ '2026-12-01 00:00:00+01'
        GROUP BY 1,2""",
    "indisponibilidad_mensual":"""WITH meses(mes,minutos) AS (VALUES ('2026-10',44700),('2026-11',43200)),
        flota AS (SELECT modelo_id,count(*) n FROM cargadores GROUP BY modelo_id),
        fallos AS (SELECT strftime(inicio AT TIME ZONE 'Europe/Madrid','%Y-%m') mes,modelo_id,
          sum(CASE WHEN tipo='averia' THEN duracion_min ELSE 0 END) min_averia,
          sum(CASE WHEN tipo='sin_senal' THEN duracion_min ELSE 0 END) min_sin_senal
          FROM incidencias GROUP BY 1,2)
        SELECT me.mes,m.nombre modelo,f.n cargadores,coalesce(a.min_averia,0) min_averia,
          coalesce(a.min_sin_senal,0) min_sin_senal,
          round(100.0*(coalesce(a.min_averia,0)+coalesce(a.min_sin_senal,0))/(me.minutos*f.n),3) pct_fuera_servicio
        FROM meses me CROSS JOIN flota f JOIN modelos_cargador m USING(modelo_id)
        LEFT JOIN fallos a ON a.mes=me.mes AND a.modelo_id=f.modelo_id""",
    "estado_actual":"""SELECT c.cargador_id,c.numero_serie,u.ciudad,u.nombre ubicacion,e.estado,e.instante
        FROM eventos_estado e JOIN cargadores c USING(cargador_id) JOIN ubicaciones u USING(ubicacion_id)
        QUALIFY row_number() OVER(PARTITION BY c.cargador_id ORDER BY e.instante DESC)=1"""
    }
    for n,sql in consultas.items(): print(f"{n:28} {guardar(con,n,sql,G)} filas")

PREGUNTAS={
"P1":("Sesiones del usuario 42 en noviembre", """SELECT s.sesion_id,c.numero_serie cargador,
    strftime(s.inicio AT TIME ZONE 'Europe/Madrid','%Y-%m-%d %H:%M') inicio,
    s.energia_kwh kwh,coalesce(p.importe,0) importe_eur,
    sum(coalesce(p.importe,0)) OVER(ORDER BY s.inicio,s.sesion_id) acumulado_eur
    FROM sesiones_carga s JOIN vehiculos v USING(vehiculo_id)
    JOIN cargadores c USING(cargador_id) LEFT JOIN cobros p USING(sesion_id)
    WHERE v.usuario_id=42 AND s.inicio>=TIMESTAMPTZ '2026-11-01 00:00:00+01'
      AND s.inicio<TIMESTAMPTZ '2026-12-01 00:00:00+01'
    ORDER BY s.inicio,s.sesion_id"""),
"P2":("Ingresos y kWh por semana y ciudad; septiembre-noviembre", """SELECT *,rank() OVER(PARTITION BY semana ORDER BY ingresos_eur DESC) puesto
    FROM facturacion_semanal ORDER BY semana,puesto,ciudad"""),
"P3":("Porcentaje fuera de servicio por modelo y mes; octubre-noviembre", """SELECT *,rank() OVER(PARTITION BY mes ORDER BY pct_fuera_servicio DESC) puesto
    FROM indisponibilidad_mensual ORDER BY mes,puesto,modelo"""),
"P4":("Perdida estimada por averias de cada cargador; noviembre", """WITH ingresos AS (
      SELECT s.cargador_id,sum(coalesce(p.importe,0)) ingresos_eur
      FROM sesiones_carga s LEFT JOIN cobros p USING(sesion_id)
      WHERE s.inicio>=TIMESTAMPTZ '2026-11-01 00:00:00+01'
        AND s.inicio<TIMESTAMPTZ '2026-12-01 00:00:00+01' GROUP BY 1),
    fallos AS (
      SELECT cargador_id,
        sum(CASE WHEN tipo='averia' THEN duracion_min ELSE 0 END)/60.0 h_averia,
        sum(CASE WHEN tipo='sin_senal' THEN duracion_min ELSE 0 END)/60.0 h_sin_senal
      FROM incidencias WHERE inicio>=TIMESTAMPTZ '2026-11-01 00:00:00+01'
        AND inicio<TIMESTAMPTZ '2026-12-01 00:00:00+01' GROUP BY 1),
    base AS (SELECT c.cargador_id,c.numero_serie,coalesce(i.ingresos_eur,0) ingresos_eur,
        coalesce(f.h_averia,0) h_averia,coalesce(f.h_sin_senal,0) h_sin_senal,
        720-coalesce(f.h_averia,0)-coalesce(f.h_sin_senal,0) h_operativas
      FROM cargadores c LEFT JOIN ingresos i USING(cargador_id) LEFT JOIN fallos f USING(cargador_id))
    SELECT numero_serie,ingresos_eur,round(h_averia,2) horas_averia,
      round(h_operativas,2) horas_operativas,
      round(ingresos_eur/nullif(h_operativas,0),4) eur_hora,
      round(h_averia*ingresos_eur/nullif(h_operativas,0),2) perdida_eur
    FROM base ORDER BY perdida_eur DESC NULLS LAST,numero_serie"""),
"P5":("Cargadores libres en Santiago; estado de hace como maximo 2 minutos", """SELECT numero_serie,ubicacion,estado,
    strftime(instante AT TIME ZONE 'Europe/Madrid','%Y-%m-%d %H:%M:%S') ultimo_evento
    FROM estado_actual WHERE ciudad='Santiago de Compostela' AND estado='libre'
    AND instante>=TIMESTAMPTZ '2026-11-30 23:58:00+01'
    AND instante<=TIMESTAMPTZ '2026-12-01 00:00:00+01'
    ORDER BY numero_serie""")
}

def mostrar(con,clave):
    titulo,sql=PREGUNTAS[clave]
    print(f"\n=== {clave}: {titulo} ===\n{sql}")
    t=time.perf_counter(); cur=con.execute(sql)
    cols=[x[0] for x in cur.description]; rows=cur.fetchall()
    ms=(time.perf_counter()-t)*1000
    def fmt(v):
        if isinstance(v,float): return f"{v:.3f}"
        return str(v)
    muestra=[[fmt(v) for v in row] for row in rows[:10]]
    widths=[max(len(c),*(len(r[i]) for r in muestra),0) for i,c in enumerate(cols)]
    print(" | ".join(c.ljust(w) for c,w in zip(cols,widths)))
    for row in muestra: print(" | ".join(v.ljust(w) for v,w in zip(row,widths)))
    print(f"Filas totales: {len(rows)} | Tiempo: {ms:.3f} ms")
    if clave=="P4": print(f"Perdida estimada total: {sum(r[-1] or 0 for r in rows):.2f} EUR")
    if clave=="P5": assert len(rows)==144 and ms<5000
    if clave=="P3": assert len(rows)==10
    if clave=="P4": assert len(rows)==2000
    # Guardar resultado completo local sin subir datos generados a GitHub.
    con.execute(f"COPY ({sql}) TO '{ruta(ROOT/(clave+'.csv'))}' (FORMAT CSV, HEADER)")
    return clave,len(rows),ms

def main():
    t=time.perf_counter()
    print("ChargeNet Galicia | Python", sys.version.split()[0],"| DuckDB",duckdb.__version__)
    for p in (B,S,G): p.mkdir(parents=True,exist_ok=True)
    # No se borran archivos ajenos. Los ficheros propios se regeneran.
    generar()
    con=duckdb.connect()
    con.execute("SET TimeZone='UTC'")
    silver(con); gold(con)
    # Consultas sobre datos persistidos, no únicamente sobre tablas en memoria.
    for folder in (S,G):
        for p in sorted(folder.glob("*.parquet")):
            n=p.stem
            con.execute(f"CREATE OR REPLACE VIEW parquet_{n} AS SELECT * FROM read_parquet('{ruta(p)}')")
    # Reutilizar las consultas con nombres de vistas de Parquet.
    import re
    nombres=[p.stem for folder in (S,G) for p in folder.glob("*.parquet")]
    con.execute("CREATE OR REPLACE VIEW cobros AS SELECT sesion_id,sum(importe) importe FROM parquet_pagos WHERE estado='completado' GROUP BY sesion_id")
    for k,(titulo,sql) in PREGUNTAS.items():
        for n in sorted(nombres,key=len,reverse=True):
            sql=re.sub(r"\b(FROM|JOIN)\s+"+re.escape(n)+r"\b",lambda m:m.group(1)+" parquet_"+n,sql)
        PREGUNTAS[k]=(titulo,sql)
    resumen=[mostrar(con,k) for k in PREGUNTAS]
    print("\n=== RESUMEN FINAL ===")
    for k,n,ms in resumen: print(f"{k}: {n:5} filas | {ms:9.3f} ms")
    print("Tiempo total:",round(time.perf_counter()-t,3),"s")
    print("Ficheros generados:")
    for p in sorted(ROOT.rglob("*")):
        if p.is_file(): print(p.relative_to(ROOT))
    con.close()

if __name__=="__main__":
    main()
