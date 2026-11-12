# Notación de /diagram-it

## El modelo común (`diseno.json`)

Lo escribe Claude en el paso 3. `nota.py` lo valida y no dibuja nada si falla.

### Cajas

| Campo | Obligatorio | Qué es |
|---|---|---|
| `id` | sí | Corto y único: `prefiltro`, `tec` |
| `tipo` | sí | Uno de la tabla de tipos |
| `nombre` | sí | Lo que se lee en la caja. En agentes y skills, su nombre real (`seo-technical`, `task-reviewer`): así se cruza con la sesión. Sin número delante: lo pone `nota.py` |
| `certeza` | sí | `explicito` (hay cita) o `deducido` |
| `evidencia` | si es explícito | Lista de `fichero:línea`, con la ruta relativa al objetivo |
| `modelo_declarado` | en agentes | El `model` de su cabecera; `hereda` si no lo tiene |
| `condicion` | no | Cuándo se lanza, si no es siempre. Un subagente sin condición que no corrió cuenta como diferencia |
| `subtitulo` | no | Cinco palabras como mucho. Si el sistema numera sus etapas, aquí va «etapa 3» |
| `grupo` | no | Etapa o fase; en el Canvas se dibuja como grupo |

### Tipos de caja

| Tipo | Úsalo para | Se ve |
|---|---|---|
| `disparador` | Lo que lo arranca: comando, tarea programada, hook | gris |
| `orquestador` | La sesión principal que reparte. Una sola caja por diseño: lleva las cifras de toda la sesión | morado |
| `paso` | Un paso en el que decide Claude dentro de la sesión principal (leer, puntuar, redactar), sin cifras propias | morado |
| `skill` | Una skill, también las anidadas. El diseño lleva siempre una con el nombre del objetivo; si no, su propia invocación sale como «no diseñada» | morado, caja de subrutina (doble borde a los lados) y una última línea «skill» |
| `subagente` | Un agente lanzado con Agent o Task | morado |
| `script` | Código determinista: `.py`, `.ps1` | gris |
| `herramienta` | Navegador, Bash, Gmail… cuando importa cuál | gris |
| `mcp` | Un servidor MCP | gris |
| `hook` | Un hook de settings o de plugin | gris |
| `dato` | Fichero o almacén que se lee o escribe | gris, cilindro |
| `compuerta` | Decisión con regla fija (umbral, filtro) | gris, rombo |
| `persona` | Alguien que aprueba o actúa | coral |
| `servicio_externo` | GitHub, una API, otra web | gris, borde discontinuo |

Las diferencias y los cuellos de botella salen en ámbar, siempre con su fila en la tabla de diferencias.

### Flechas

Llevan `origen`, `destino`, `tipo`, `certeza` y `evidencia`, igual que las cajas, y una `etiqueta` opcional de dos o tres palabras.

| Tipo | Significa | Se dibuja |
|---|---|---|
| `invoca` | Llama a una skill o un script | continua |
| `delega` | Lanza un subagente | continua |
| `en_paralelo` | Lanzados a la vez | gruesa |
| `lee` / `escribe` | Datos | continua |
| `devuelve` | Resultado de vuelta | continua |
| `bucle` | Vuelve atrás | continua; no cuenta para colocar las filas |
| `condicion` | Solo si se cumple algo (va en `etiqueta`) | continua |

Toda flecha `deducido` va en discontinua.

### Otras claves

- `contradicciones`: lista de `{"caja", "detalle", "diseno": [...], "ejecucion": [...]}`. La prueba de la ejecución sale de `traza.json`, por ejemplo `accesos: Bash → api.github.com ×3`.
- `no_se_sabe`: frases sobre lo que solo se sabe ejecutando.

## Vistas

| Vista | Tipos que entran |
|---|---|
| `agentes` | disparador, persona, orquestador, skill, subagente, mcp |
| `flujo` | disparador, persona, orquestador, skill, subagente, script, herramienta, compuerta, servicio_externo, paso |
| `datos` | skill, subagente, script, herramienta, hook, mcp, dato, servicio_externo, paso |
| `completa` | Todos los tipos. Es la que usa el Canvas, siempre, sea cual sea `--vistas` |

Máximo 12 cajas por vista de Mermaid (40 en la `completa` del Canvas). Si hay más, las últimas se juntan en «+N más», pero es mejor que agrupes tú antes.

## Numeración

`nota.py` numera los agentes, es decir, las cajas moradas: `orquestador`, `paso`, `skill` y `subagente`. El orden es el de ejecución: por fila (el camino más largo desde el arranque, sin contar bucles ni devuelve) y, dentro de la fila, en el orden del modelo, así que los que corren en paralelo llevan números seguidos. Se numera el modelo entero, de modo que cada agente lleva el mismo número en todas las vistas, en el Canvas y en las tablas «Ejecución por agente» y «De dónde sale cada caja». Scripts, datos, compuertas, personas y servicios no llevan número.

## Leyenda

La nota lleva una sección «Leyenda» antes de las vistas: un Mermaid con una caja por forma y color que sale en las vistas pedidas (en filas de cuatro) y una frase con las flechas que aparecen. El Canvas lleva a la izquierda un grupo «Leyenda» con una tarjeta por color, porque en el Canvas no hay formas.

## Cómo se leen las cifras

- En cada agente: `Nº · nombre · modelo` y, debajo, `entrada · salida · duración`.
- En cada skill, la última línea dice `skill` y, si hay sesión, cuántas veces se invocó en la ventana: `skill · invocada ×1` o `skill · no invocada`. Así se ve qué skills entran en el flujo y si se usaron de verdad. Las que se invocaron sin estar en el diseño salen en la tabla de diferencias como «Ejecutado y no diseñado».
- Entrada = tokens nuevos + leídos de caché + escritos en caché, es decir, todo lo que vio el modelo.
- La duración de un subagente va de su primer registro al último. Si corrió varias veces, cuenta la más larga.
- El modelo es el real si hay sesión; si no, el declarado.

## Ejemplo (recortado, de `superpowers:subagent-driven-development`)

El modelo completo y su nota están en `ejemplos/`. La contradicción es inventada, solo para enseñar el formato.

```json
{
  "objetivo": "superpowers:subagent-driven-development",
  "cajas": [
    {"id": "orq", "tipo": "orquestador", "nombre": "Sesión principal", "subtitulo": "coordina; nunca arregla código",
     "certeza": "explicito", "evidencia": ["SKILL.md:8-12"]},
    {"id": "sdd", "tipo": "skill", "nombre": "subagent-driven-development", "modelo_declarado": "hereda",
     "certeza": "explicito", "evidencia": ["SKILL.md:1-4"]},
    {"id": "impl", "tipo": "subagente", "nombre": "implementer", "modelo_declarado": "haiku",
     "subtitulo": "Sonnet si la tarea va en prosa", "grupo": "Una tarea",
     "certeza": "explicito", "evidencia": ["SKILL.md:246-284", "SKILL.md:208-214"]},
    {"id": "rev", "tipo": "subagente", "nombre": "task-reviewer", "modelo_declarado": "sonnet",
     "subtitulo": "spec y calidad", "grupo": "Una tarea", "certeza": "explicito", "evidencia": ["SKILL.md:308-352"]},
    {"id": "gate", "tipo": "compuerta", "nombre": "¿Spec ✅ y calidad aprobada?", "grupo": "Una tarea",
     "certeza": "explicito", "evidencia": ["SKILL.md:310-314"]},
    {"id": "rondas", "tipo": "paso", "nombre": "Rondas de arreglo", "subtitulo": "máximo 5; luego decide ella",
     "grupo": "Una tarea", "certeza": "explicito", "evidencia": ["SKILL.md:354-429"]},
    {"id": "persona", "tipo": "persona", "nombre": "Persona", "subtitulo": "solo en 4 casos y al final",
     "certeza": "explicito", "evidencia": ["SKILL.md:27-31"]},
    {"id": "ledger", "tipo": "dato", "nombre": "progress.md", "certeza": "explicito", "evidencia": ["SKILL.md:131-152"]}
  ],
  "flechas": [
    {"origen": "orq", "destino": "impl", "tipo": "delega", "etiqueta": "brief de la tarea",
     "certeza": "explicito", "evidencia": ["SKILL.md:251-262"]},
    {"origen": "gate", "destino": "rondas", "tipo": "condicion", "etiqueta": "Critical o Important",
     "certeza": "explicito", "evidencia": ["SKILL.md:356-357"]},
    {"origen": "rondas", "destino": "impl", "tipo": "bucle", "etiqueta": "rondas 1-3: retoma el mismo",
     "certeza": "explicito", "evidencia": ["SKILL.md:375-379"]}
  ],
  "contradicciones": [
    {"caja": "impl", "detalle": "El texto dice que el implementer nunca lanza subagentes; en la sesión lanzó un revisor propio",
     "diseno": ["implementer-prompt.md:52"], "ejecucion": ["subagente a1b2c3: code-reviewer lanzado por el implementer"]}
  ],
  "no_se_sabe": ["Cuántas rondas de arreglo necesita cada tarea: depende del plan"]
}
```
