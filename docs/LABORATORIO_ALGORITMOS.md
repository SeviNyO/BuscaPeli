# Laboratorio de algoritmos

Abre `/graphs` desde la navegación secundaria. `/graphs/legacy` conserva el explorador anterior. El laboratorio no requiere instalar bibliotecas de visualización nuevas: reutiliza Sigma/graphology.

## Uso en exposición

1. En **Preparación**, elige «Demostración», «Usuario–usuario», ejecuta Kruskal restringido y observa `parent`, `rank`, las uniones y los rechazos. Cambia a «Original» para comparar. Los parámetros de demostración no cambian producción.
2. En **Recomendadores**, selecciona temática, género o comunidad y una película. «Demostración» usa únicamente datos sintéticos; «Real» busca películas existentes del catálogo. Pulsa **Ejecutar**. En temáticas puedes escoger una keyword útil de la película.
3. Selecciona una etapa, inspecciona los eventos y reproduce con **Inicio**, **Anterior**, **Reproducir/Pausar**, **Siguiente**, **Resultado** y velocidad. En comunidad, **Ver camino** resalta las conexiones del resultado cuando aparecen en el subgrafo visible.
4. **Modo exposición** amplía el laboratorio. Atajos fuera de controles de formulario: ←/→, espacio, R y Escape. En **Rendimiento** aparecen conteos actuales y complejidades; las mediciones instrumentadas no equivalen a latencias de producción.

## API (`/api/v1/lab`)

| Método | Ruta | Función |
| --- | --- | --- |
| GET | `/configuration` | Parámetros activos del motor y variante real |
| GET | `/statistics` | Conteos de base filtrada y CSV original, si está montado |
| GET | `/examples` | IDs de películas **sintéticas** |
| GET | `/graph?kind=user-movie&mode=demo&movie_id=1` | Muestra de uno de cuatro grafos; `kind`: `user-movie`, `user-user`, `movie-genre`, `movie-keyword` |
| POST | `/run` | Ejecuta el motor y devuelve grafo, eventos, resultado y tiempo |
| GET | `/runs/{run_id}` | Recupera una de las últimas ocho ejecuciones del proceso |
| GET | `/runs/{run_id}/events?offset=0&limit=100` | Página de eventos conservados (máximo 500 por página) |

`POST /run` exige token CSRF obtenido en `/api/v1/auth/csrf` (`X-XSRF-TOKEN` y cookie de sesión). Ejemplo:

```json
{"mode":"demo","recommendation_type":"community","seed_movie_id":1,"limit":2,"trace_level":"detailed"}
```

Valores permitidos: `mode=demo|real`, `recommendation_type=preparation|keyword|genre|community`, `limit=1..10`, `trace_level=summary|detailed|advanced`. Para temáticas se admite `keyword_id`; para precálculo de demostración, `variant=original|restricted`, `min_rating`, `min_common`, `min_internal`, `target`. En real se usan los parámetros activos y la comparación original está deshabilitada.

## Esquema e instrumentación

Cada evento es `{sequence, algorithm, stage, type, payload, state?}`. `sequence` indica el orden emitido por la función real, incluso si se omite un evento en nivel resumen o se alcanza el límite de captura. `payload` contiene los operandos y la decisión; `state` conserva instantáneas acotadas (cola, distancias, predecesores, padres/rangos UFDS). `null` en distancias significa ∞. `trace.total_operations`, `trace.captured_events` y `trace.partial` distinguen emisión y captura; los estados truncados incluyen campos `*_total` y `*_partial`. El límite es 2.500 eventos (5.000 en avanzado); no se almacenan trazas en las recomendaciones ordinarias.

Los algoritmos y recomendadores de producción en `backend/app/algorithms/`, `recommendations.py` y `keywords.py` no contienen trazas. Sus versiones instrumentadas, los eventos y las ejecuciones educativas viven en `backend/app/lab/`. Las pruebas comparan los resultados de ambos recorridos para detectar diferencias. El precálculo real se repite en una instancia temporal y se comprueba contra las comunidades activas antes de devolverlo; no reemplaza las comunidades de producción. La muestra del grafo restringe únicamente el dibujo, no el recorrido.

## Límites actuales

- En real se capturan solo los primeros eventos hasta el límite; `partial` avisa cuando sucede. El panel no ofrece paginación de eventos *no capturados*. El estado interno real también se recorta a 40 entradas por estructura.
- La selección de vértices/aristas muestra solo la adyacencia **visible**, no toda la adyacencia global; el grafo de usuario–usuario real es una muestra recalculada de ocho usuarios, mientras que sus totales proceden del motor precalculado.
- El modo comunitario V2 usa peers completos en Bellman-Ford y **no** aplica filtro de género; no se presenta la variante adaptativa experimental como activa.
- Los CSV originales son opcionales en despliegue; si no están montados solo se muestran los conteos de la base filtrada.
- Las comparaciones históricas de auditoría no se presentan como mediciones nuevas.
