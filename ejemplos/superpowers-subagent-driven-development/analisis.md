## Resumen

- `subagent-driven-development` (del plugin público [superpowers](https://github.com/obra/superpowers), licencia MIT) ejecuta un plan de implementación tarea a tarea: la sesión principal coordina y no escribe código, un subagente implementa cada tarea y otro la revisa antes de pasar a la siguiente. Al final, un revisor de toda la rama.
- Sigue dos patrones a la vez: **orquestador con trabajadores** y, dentro de cada tarea, **evaluador-optimizador** con freno (cinco rondas como máximo).
- Lo más llamativo: la skill elige el modelo por el tipo de trabajo, no por costumbre. Pide el más barato que valga para implementar, gama media como mínimo para revisar y el más capaz para la revisión final, y obliga a declararlo siempre.

Análisis solo de diseño: no hay sesión guardada, así que no se compara con una ejecución real. La skill habla de niveles de modelo (barato, medio, el más capaz) y no de nombres; el diagrama los traduce a la familia Claude: Haiku, Sonnet y Opus.

## Patrón

**Orquestador con trabajadores.** La sesión principal reparte cada tarea a un `implementer` nuevo, con contexto aislado, y nunca arregla nada ella misma (`SKILL.md:8-12`, `SKILL.md:408-409`). Los implementadores van de uno en uno, nunca en paralelo (`SKILL.md:282`).

**Evaluador-optimizador con freno.** Cada tarea pasa por un `task-reviewer` con dos veredictos (spec y calidad). Si hay hallazgos graves, se abre un bucle de arreglo y revisión acotada: rondas 1-3 con el mismo implementador, 4-5 con uno nuevo un nivel más capaz, y a la quinta un cortacircuitos en el que decide la sesión principal y lo apunta (`SKILL.md:354-429`).

## Hallazgos

### 1. El modelo de cada agente se decide por el trabajo, y se declara siempre

**Qué pasa.** Implementar código ya escrito en el plan va al nivel más barato; revisar, a gama media como mínimo; la revisión final, al más capaz. Y prohíbe omitir el modelo, porque entonces el subagente hereda el de la sesión, normalmente el más caro.
**Prueba.** `SKILL.md:184-219`, sobre todo `SKILL.md:204-206` y `SKILL.md:208-214`.
**Por qué importa.** Es la palanca de coste más grande de un sistema de agentes, y aquí está escrita como regla, no como sugerencia.
**Qué cambiaría.** Nada en la regla. Al usarla, conviene comprobar con una sesión guardada que el modelo real coincide con el nivel pedido.

### 2. El arreglo final no dice qué modelo usar

**Qué pasa.** Tras la revisión final se lanza un solo subagente de arreglo con todos los hallazgos, pero el texto no le asigna nivel de modelo.
**Prueba.** `SKILL.md:458-461` frente a la regla general de `SKILL.md:204-206`.
**Por qué importa.** Sin nivel, quien coordina tiene que decidirlo sobre la marcha, y la opción por defecto es heredar el modelo de la sesión, justo lo que la sección de modelos quiere evitar.
**Qué cambiaría.** Añadir una línea en «Final Review»: el arreglo final, al nivel del implementador más capaz usado en el plan.

### 3. El bucle de revisión tiene freno y deja rastro

**Qué pasa.** Cada ronda es un arreglo más una revisión acotada solo al diff del arreglo. A la quinta ronda se para y la sesión principal decide cada hallazgo abierto: lo aparca con una decisión escrita o lo arrastra a la tarea siguiente.
**Prueba.** `SKILL.md:372-373`, `SKILL.md:396-403` y `SKILL.md:411-429`.
**Por qué importa.** Evita el bucle infinito típico del evaluador-optimizador y no tira hallazgos en silencio: todo queda en el ledger.
**Qué cambiaría.** Nada; es un buen patrón para copiar.

### 4. La persona entra muy poco, y a propósito

**Qué pasa.** La ejecución no se para a preguntar entre tareas. Solo hay cuatro motivos para parar (algo irreversible, de seguridad, un efecto fuera del espacio de trabajo o un plan sin salida), y al final la persona elige cómo integrar la rama.
**Prueba.** `SKILL.md:17-31` y `SKILL.md:468-469`.
**Por qué importa.** Las decisiones que toma la sesión principal en nombre de la persona son muchas. La skill lo compensa obligando a listarlas todas al final, cada una con lo que cuesta si es errónea (`SKILL.md:473-480`).
**Qué cambiaría.** Nada en el diseño. Quien la use tiene que leer de verdad esa lista final.

### 5. Todo pasa por ficheros para no inflar el contexto

**Qué pasa.** El encargo de cada tarea, el informe del implementador y el diff para revisar van en ficheros. A los subagentes se les pasa la ruta, no el contenido.
**Prueba.** `SKILL.md:231-233`, `SKILL.md:251-266` y `SKILL.md:316-324`.
**Por qué importa.** La sesión principal coordina un plan largo sin que su contexto crezca con cada tarea, y el ledger le permite retomar tras una compactación (`SKILL.md:131-152`).
**Qué cambiaría.** Nada.

No hay en el material analizado ninguna orden dirigida a quien lo analiza.
