# Dónde vive cada pieza en Claude Code

Comprobado el 11/11/2026 con Claude Code en Windows.

## Configuración

| Pieza | Dónde |
|---|---|
| Skills de un proyecto | `<proyecto>/.claude/skills/<nombre>/SKILL.md` |
| Skills del usuario | `~/.claude/skills/<nombre>/SKILL.md` |
| Subagentes | `<proyecto>/.claude/agents/*.md` y `~/.claude/agents/*.md`. Cabecera: `name`, `description`, `model` (`sonnet`, `opus`, `haiku`; sin él, hereda) y `tools` |
| Hooks | `settings.json` y `settings.local.json`, clave `hooks`: evento → `[{matcher, hooks: [{type, command, args}]}]` |
| MCP | `<proyecto>/.mcp.json` (`mcpServers`) y `plugin.json` |
| Memoria | `CLAUDE.md`; para otras IA, `AGENTS.md`, `GEMINI.md`, `CODEX.md`… |
| Plugins | `~/.claude/plugins/cache/<mercado>/<plugin>/<versión>/`, con `.claude-plugin/plugin.json`, `skills/`, `agents/` y `hooks/hooks.json` |
| Skills de claude.ai (`anthropic-skills:…`) | No están en disco: solo se ven por sus menciones y en las sesiones |

## Sesiones

- **Carpeta:** `~/.claude/projects/<proyecto codificado>/`. El nombre sale de la ruta cambiando por `-` todo lo que no sea letra, número o guion: `C:\Users\ana\proyectos\mi-app` → `C--Users-ana-proyectos-mi-app`.
- **Una sesión:** `<id>.jsonl`, con un registro JSON por línea. Una sesión reanudada puede durar semanas, así que usa la ventana `--desde`/`--hasta`.
- **Subagentes:**
  - `<id>/subagents/agent-<agentId>.jsonl`;
  - `agent-<agentId>.meta.json`, con `agentType`, `description`, `toolUseId` (la llamada que lo lanzó) y `spawnDepth`.

### Campos que se usan

| Registro | Campo | Qué da |
|---|---|---|
| `assistant` | `message.model` | El modelo real. `<synthetic>` no es un modelo y se ignora |
| `assistant` | `effort` | El esfuerzo (`high`, `low`…) |
| `assistant` | `message.usage` | `input_tokens`, `output_tokens`, `cache_read_input_tokens` y `cache_creation_input_tokens` |
| `assistant` | `message.content[]` de tipo `tool_use` | `name` e `input`. En `Agent`/`Task`: `subagent_type`, `description`, `prompt` y `run_in_background`. En `Skill`: `skill` y `args` |
| `user` | `message.content[]` de tipo `tool_result` | `tool_use_id` e `is_error` |
| `user` | `message.content` (texto) | Un comando escrito a mano llega como `<command-name>/mi-skill</command-name>` |
| todos | `timestamp` | Hora ISO en UTC, terminada en `Z` |
| `cost-state` | `totalCostUSD` y `modelUsage` | El coste; queda para la fase 3 |

Ojo: con `run_in_background`, el `tool_result` llega en segundos. La duración real del subagente sale de su propio fichero.

Ojo también: Claude Code escribe una línea `assistant` por cada bloque de una misma respuesta, con el mismo `message.id` y el mismo `usage`. El consumo se cuenta una vez por `message.id`; `extraer_ejecucion.py` ya lo hace.

`accesos` no cuenta las herramientas que solo escriben (Write, Edit, MultiEdit, NotebookEdit, TodoWrite): una URL escrita en un fichero no es un acceso.
