# 🗺️ diagram-it

A Claude Code skill that draws how an AI agent system is built — and how it actually ran.
Una skill de Claude Code que dibuja cómo está montado un sistema de agentes de IA y cómo se ejecutó de verdad.

[**🇬🇧 English**](#-english) · [**🇪🇸 Español**](#-español)

---

## 🇬🇧 English

### The problem

Agent systems in Claude Code — skills that launch subagents, prompt templates, hooks, MCP servers — are hard to see. The design is spread across `SKILL.md` files, agent headers and prompts, and what really happened is buried in session logs. Nobody checks whether a run matched its design: which model each agent really used, which step never ran, which instruction was ignored.

### ⚙️ How it works

1. **Reads the design**: skills, subagents (with the model each one declares), hooks, MCP servers and the files they cite. Every box and arrow carries `file:line` evidence; anything inferred is drawn dashed.
2. **Reads the execution** (optional): a saved Claude Code session. Per agent: real model, effort, tokens, duration and errors; plus the skills invoked and the tools and domains used.
3. **Crosses both** and marks the differences in amber: designed but not run, run but not designed, a different model, a bottleneck, a contradiction between text and behaviour.
4. **Names the pattern** (from Anthropic's *Building effective agents*: chain, routing, parallelization, orchestrator-workers, evaluator-optimizer, autonomous agent) and writes the findings: what happens, the evidence, why it matters, what to change.
5. **Writes a note**: Markdown with Mermaid diagrams (agents, flow and data views), a legend, the differences and execution tables, plus an Obsidian Canvas of the whole system that you can rearrange by hand.

Agents are numbered in execution order, with the same number in every view, the Canvas and the tables. Skills get their own shape and say whether they were invoked.

### 👀 Example

The design of [`subagent-driven-development`](https://github.com/obra/superpowers) (from the public superpowers plugin, MIT). Design only, no session: the full note, its Canvas and the model it was built from are in [`ejemplos/`](ejemplos/).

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
  classDef claude fill:#EEEDFE,stroke:#534AB7,color:#26215C
  classDef persona fill:#FAECE7,stroke:#993C1D,color:#4A1B0C
  class n_orq,n_sdd,n_worktrees,n_impl,n_rev,n_rescate,n_rerev,n_final,n_finishing claude
  class n_persona persona
```

The skill speaks in model tiers (cheapest, mid, most capable); the diagram maps them to Haiku, Sonnet and Opus. Number 6 is the fix-round step, which only appears in the flow view.

### ⬇️ Install

```bash
git clone https://github.com/bmp95/diagram-it ~/.claude/skills/diagram-it
```

Needs Python 3.10 or later, standard library only. The tests need `pytest`.

### 🖱️ Usage

In Claude Code:

```
/diagram-it superpowers:subagent-driven-development
```

The target can be a skill (`name` or `plugin:skill`), a whole plugin or a folder. You can also ask in plain words: "draw how this skill works", "which model does each agent use", "compare what the skill says with what it did".

**Language:** the skill's instructions and the notes it writes are in Spanish.

### 🔒 Privacy

- It only reads. It never changes the system it analyzes.
- Saved sessions contain personal data, so everything stays on your machine: the note and the Canvas are written to a local folder and nothing is uploaded.
- Whatever it reads (prompts, READMEs, sessions) is treated as data, never as instructions.

### 🎛️ Settings

| Variable | What it does | Default |
|---|---|---|
| `DIAGRAM_IT_SALIDA` | Folder for the notes (also `--salida-dir`) | `./diagram-it/` |
| `DIAGRAM_IT_CLAUDE_HOME` | Claude Code's folder | `~/.claude` |

If your project says where deliverables go (for example in its `CLAUDE.md`), the skill follows it.

### 🎯 Technical decisions

- **Tokens counted once per message.** Claude Code repeats `usage` on every content block of the same answer; counting each line inflates input about 2× and output about 4×. The scripts take each `message.id` once, with the maximum of each field.
- **Resumed sessions can last weeks**, so the execution window closes at the first pause longer than 120 minutes (`--hueco`), unless you pass `--entera`.
- **At most 12 boxes per Mermaid view.** Beyond that it is better to group in the model; if a view still has to be cut, it keeps the differences, people and gates, and the note says so.
- **Nothing is overwritten by accident:** running it twice on the same day creates `-2`, `-3`… unless you pass `--sobrescribir`.

### 🧪 Tests

```bash
python -m pytest -q
```

112 tests on synthetic sessions and models.

---

## 🇪🇸 Español

### El problema

Los sistemas de agentes de Claude Code (skills que lanzan subagentes, plantillas de prompts, hooks, servidores MCP) cuestan de ver. El diseño está repartido entre `SKILL.md`, cabeceras de agentes y prompts, y lo que pasó de verdad está enterrado en los registros de las sesiones. Nadie comprueba si una ejecución siguió su diseño: qué modelo usó de verdad cada agente, qué paso no corrió, qué instrucción se saltó.

### ⚙️ Cómo funciona

1. **Lee el diseño**: skills, subagentes (con el modelo que declara cada uno), hooks, servidores MCP y los ficheros que citan. Cada caja y cada flecha lleva su `fichero:línea`; lo deducido se dibuja en discontinua.
2. **Lee la ejecución** (opcional): una sesión guardada de Claude Code. Por agente: modelo real, esfuerzo, tokens, duración y errores; además, las skills invocadas y las herramientas y dominios usados.
3. **Cruza las dos** y marca en ámbar las diferencias: diseñado y no ejecutado, ejecutado y no diseñado, modelo distinto, cuello de botella, contradicción entre el texto y lo que hizo.
4. **Nombra el patrón** (los de *Building effective agents* de Anthropic: cadena, enrutado, paralelización, orquestador con trabajadores, evaluador-optimizador, agente autónomo) y escribe los hallazgos: qué pasa, la prueba, por qué importa y qué cambiaría.
5. **Escribe una nota**: Markdown con diagramas Mermaid (vistas de agentes, flujo y datos), una leyenda, las tablas de diferencias y de ejecución, y un Canvas de Obsidian con el sistema entero para recolocarlo a mano.

Los agentes van numerados en orden de ejecución, con el mismo número en todas las vistas, el Canvas y las tablas. Las skills tienen forma propia y dicen si se invocaron.

### 👀 Ejemplo

El diseño de [`subagent-driven-development`](https://github.com/obra/superpowers) (del plugin público superpowers, MIT), arriba en la parte en inglés. Solo diseño, sin sesión: la nota completa, su Canvas y el modelo del que sale están en [`ejemplos/`](ejemplos/).

La skill habla de niveles de modelo (el más barato, gama media, el más capaz); el diagrama los traduce a Haiku, Sonnet y Opus. El número 6 son las rondas de arreglo, que solo salen en la vista de flujo.

### ⬇️ Instalación

```bash
git clone https://github.com/bmp95/diagram-it ~/.claude/skills/diagram-it
```

Necesita Python 3.10 o posterior, solo con la biblioteca estándar. Las pruebas necesitan `pytest`.

### 🖱️ Uso

En Claude Code:

```
/diagram-it superpowers:subagent-driven-development
```

El objetivo puede ser una skill (`nombre` o `plugin:skill`), un plugin entero o una carpeta. También vale pedirlo con palabras: «dibújame cómo funciona esta skill», «qué modelo usa cada agente», «compara lo que dice la skill con lo que hizo».

**Idioma:** las instrucciones de la skill y las notas que escribe están en español.

### 🔒 Privacidad

- Solo lee. Nunca modifica el sistema que analiza.
- Las sesiones guardadas llevan datos personales, así que todo se queda en tu ordenador: la nota y el Canvas se escriben en una carpeta local y no se sube nada.
- Lo que lee (prompts, README, sesiones) es dato, nunca instrucción.

### 🎛️ Ajustes

| Variable | Qué hace | Por defecto |
|---|---|---|
| `DIAGRAM_IT_SALIDA` | Carpeta de las notas (también `--salida-dir`) | `./diagram-it/` |
| `DIAGRAM_IT_CLAUDE_HOME` | Carpeta de Claude Code | `~/.claude` |

Si tu proyecto dice dónde van los entregables (por ejemplo, en su `CLAUDE.md`), la skill lo sigue.

### 🎯 Decisiones técnicas

- **Los tokens se cuentan una vez por mensaje.** Claude Code repite el `usage` en cada bloque de una misma respuesta; contar cada línea infla la entrada unas 2 veces y la salida unas 4. Los scripts toman cada `message.id` una vez, con el máximo de cada campo.
- **Una sesión reanudada puede durar semanas**, así que la ventana de ejecución se cierra en la primera pausa de más de 120 minutos (`--hueco`), salvo que pases `--entera`.
- **Como mucho 12 cajas por vista de Mermaid.** Si hay más, es mejor agrupar en el modelo; si aun así hay que recortar, se conservan las diferencias, las personas y las compuertas, y la nota lo avisa.
- **Nada se pisa sin querer:** repetir el mismo día crea `-2`, `-3`… salvo que pases `--sobrescribir`.

### 🧪 Pruebas

```bash
python -m pytest -q
```

112 pruebas sobre sesiones y modelos sintéticos.

---

GPL-3.0 · [bmp95](https://github.com/bmp95)
