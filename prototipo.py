import csv,json,random,datetime as dt, pathlib, shutil, time
import duckdb
R=random.Random(42); root=pathlib.Path('lago'); start=time.perf_counter()
if root.exists(): shutil.rmtree(root)
for layer in ('bronze','silver','gold'): (root/layer).mkdir(parents=True)
b=root/'bronze'; base=dt.datetime(2026,11,1)
def csvwrite(name,cols,rows):
    with (b/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f); w.writerow(cols); w.writerows(rows)
    print(name,len(rows))
csvwrite('usuario',['id_usuario','alias'],[(i,f'U{i}') for i in range(1,501)])
csvwrite('vehiculo',['id_vehiculo','id_usuario','modelo'],[(i,i,'EV') for i in range(1,501)])
csvwrite('estacion',['id_estacion','nombre','municipio'],[(i,f'Estacion {i}', ['Vigo','Coruna','Lugo'][i%3]) for i in range(1,11)])
csvwrite('cargador',['id_cargador','id_estacion','potencia_kw'],[(i,(i-1)//10+1,50) for i in range(1,101)])
s=[]; p=[]
for i in range(1,5001):
    c=R.choices(range(1,101),weights=[3 if j<20 else 1 for j in range(100)])[0]; v=R.randint(1,500); t=base+dt.timedelta(days=R.randrange(30),hours=R.choice([8,9,12,17,18,19,21]),minutes=R.randrange(60)); k=round(R.uniform(5,35),2); f=t+dt.timedelta(minutes=45)
    s.append((i,v,c,t,f,k)); p.append((i,i,round(k*.35,2),f))
s+=s[:50]; s.append((5001,1,999,base,base+dt.timedelta(hours=1),10))
csvwrite('sesion',['id_sesion','id_vehiculo','id_cargador','inicio','fin','kwh'],s); csvwrite('pago',['id_pago','id_sesion','importe','fecha'],p)
with (b/'eventos.jsonl').open('w') as f:
    for i in range(1,40001):
        c=(i-1)%100+1; t=base+dt.timedelta(days=29,minutes=(i-1)//100); estado=R.choices(['libre','ocupado','averiado'],[55,40,5])[0]
        e=dict(id_evento=i,id_cargador=c,instante=t.isoformat(),estado=estado,temperatura=round(R.uniform(15,45),1)); f.write(json.dumps(e)+'\n')
        if i%1000==0: f.write(json.dumps(e)+'\n')
print('eventos 40040')
con=duckdb.connect()
for n in ['usuario','vehiculo','estacion','cargador','sesion','pago']:
    con.execute(f"CREATE TABLE raw_{n} AS SELECT * FROM read_csv_auto('{b}/{n}.csv')")
con.execute(f"CREATE TABLE raw_eventos AS SELECT * FROM read_json_auto('{b}/eventos.jsonl')")
for n in ['usuario','vehiculo','estacion','cargador']:
    con.execute(f'CREATE TABLE {n} AS SELECT * FROM raw_{n}')
con.execute('CREATE TABLE sesion AS SELECT DISTINCT s.* FROM raw_sesion s JOIN cargador c USING(id_cargador) JOIN vehiculo v USING(id_vehiculo) WHERE kwh>=0 AND fin>inicio')
con.execute('CREATE TABLE pago AS SELECT DISTINCT p.* FROM raw_pago p JOIN sesion s USING(id_sesion) WHERE importe>=0')
con.execute("CREATE TABLE eventos AS SELECT DISTINCT e.* FROM raw_eventos e JOIN cargador c USING(id_cargador) WHERE estado IN ('libre','ocupado','averiado')")
for n in ['usuario','vehiculo','estacion','cargador','sesion','pago','eventos']:
    print('SILVER',n,con.execute(f'SELECT count(*) FROM {n}').fetchone()[0]); con.execute(f"COPY {n} TO '{root}/silver/{n}.parquet' (FORMAT PARQUET)")
con.execute('CREATE TABLE facturacion AS SELECT e.id_estacion,e.nombre,sum(p.importe) euros FROM estacion e JOIN cargador c USING(id_estacion) JOIN sesion s USING(id_cargador) JOIN pago p USING(id_sesion) GROUP BY 1,2')
con.execute('CREATE TABLE estado_actual AS SELECT id_cargador,estado,instante FROM eventos QUALIFY row_number() OVER(PARTITION BY id_cargador ORDER BY instante DESC,id_evento DESC)=1')
for n in ['facturacion','estado_actual']: con.execute(f"COPY {n} TO '{root}/gold/{n}.parquet' (FORMAT PARQUET)")
queries=["SELECT s.id_sesion,s.inicio,s.kwh,p.importe FROM sesion s JOIN vehiculo v USING(id_vehiculo) LEFT JOIN pago p USING(id_sesion) WHERE v.id_usuario=1 ORDER BY s.inicio",'SELECT * FROM facturacion ORDER BY euros DESC,id_estacion LIMIT 5','SELECT hour(inicio) hora,sum(kwh) kwh FROM sesion GROUP BY 1 ORDER BY 2 DESC',"WITH a AS (SELECT s.id_cargador,sum(p.importe)/720.0 euros_hora FROM sesion s JOIN pago p USING(id_sesion) GROUP BY 1), b AS (SELECT id_cargador,count(*)/60.0 horas FROM eventos WHERE estado='averiado' GROUP BY 1) SELECT b.id_cargador,horas,round(horas*coalesce(euros_hora,0),2) perdida_estimada FROM b LEFT JOIN a USING(id_cargador) ORDER BY perdida_estimada DESC", "SELECT * FROM estado_actual WHERE estado='libre' ORDER BY id_cargador"]
for i,q in enumerate(queries,1):
    t=time.perf_counter(); rows=con.execute(q).fetchall(); print('P',i,q,'\n',rows[:10],'\nfilas:',len(rows),'segundos:',round(time.perf_counter()-t,4))
print('Tiempo total',time.perf_counter()-start)
