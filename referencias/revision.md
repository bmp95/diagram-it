# Lista de revisión

## El patrón (vocabulario de Anthropic, «Building effective agents»)

| Patrón | Se reconoce porque |
|---|---|
| Cadena | Pasos en orden fijo, cada uno con la salida del anterior. Suele llevar compuertas entre pasos |
| Enrutado | Una decisión al principio manda cada caso por un camino distinto |
| Paralelización | Varias piezas a la vez sobre lo mismo, para repartir el trabajo o para votar |
| Orquestador con trabajadores | Uno reparte en el momento, lanza subagentes y junta lo que devuelven |
| Evaluador-optimizador | Uno produce, otro critica, y se repite hasta que pasa |
| Agente autónomo | Sin pasos fijos: decide herramientas en bucle hasta acabar |

Un sistema puede mezclar varios. Nombra el principal y di dónde aparece el otro.

## Qué revisar

1. **Parada humana antes de lo irreversible** (enviar, publicar, pagar, borrar): si está escrita y si la traza la respeta (preguntas al usuario).
2. **Contradicciones** entre ficheros, o entre lo escrito y lo ejecutado.
3. **Paralelo posible:** pasos en cadena que no dependen uno de otro.
4. **Herramientas de más:** subagentes con `tools` que no usan en la traza.
5. **Sin verificación:** nadie comprueba el resultado antes de darlo por bueno.
6. **Dónde se va el coste o el tiempo:** el agente con más tokens o más minutos y los cuellos de botella.
7. **Modelo:** uno caro donde bastaría uno barato (trabajo mecánico en Opus), o al revés (juicio difícil en Haiku).
8. **Diseñado y no ejecutado:** decide si es un fallo o si falta poner la condición en el diseño.

## Formato de cada hallazgo

**Qué pasa.** Una frase.
**Prueba.** `fichero:línea` y, si es una diferencia, también la de la ejecución.
**Por qué importa.** Coste, riesgo o calidad, en una frase.
**Qué cambiaría.** Una propuesta concreta. `/diagram-it` no la aplica.

Ejemplo:

**Qué pasa.** El arreglo que sigue a la revisión final no tiene nivel de modelo.
**Prueba.** `SKILL.md:458-461` frente a la regla general de `SKILL.md:204-206`.
**Por qué importa.** Sin nivel, el subagente hereda el modelo de la sesión, normalmente el más caro.
**Qué cambiaría.** Una línea en «Final Review» con el nivel del arreglo final.
