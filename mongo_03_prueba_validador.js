// Documento incorrecto: estado inexistente, temperatura fuera de rango
// y numero de serie mal formado. Pegar el bloque entero en mongosh.
try { db.cargadores_estado.insertOne({ _id: 99999, numero_serie: "XX-1", ubicacion: { ubicacion_id: 1, nombre: "Prueba", ciudad: "Lugo" }, modelo: { modelo_id: 1, nombre: "Voltia A22", tipo_corriente: "AC" }, ultimo_evento: { ts: new Date(), estado: "apagado", potencia_kw: 0, temperatura_c: 500 } });
} catch (e) { print(e.message);
print(JSON.stringify(e.errInfo.details.schemaRulesNotSatisfied, null, 1));
}
