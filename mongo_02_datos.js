// ChargeNet Galicia · Datos sinteticos con semilla fija
// Ejecutar despues de mongo_01_validador.js: load("mongo_02_datos.js")
// Instante de referencia ("ahora"): 01/12/2026 00:00 (Madrid)
(function () {
// Generador pseudoaleatorio (mulberry32) para que los datos se repitan
let semilla = 42;
function azar() { semilla = (semilla + 0x6D2B79F5) | 0;
let t = Math.imul(semilla ^ (semilla >>> 15), 1 | semilla);
t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
} const entero = (a, b) => a + Math.floor(azar() * (b - a + 1));
const decimal = (a, b) => Math.round((a + azar() * (b - a)) * 10) / 10;
// Mismas reglas que en PostgreSQL, para que los identificadores coincidan
const ciudades = ["A Coruña", "Santiago de Compostela", "Ferrol", "Lugo", "Ourense", "Pontevedra", "Vigo", "Vilagarcía de Arousa"];
const modelos = [ { modelo_id: 1, nombre: "Voltia A22", tipo_corriente: "AC", kw: 22, fallo: 0.6 }, { modelo_id: 2, nombre: "Voltia R50", tipo_corriente: "DC", kw: 50, fallo: 1.0 }, { modelo_id: 3, nombre: "Electra T22", tipo_corriente: "AC", kw: 22, fallo: 0.8 }, { modelo_id: 4, nombre: "Electra HPC150", tipo_corriente: "DC", kw: 150, fallo: 1.6 }, { modelo_id: 5, nombre: "Norvolt Q60", tipo_corriente: "DC", kw: 60, fallo: 1.1 } ];
const codigos = ["E01_CONECTOR", "E02_SOBRETEMP", "E03_COMUNICACION", "E04_PAGO", "E05_TENSION"];
const ahora = new Date("2026-12-01T00:00:00+01:00");
const estados = [];
const incidencias = [];
const meses = [ { inicio: new Date("2026-10-01T00:00:00+02:00"), dias: 31 }, { inicio: new Date("2026-11-01T00:00:00+01:00"), dias: 30 } ];
for (let i = 1;
i <= 2000;
i++) { const s = ((i - 1) % 200) + 1;
const ciudad = ciudades[(s - 1) % 8];
const m = modelos[(i - 1) % 5];
// Ultimo evento: el 95 % tiene menos de 60 s;
// el 5 % esta desactualizado
const r = azar();
const estado = r < 0.62 ? "libre" : r < 0.96 ? "cargando" : "averiado";
const antiguedad = azar() < 0.95 ? entero(1, 60) : entero(300, 7200);
const evento = { ts: new Date(ahora.getTime() - antiguedad * 1000), estado: estado, potencia_kw: estado === "cargando" ? decimal(m.kw * 0.4, m.kw * 0.9) : 0, temperatura_c: decimal(8, 45), errores: estado === "averiado" ? [codigos[entero(0, 4)]] : [] };
// Cada tipo de modelo envia campos distintos
if (m.tipo_corriente === "DC") { evento.extra = { refrigeracion: azar() < 0.5 ? "liquida" : "aire", tension_v: entero(380, 820) };
} else { evento.extra = { fases: azar() < 0.8 ? 3 : 1 };
} estados.push({ _id: i, numero_serie: "CN-" + String(i).padStart(5, "0"), ubicacion: { ubicacion_id: s, nombre: ciudad + " - Punto " + s, ciudad: ciudad }, modelo: { modelo_id: m.modelo_id, nombre: m.nombre, tipo_corriente: m.tipo_corriente }, ultimo_evento: evento });
// Incidencias: como maximo una por quincena (sin solapes)
meses.forEach(function (mes) { const mitad = Math.floor(mes.dias * 1440 / 2);
[0, 1].forEach(function (q) { if (azar() >= m.fallo / 2) return;
const tipo = azar() < 0.7 ? "averia" : "sin_senal";
const duracion = tipo === "averia" ? entero(15, 720) : entero(5, 180);
const minuto = q * mitad + entero(0, mitad - duracion - 1);
const inicio = new Date(mes.inicio.getTime() + minuto * 60000);
const doc = { cargador_id: i, modelo_id: m.modelo_id, ciudad: ciudad, tipo: tipo, inicio: inicio, fin: new Date(inicio.getTime() + duracion * 60000), duracion_min: duracion };
if (tipo === "averia") { const n = entero(1, 4);
const codigo = codigos[entero(0, 4)];
doc.lecturas = [];
for (let k = 0;
k < n;
k++) { doc.lecturas.push({ ts: new Date(inicio.getTime() + k * 60000), codigo_error: codigo, temperatura_c: decimal(20, 80) });
} } incidencias.push(doc);
});
});
} db.cargadores_estado.deleteMany({});
db.incidencias.deleteMany({});
db.cargadores_estado.insertMany(estados);
db.incidencias.insertMany(incidencias);
print("cargadores_estado: " + db.cargadores_estado.countDocuments());
print("incidencias: " + db.incidencias.countDocuments());
})();
