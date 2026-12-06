// 0) Definir el filtro y la funcion de resumen (pegar una vez)
config.set("inspectDepth", 20);
// para que el plan se vea completo
const filtroP5 = { "ubicacion.ciudad": "Santiago de Compostela", "ultimo_evento.estado": "libre", "ultimo_evento.ts": { $gte: new Date("2026-11-30T23:58:00+01:00") } };
function resumen() { const e = db.cargadores_estado.find(filtroP5).explain("executionStats");
return { plan: e.queryPlanner.winningPlan, devueltos: e.executionStats.nReturned, claves_examinadas: e.executionStats.totalKeysExamined, documentos_examinados: e.executionStats.totalDocsExamined, milisegundos: e.executionStats.executionTimeMillis };
}
// 1) ANTES: sin indice (solo existe el de _id)
printjson(db.cargadores_estado.getIndexes());
printjson(resumen());
// 2) Crear el indice: primero las dos igualdades y al final el rango
db.cargadores_estado.createIndex( { "ubicacion.ciudad": 1, "ultimo_evento.estado": 1, "ultimo_evento.ts": 1 }, { name: "ix_ciudad_estado_ts" } );
// 3) DESPUES
printjson(db.cargadores_estado.getIndexes());
printjson(resumen());
// Medicion desde el cliente (captura adicional P5).
var inicioP5 = Date.now();
var resultadoP5 = db.cargadores_estado.find(filtroP5).toArray();
printjson({cargadores_disponibles: resultadoP5.length, tiempo_ms: Date.now() - inicioP5});
