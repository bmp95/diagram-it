---
tipo: output
fecha: 2026-11-12
tema: diagrama de superpowers:subagent-driven-development hecho con /diagram-it
---

# superpowers:subagent-driven-development — cómo está montado y cómo se ejecutó

Ejecución: sin sesión: solo diseño.
Pizarra: [[2026-11-12-diagram-it-superpowers-subagent-driven-development.canvas]]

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

## Leyenda

```mermaid
flowchart LR
  l_agente["Nº · agente · modelo"]
  l_skill[["Nº · skill · modelo<br/>skill"]]
  l_compuerta{"Compuerta: regla fija"}
  l_dato[("Dato: fichero o tabla")]
  l_persona(["Persona"])
  l_agente ~~~ l_skill ~~~ l_compuerta ~~~ l_dato
  classDef script fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A
  classDef claude fill:#EEEDFE,stroke:#534AB7,color:#26215C
  classDef persona fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
  classDef externo fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A,stroke-dasharray:4 3
  classDef diferencia fill:#FAEEDA,stroke:#854F0B,color:#412402
  class l_agente,l_skill claude
  class l_compuerta,l_dato script
  class l_persona persona
```

Flechas: continua, invoca, delega o pasa datos. El número es el orden de ejecución de cada agente: es el mismo en todas las vistas, en el Canvas y en las tablas.

## Vista de agentes

```mermaid
flowchart TD
  n_orq["1 · Sesión principal<br/>coordina; nunca arregla código"]
  n_sdd[["2 · subagent-driven-development · hereda<br/>skill"]]
  n_worktrees[["3 · using-git-worktrees · hereda<br/>espacio aislado<br/>skill"]]
  n_impl["4 · implementer · Haiku<br/>Sonnet si la tarea va en prosa"]
  n_rev["5 · task-reviewer · Sonnet<br/>spec y calidad"]
  n_rescate["7 · implementer nuevo · Sonnet<br/>rondas 4-5, un nivel más"]
  n_rerev["8 · re-reviewer · Haiku<br/>solo el diff del arreglo"]
  n_final["9 · code-reviewer final · Opus<br/>toda la rama, un arreglo"]
  n_finishing[["10 · finishing-a-development-branch · hereda<br/>integrar la rama<br/>skill"]]
  n_persona(["Persona<br/>solo en 4 casos y al final"])
  n_orq -- "sigue sus pasos" --> n_sdd
  n_orq -- "antes de empezar" --> n_worktrees
  n_orq -- "brief de la tarea" --> n_impl
  n_orq -- "solo si es irreversible o sin salida" --> n_persona
  n_impl -- "DONE: diff en un fichero" --> n_rev
  n_rescate -- "diff del arreglo" --> n_rerev
  n_impl -- "arreglo de las rondas 1-3" --> n_rerev
  n_rerev -- "resuelto y era la última" --> n_final
  n_final -- "revisión limpia" --> n_finishing
  n_finishing -- "elige cómo integrar" --> n_persona
  classDef script fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A
  classDef claude fill:#EEEDFE,stroke:#534AB7,color:#26215C
  classDef persona fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
  classDef externo fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A,stroke-dasharray:4 3
  classDef diferencia fill:#FAEEDA,stroke:#854F0B,color:#412402
  class n_orq,n_sdd,n_worktrees,n_impl,n_rev,n_rescate,n_rerev,n_final,n_finishing claude
  class n_persona persona
```

## Vista de flujo

```mermaid
flowchart TD
  n_orq["1 · Sesión principal<br/>coordina; nunca arregla código"]
  n_sdd[["2 · subagent-driven-development · hereda<br/>skill"]]
  n_worktrees[["3 · using-git-worktrees · hereda<br/>espacio aislado<br/>skill"]]
  n_impl["4 · implementer · Haiku<br/>Sonnet si la tarea va en prosa"]
  n_rev["5 · task-reviewer · Sonnet<br/>spec y calidad"]
  n_gate{"¿Spec ✅ y calidad aprobada?"}
  n_rondas["6 · Rondas de arreglo<br/>máximo 5; luego decide ella"]
  n_rescate["7 · implementer nuevo · Sonnet<br/>rondas 4-5, un nivel más"]
  n_rerev["8 · re-reviewer · Haiku<br/>solo el diff del arreglo"]
  n_final["9 · code-reviewer final · Opus<br/>toda la rama, un arreglo"]
  n_finishing[["10 · finishing-a-development-branch · hereda<br/>integrar la rama<br/>skill"]]
  n_persona(["Persona<br/>solo en 4 casos y al final"])
  n_orq -- "sigue sus pasos" --> n_sdd
  n_orq -- "antes de empezar" --> n_worktrees
  n_orq -- "brief de la tarea" --> n_impl
  n_orq -- "solo si es irreversible o sin salida" --> n_persona
  n_impl -- "DONE: diff en un fichero" --> n_rev
  n_rev -- "dos veredictos" --> n_gate
  n_gate -- "Critical o Important" --> n_rondas
  n_gate -- "aprobada: siguiente tarea" --> n_impl
  n_gate -- "aprobada la última" --> n_final
  n_rondas -- "rondas 1-3: retoma el mismo" --> n_impl
  n_rondas -- "rondas 4-5" --> n_rescate
  n_rescate -- "diff del arreglo" --> n_rerev
  n_impl -- "arreglo de las rondas 1-3" --> n_rerev
  n_rerev -- "resuelto y era la última" --> n_final
  n_rerev -- "ADDRESSED o no" --> n_gate
  n_final -- "revisión limpia" --> n_finishing
  n_finishing -- "elige cómo integrar" --> n_persona
  classDef script fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A
  classDef claude fill:#EEEDFE,stroke:#534AB7,color:#26215C
  classDef persona fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
  classDef externo fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A,stroke-dasharray:4 3
  classDef diferencia fill:#FAEEDA,stroke:#854F0B,color:#412402
  class n_orq,n_sdd,n_worktrees,n_impl,n_rev,n_rondas,n_rescate,n_rerev,n_final,n_finishing claude
  class n_gate script
  class n_persona persona
```

## Vista de datos

```mermaid
flowchart TD
  n_sdd[["2 · subagent-driven-development · hereda<br/>skill"]]
  n_worktrees[["3 · using-git-worktrees · hereda<br/>espacio aislado<br/>skill"]]
  n_impl["4 · implementer · Haiku<br/>Sonnet si la tarea va en prosa"]
  n_rev["5 · task-reviewer · Sonnet<br/>spec y calidad"]
  n_rondas["6 · Rondas de arreglo<br/>máximo 5; luego decide ella"]
  n_rescate["7 · implementer nuevo · Sonnet<br/>rondas 4-5, un nivel más"]
  n_rerev["8 · re-reviewer · Haiku<br/>solo el diff del arreglo"]
  n_final["9 · code-reviewer final · Opus<br/>toda la rama, un arreglo"]
  n_finishing[["10 · finishing-a-development-branch · hereda<br/>integrar la rama<br/>skill"]]
  n_ledger[("progress.md<br/>ledger: rondas y decisiones")]
  n_informe[("task-N-report.md<br/>informe del implementer")]
  n_impl -- "DONE: diff en un fichero" --> n_rev
  n_rondas -- "rondas 1-3: retoma el mismo" --> n_impl
  n_rondas -- "rondas 4-5" --> n_rescate
  n_rescate -- "diff del arreglo" --> n_rerev
  n_impl -- "arreglo de las rondas 1-3" --> n_rerev
  n_rerev -- "resuelto y era la última" --> n_final
  n_final -- "revisión limpia" --> n_finishing
  n_impl -- "informe completo" --> n_informe
  n_rev --> n_informe
  n_rondas -- "cada ronda y cada Ruling" --> n_ledger
  n_final -- "aplazados y aparcados" --> n_ledger
  classDef script fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A
  classDef claude fill:#EEEDFE,stroke:#534AB7,color:#26215C
  classDef persona fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
  classDef externo fill:#F1EFE8,stroke:#5F5E5A,color:#2C2C2A,stroke-dasharray:4 3
  classDef diferencia fill:#FAEEDA,stroke:#854F0B,color:#412402
  class n_sdd,n_worktrees,n_impl,n_rev,n_rondas,n_rescate,n_rerev,n_final,n_finishing claude
  class n_ledger,n_informe script
```

## Diferencias entre diseño y ejecución

No consta: sin sesión no se puede comparar con la ejecución.

## Lo que no se puede saber sin ejecutar

- Qué modelo eligió de verdad la sesión principal para cada subagente: la skill da niveles (barato, medio, el más capaz), no nombres, y solo una sesión guardada lo muestra.
- Cuántas rondas de arreglo necesita cada tarea y cuántas acaban aparcadas en el cortacircuitos.
- Qué parte del gasto se va en revisar frente a implementar.

## De dónde sale cada caja

- **1 · Sesión principal** (explicito): SKILL.md:8-12, SKILL.md:408-409
- **2 · subagent-driven-development** (explicito): SKILL.md:1-4
- **3 · using-git-worktrees** (explicito): SKILL.md:126-129
- **4 · implementer** (explicito): SKILL.md:246-284, SKILL.md:208-214, implementer-prompt.md:52
- **5 · task-reviewer** (explicito): SKILL.md:308-352, SKILL.md:196-199, SKILL.md:210-211, task-reviewer-prompt.md:4
- **¿Spec ✅ y calidad aprobada?** (explicito): SKILL.md:310-314, SKILL.md:356-357
- **6 · Rondas de arreglo** (explicito): SKILL.md:354-429
- **7 · implementer nuevo** (explicito): SKILL.md:381-386, SKILL.md:201-202
- **8 · re-reviewer** (explicito): SKILL.md:396-403, SKILL.md:198-199, re-review-prompt.md:4-5
- **9 · code-reviewer final** (explicito): SKILL.md:445-469, SKILL.md:192-194, ../requesting-code-review/code-reviewer.md:1-5
- **10 · finishing-a-development-branch** (explicito): SKILL.md:487, SKILL.md:120
- **Persona** (explicito): SKILL.md:27-31, SKILL.md:468-469, SKILL.md:473-480
- **progress.md** (explicito): SKILL.md:131-152, SKILL.md:405-406
- **task-N-report.md** (explicito): SKILL.md:263-266, SKILL.md:325-327
