
 // 1. Selección de la base de datos
db = db.getSiblingDB("chargenet");

// 2. Creación de la colección
db.createCollection("eventos");

// 3. Validador JSON Schema
db.runCommand({
  collMod: "eventos",
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["id_evento", "id_cargador", "instante", "estado"],
      properties: {
        id_evento: { bsonType: "string" },
        id_cargador: { bsonType: "int" },
        instante: { bsonType: "date" },
        estado: {
          enum: ["libre", "ocupado", "averiado"]
        },
        temperatura: {
          bsonType: ["double", "int", "null"]
        }
      }
    }
  },
  validationLevel: "strict",
  validationAction: "error"
});

// 4. Inserción de eventos ficticios
db.eventos.insertMany([
  {
    id_evento: "E001",
    id_cargador: 1,
    instante: ISODate("2026-12-01T10:00:00Z"),
    estado: "libre",
    temperatura: 22.5
  },
  {
    id_evento: "E002",
    id_cargador: 1,
    instante: ISODate("2026-12-01T10:01:00Z"),
    estado: "ocupado",
    temperatura: 24.3
  },
  {
    id_evento: "E003",
    id_cargador: 2,
    instante: ISODate("2026-12-01T10:00:00Z"),
    estado: "ocupado",
    temperatura: 28.4
  },
  {
    id_evento: "E004",
    id_cargador: 2,
    instante: ISODate("2026-12-01T10:01:00Z"),
    estado: "libre",
    temperatura: 23.2
  },
  {
    id_evento: "E005",
    id_cargador: 3,
    instante: ISODate("2026-12-01T10:00:00Z"),
    estado: "averiado",
    temperatura: 48.5
  },
  {
    id_evento: "E006",
    id_cargador: 4,
    instante: ISODate("2026-12-01T10:00:00Z"),
    estado: "libre",
    temperatura: 21.5
  },
  {
    id_evento: "E007",
    id_cargador: 5,
    instante: ISODate("2026-12-01T10:00:00Z"),
    estado: "ocupado",
    temperatura: 26.8
  },
  {
    id_evento: "E008",
    id_cargador: 6,
    instante: ISODate("2026-12-01T10:00:00Z"),
    estado: "libre",
    temperatura: null
  }
]);

// 5. Prueba de validación incorrecta
try {
  db.eventos.insertOne({
    id_evento: "E009",
    id_cargador: 1,
    instante: ISODate("2026-12-01T10:02:00Z"),
    estado: "incorrecto",
    temperatura: 25
  });
} catch (error) {
  if (error.code !== 121) throw error;
  print(error.message);
}

// 6. Consulta de cargadores libres
printjson(db.eventos.aggregate([
  {
    $sort: {
      id_cargador: 1,
      instante: -1,
      id_evento: -1
    }
  },
  {
    $group: {
      _id: "$id_cargador",
      estado: { $first: "$estado" },
      instante: { $first: "$instante" }
    }
  },
  {
    $match: { estado: "libre" }
  },
  {
    $sort: { _id: 1 }
  }
]).toArray());

// 7. Consulta de averías durante diciembre
printjson(db.eventos.aggregate([
  {
    $match: {
      estado: "averiado",
      instante: {
        $gte: ISODate("2026-12-01T00:00:00Z"),
        $lt: ISODate("2027-01-01T00:00:00Z")
      }
    }
  },
  {
    $group: {
      _id: "$id_cargador",
      minutos_averiado: { $sum: 1 }
    }
  },
  {
    $sort: { minutos_averiado: -1, _id: 1 }
  }
]).toArray());

// 8. Análisis antes de crear el índice
printjson(db.eventos.find({
  id_cargador: 2
}).sort({
  instante: -1
}).explain("executionStats"));

// 9. Creación del índice
db.eventos.createIndex({
  id_cargador: 1,
  instante: -1
});

// 10. Análisis después de crear el índice
printjson(db.eventos.find({
  id_cargador: 2
}).sort({
  instante: -1
}).explain("executionStats"));
