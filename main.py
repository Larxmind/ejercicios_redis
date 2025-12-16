import redis
import json
import time
from redis.commands.search.field import TextField, NumericField, TagField
from redis.commands.search.indexDefinition import IndexDefinition, IndexType
from redis.commands.search.query import Query
from redis.commands.search import reducers

# --- CONFIGURACIÓN E INICIO ---
print("--- INICIANDO SISTEMA SMART CAMPUS ---")

# Conexión a Redis (Redis Stack necesario para JSON y Search)
# decode_responses=True nos permite recibir strings en lugar de bytes
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

try:
    # Limpiamos la DB para asegurar que el script no de errores por datos antiguos
    r.flushall()
    print("✅ Base de datos limpiada para la ejecución.\n")
except Exception as e:
    print(f"❌ Error conectando a Redis: {e}")
    exit()

def print_header(title):
    print(f"\n{'-'*60}")
    print(f"🔹 {title}")
    print(f"{'-'*60}")

print_header("1. Crear registros clave-valor")

r.set("sensor:temp:aula101", "22.5")
r.set("sensor:temp:aula102", "24.0")
r.set("sensor:temp:aula201", "21.0")
r.set("sensor:humedad:aula101", "45")
print("Registros creados: Sensores de temperatura y humedad.")

print_header("2. Obtener y mostrar el número de claves registradas")
num_keys = r.dbsize()
print(f"Total de claves en la base de datos: {num_keys}")

print_header("3. Obtener y mostrar un registro en base a una clave")
val_101 = r.get("sensor:temp:aula101")
print(f"Valor de 'sensor:temp:aula101': {val_101}°C")

print_header("4. Actualizar el valor de una clave y mostrar el nuevo valor")
r.set("sensor:temp:aula101", "23.0")
new_val_101 = r.get("sensor:temp:aula101")
print(f"Valor actualizado de 'sensor:temp:aula101': {new_val_101}°C")

print_header("5. Eliminar una clave-valor y mostrar la clave y el valor eliminado")

key_to_del = "sensor:temp:aula102"
val_to_del = r.get(key_to_del)
r.delete(key_to_del)
print(f"Eliminado: {key_to_del} que tenía el valor: {val_to_del}")

print_header("6. Obtener y mostrar todas las claves guardadas")
keys = r.keys("*")
print(f"Claves actuales: {keys}")

print_header("7. Obtener y mostrar todos los valores guardados")

for k in keys:

    if r.type(k) == 'string': 
        print(f"   -> Clave: {k}, Valor: {r.get(k)}")

r.set("sensor:luz:aula1", "ON")
r.set("sensor:luz:aula2", "OFF")
r.set("sensor:luz:aula3", "ON")
r.set("sensor:temp:aula1", "20")
r.set("sensor:temp:aula2", "25")

print_header("8. Obtener registros con patrón '*' (Todos los sensores de luz)")

keys_star = r.keys("sensor:luz:*")
print("Patrón 'sensor:luz:*':")
for k in keys_star:
    print(f"   - {k}: {r.get(k)}")

print_header("9. Obtener registros con patrón '[]' (Aulas 1 o 2)")

keys_bracket = r.keys("sensor:luz:aula[1-2]")
print("Patrón 'sensor:luz:aula[1-2]':")
for k in keys_bracket:
    print(f"   - {k}: {r.get(k)}")

print_header("10. Obtener registros con patrón '?' (Carácter único)")

keys_q = r.keys("sensor:temp:aula?")
print("Patrón 'sensor:temp:aula?':")
for k in keys_q:
    print(f"   - {k}: {r.get(k)}")

print_header("11. Obtener varios registros y filtrarlos por valor concreto")

target_val = "ON"
all_luz = r.keys("sensor:luz:*")
print(f"Filtrando sensores con valor '{target_val}':")
for k in all_luz:
    if r.get(k) == target_val:
        print(f"   ✅ {k} está encendido.")

print_header("12. Actualizar una serie de registros en base a un filtro")

sensors_t = r.keys("sensor:temp:aula?")
print("Aumentando temperatura en +1:")
for k in sensors_t:
    old_v = r.get(k)
    new_v = r.incrbyfloat(k, 1.0) 
    print(f"   - {k}: {old_v} -> {new_v}")

print_header("13. Eliminar una serie de registros en base a un filtro")
keys_to_del = r.keys("sensor:luz:*")
count = 0
if len(keys_to_del) > 0:
    count = r.delete(*keys_to_del)
print(f"Se han eliminado {count} sensores de luz.")

print_header("14. Crear estructura JSON de array")
datos_json = [
    {"id": 1, "nombre": "Ana", "rol": "estudiante", "facultad": "Ingenieria"},
    {"id": 2, "nombre": "Luis", "rol": "profesor", "facultad": "Ciencias"},
    {"id": 3, "nombre": "Carla", "rol": "estudiante", "facultad": "Arte"},
    {"id": 4, "nombre": "Pepe", "rol": "estudiante", "facultad": "Ingenieria"}
]
r.json().set("campus:accesos", "$", datos_json)
print("JSON Array guardado en 'campus:accesos'.")
print(json.dumps(r.json().get("campus:accesos"), indent=2))

print_header("15. Realizar filtro por atributo en JSON")
resultado = r.json().get("campus:accesos", "$.[?(@.facultad=='Ingenieria')]")
print("Filtrando personas de 'Ingenieria':")
print(json.dumps(resultado, indent=2))

print_header("16. Crear una lista en Redis")
key_lista = "mantenimiento:cola"
r.lpush(key_lista, "Reparar Proyector Aula 1")
r.lpush(key_lista, "Cambiar Luz Pasillo")
r.lpush(key_lista, "Revisar Aire Acondicionado")
r.lpush(key_lista, "Limpiar Servidor")
print(f"Lista creada '{key_lista}' con tareas pendientes.")
print(r.lrange(key_lista, 0, -1))

print_header("17. Obtener elementos de una lista con un filtro")
todas_tareas = r.lrange(key_lista, 0, -1)
print("Buscando tareas de 'Luz' o 'Proyector':")
for tarea in todas_tareas:
    if "Luz" in tarea or "Proyector" in tarea:
        print(f"Tarea encontrada: {tarea}")

print_header("18. Crear datos con índices y esquema (RediSearch)")

devices = [
    {"id": "iot:1", "nombre": "Camara Entrada", "tipo": "seguridad", "bateria": 90, "zona": "norte"},
    {"id": "iot:2", "nombre": "Sensor Humo", "tipo": "seguridad", "bateria": 45, "zona": "sur"},
    {"id": "iot:3", "nombre": "Panel Informativo", "tipo": "pantalla", "bateria": 100, "zona": "norte"},
    {"id": "iot:4", "nombre": "Camara Pasillo", "tipo": "seguridad", "bateria": 85, "zona": "norte"},
    {"id": "iot:5", "nombre": "Termostato", "tipo": "clima", "bateria": 10, "zona": "sur"}
]

for d in devices:
    r.hset(d["id"], mapping={k:v for k,v in d.items() if k != "id"})

print("Datos IoT insertados.")

# 2. Creamos el índice
index_name = "idx:iot"
try:
    schema = (
        TextField("nombre"),
        TagField("tipo"),
        TagField("zona"),
        NumericField("bateria")
    )
    definition = IndexDefinition(prefix=["iot:"], index_type=IndexType.HASH)
    
    r.ft(index_name).create_index(schema, definition=definition)
    print(f"Índice '{index_name}' creado correctamente.")
except Exception as e:
    print(f"El índice ya existía o hubo un error leve: {e}")

print_header("19. Realizar una búsqueda con índices en base a un campo")
query_str = "@tipo:{seguridad} @zona:{norte}"
q = Query(query_str)
res = r.ft(index_name).search(q)

print(f"Buscando: {query_str}")
print(f"   Resultados encontrados: {res.total}")
for doc in res.docs:
    print(f"   - ID: {doc.id}, Nombre: {doc.nombre}, Batería: {doc.bateria}%")

print_header("20. Realizar un group by usando los índices")
req = redis.commands.search.aggregation.AggregateRequest("*").group_by(
    "@zona", 
    reducers.count().alias("num_dispositivos")
)

res_agg = r.ft(index_name).aggregate(req)

print("Agrupación por ZONA (Cantidad de dispositivos):")
for row in res_agg.rows:
    zona = row[1] 
    cantidad = row[3]
    print(f"Zona: {zona} -> {cantidad} dispositivos")

print("\nEJECUCIÓN COMPLETADA CON ÉXITO")