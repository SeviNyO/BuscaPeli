# BuscaPeli

BuscaPeli recomienda películas de MovieLens Small con dos grafos bipartitos: usuario–película y película–género. La interfaz permite buscar títulos, consultar metadatos de TMDB, calificar películas, gestionar listas y obtener recomendaciones explicables.

## Arquitectura

| Capa | Tecnología | Responsabilidad |
| --- | --- | --- |
| Interfaz | Vue 3, Vite | Pantallas, navegación y cliente REST. |
| Servidor web | Nginx | Entrega Vue y proxy de `/api/` hacia la API. |
| API | Python 3.12, FastAPI | Sesión/CSRF, importación, acceso a datos y recomendaciones. |
| Persistencia | PostgreSQL 16, Psycopg 3 | MovieLens, cuentas y datos propios de cada cuenta. |
| Metadatos | TMDB API opcional | Póster, sinopsis, fecha y reparto. |

Docker Compose ejecuta `frontend`, `backend` y `db`; PostgreSQL y la API no publican puertos al exterior. En la VM, Nginx sirve HTTPS y proxy a `127.0.0.1:8088`.

## Datos MovieLens

Al primer inicio se importan los CSV originales de `csv/`: las 1.500 películas más populares, ratings de usuarios con al menos cinco calificaciones de ese grupo y sus tags. `links.csv` aporta `tmdbId`. La importación se omite cuando `movies` ya contiene datos. Ratings y etiquetas MovieLens permanecen separados de las cuentas y sus listas.

## Recomendaciones

- **Para ti** (`GET /api/v1/recommendations/me`): usa hasta cinco películas que la cuenta calificó con 4 o más como semillas; ejecuta la recomendación colaborativa para cada una, fusiona por menor costo, excluye todas las películas ya calificadas y ordena. Si no hay ratings suficientes, ofrece populares.
- **Colaborativa** (`GET /api/v1/recommendations/movies/{id}`): BFS de profundidad 1 obtiene los fans directos; Kruskal y UFDS precalculan comunidades con similitud interna mínima; se elige la comunidad dominante por respaldo de ratings; un segundo BFS restringido a sus fans descubre candidatas; se intersectan con las candidatas del grafo película–género y se exige un mínimo adaptativo de géneros compartidos; Bellman-Ford calcula afinidad `5.5 − rating` sobre un subgrafo con la comunidad y las candidatas; Merge Sort ordena por costo, votos y título; el voraz retorna top-N.
- **Por género** (`GET /api/v1/recommendations/movies/{id}/by-genre`): BFS explora película–género, Merge Sort prioriza géneros compartidos y rating promedio, y el voraz selecciona top-N.
- **Tus géneros** (`GET /api/v1/recommendations/me/by-genre?genre=`): combina los géneros de todas las películas que la cuenta calificó con 4 o más, permite filtrar por un género y excluye las ya calificadas.

La restricción de similitud interna evita el encadenamiento de Kruskal: para unir dos comunidades, **todos** los pares entre ellas deben compartir al menos `MIN_INTERNAL_COMMON` películas gustadas. Con el dataset actual y el valor 3, el precálculo produce ~140 comunidades y la mayor agrupa ~29 % de los usuarios, frente a una comunidad única con ~97 % en el esquema anterior. Si la restricción impide llegar a `TARGET_COMMUNITIES`, se conservan todas las comunidades obtenidas; no se fuerzan uniones.

## Laboratorio de algoritmos

La ruta `/graphs` ofrece un laboratorio interactivo con ejemplos sintéticos y ejecuciones reales instrumentadas de los algoritmos existentes. Consulta [instrucciones, API, trazas y límites](docs/LABORATORIO_ALGORITMOS.md).

La antigua vista de grafos sigue disponible en `/graphs/legacy`. Usa Sigma.js y Graphology en Vue para explorar nodos del CSV y cuentas registradas; sus endpoints existentes `/api/v1/graphs/*` permanecen disponibles.

El panorama usuario–película dibuja todas las conexiones de calificación alta de cuentas registradas (≥ 4) y solo una pequeña muestra de aristas del CSV para conservar la legibilidad. El selector «Solo nodos conectados / Todos los nodos» permite ver únicamente los de la muestra o navegar todos los nodos ampliando y desplazando el lienzo. La búsqueda permite filtrar por categoría y localizar cualquier nodo. Al seleccionar una cuenta se pueden explorar las coincidencias o elegir una recomendación para ver el camino mínimo calculado; las comunidades se calculan con ratings del CSV, no con otras cuentas registradas.

Los algoritmos de producción están en `backend/app/algorithms/`, sin trazas y separados de FastAPI y PostgreSQL. El laboratorio y sus versiones instrumentadas están en `backend/app/lab/`. Se adaptaron a la estructura de listas de adyacencia de los notebooks del curso. Tags se persisten, pero no participan del recomendador.

## Ejecución local

Requisitos: Docker Engine y Docker Compose. Copia `.env.example` a `.env`, cambia `POSTGRES_PASSWORD` y `SESSION_SECRET`; `TMDB_API_KEY` es opcional. Los parámetros del recomendador son configurables: `MIN_COMMON_MOVIES=2`, `MIN_INTERNAL_COMMON=3`, `MIN_SHARED_GENRES=2` y `TARGET_COMMUNITIES=20`.

```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
```

Interfaz: <http://localhost:8088>. Salud de API: <http://localhost:8088/api/v1/health>. Para apagar, `docker compose down`; evita `-v` si quieres conservar PostgreSQL. FastAPI/Swagger: <http://localhost:8088/docs>.

Pruebas de algoritmos: desde la raíz, `PYTHONPATH=backend python -m unittest discover -s backend/tests -v`.

## Atribuciones y fuentes de datos

- **MovieLens Small (2018)** — GroupLens Research, University of Minnesota. Los datos se filtran y adaptan con fines académicos y no comerciales. BuscaPeli es un proyecto independiente que no cuenta con el aval de GroupLens Research ni de la Universidad de Minnesota. [Conjunto de datos](https://grouplens.org/datasets/movielens/) · [Licencia de uso](https://files.grouplens.org/datasets/movielens/ml-latest-small-README.html) · [Publicación original](https://doi.org/10.1145/2827872).
- **The Movie Database (TMDB)** — pósteres, sinopsis, reparto e información cinematográfica complementaria. *This product uses the TMDB API but is not endorsed or certified by TMDB.* [themoviedb.org](https://www.themoviedb.org).
- **Proyecto académico** — BuscaPeli se desarrolla para el curso de Complejidad Algorítmica de la Universidad Peruana de Ciencias Aplicadas (UPC), periodo 2026-20. Uso académico, no comercial.

Las mismas atribuciones se muestran al pie de la interfaz.

## Despliegue en la VM

El repositorio está configurado para `https://buscapeli.duckdns.org/`. La VM `/home/ubuntu/BuscaPeli` comprueba `origin/main` cada cinco minutos con `buscapeli-deploy.timer`; tras un push, `deploy/vm-redeploy.sh` hace fast-forward, reconstruye Compose y verifica `/api/v1/health` antes de marcar la revisión desplegada. `deploy/setup-vm.sh` configura Docker y Nginx; `deploy/enable-https.sh` gestiona TLS con Let's Encrypt.

El `.env` privado de la VM debe conservar `POSTGRES_PASSWORD`, definir un `SESSION_SECRET` propio y usar `HTTP_BIND=127.0.0.1`, `HTTP_PORT=8088` y `COOKIE_SECURE=true`. Si `SESSION_SECRET` no está definido, el backend deriva una clave estable de las credenciales privadas de PostgreSQL. No publiques el `.env` ni secretos en Git.

Operación:

```bash
sudo systemctl status buscapeli-deploy.timer
sudo systemctl start buscapeli-deploy.service
journalctl -u buscapeli-deploy.service -n 80 --no-pager
docker compose ps
```

MovieLens pertenece a GroupLens. Los metadatos TMDB no intervienen en los algoritmos; BuscaPeli no está avalada por TMDB.
