<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import GraphCanvas from '../components/GraphCanvas.vue'
import { searchMovies } from '../api/movies'
import { getMovie } from '../api/movies'
import { labConfiguration, labExamples, labGraph, labRun, labStatistics } from '../api/lab'
import '../assets/styles/views.css'

const area = ref('recommendations'), mode = ref('demo'), recommendation = ref('keyword')
const route = useRoute()
const graphType = ref('user-movie'), variant = ref('restricted'), level = ref('detailed')
const limit = ref(3), minRating = ref(4), minCommon = ref(2), minInternal = ref(3), target = ref(1)
const movieId = ref(null), keywordId = ref(null), search = ref(''), suggestions = ref([])
const examples = ref([]), config = ref(null), statistics = ref(null)
const graph = ref(null), run = ref(null), step = ref(0), selectedNode = ref(null), selectedEdge = ref(null)
const selectedPath = ref([])
const playing = ref(false), speed = ref(1), exposing = ref(false), busy = ref(false), error = ref('')
const stageNames = {
  community_precomputation:'Kruskal + UFDS', keyword_filter:'Filtrar temáticas',
  keyword_bfs:'BFS temático', keyword_intersection:'Coincidencias',
  keyword_sort:'Merge Sort', keyword_top:'Greedy Top-N',
  genre_bfs:'BFS por géneros', genre_intersection:'Coincidencias',
  genre_sort:'Merge Sort', genre_top:'Greedy Top-N',
  direct_fans:'Fans directos · BFS', community_selection:'Comunidad dominante',
  restricted_bfs:'BFS restringido', candidate_filter:'Candidatas',
  affinity:'Bellman-Ford', votes:'Votos', community_sort:'Merge Sort', community_top:'Greedy Top-N',
}
const complexities = [
  ['UFDS','O(α(U)) por operación','O(U)'],
  ['Kruskal clásico','O(U + S log S + S α(U))','O(U + S)'],
  ['Kruskal restringido','O(U + S log S + S·U²), cota conservadora','O(U + S)'],
  ['BFS','O(V + E)','O(V)'],
  ['Bellman-Ford','O(V·E)','O(V)'],
  ['Merge Sort','O(C log C)','O(C)'],
  ['Greedy Top-N','O(min(N,C))','O(min(N,C))'],
]
const events = computed(() => {
  const all = run.value?.trace.events || []
  if (level.value !== 'summary') return all
  return all.filter(event => ['initialize','finish','end_pass','select_community','filter_candidates',
    'build_subgraph','ranked','reach_limit','union','similarity_rejected','early_stop'].includes(event.type))
})
const event = computed(() => events.value[step.value])
const state = computed(() => {
  for (let index = step.value; index >= 0; index--) if (events.value[index]?.state) return events.value[index].state
  return {}
})
const stages = computed(() => events.value.reduce((list, item, index) => {
  if (!list.some(entry => entry.name === item.stage)) list.push({ name: item.stage, index })
  return list
}, []))
const activeEdge = computed(() => {
  const payload = event.value?.payload
  if (!payload?.from || !payload?.to) return null
  const id = value => Array.isArray(value) ? `${value[0] === 'user' ? 'dataset-user' : value[0]}:${value[1]}` : String(value)
  return { source: id(payload.from), target: id(payload.to) }
})
const currentMovie = computed(() => examples.value.find(movie => movie.movie_id === movieId.value)?.title ||
  suggestions.value.find(movie => movie.movie_id === movieId.value)?.title || run.value?.result?.movie?.title || '')
const topics = ref([])
let timer, debounce, graphRequest = 0, searchRequest = 0

function stop() { clearInterval(timer); playing.value = false }
function move(amount) { step.value = Math.max(0, Math.min(events.value.length - 1, step.value + amount)); if (step.value === events.value.length - 1) stop() }
function play() {
  if (playing.value) return stop()
  if (step.value >= events.value.length - 1) step.value = 0
  if (!events.value.length) return
  playing.value = true
  timer = setInterval(() => move(1), 800 / speed.value)
}
watch(speed, () => { if (playing.value) { stop(); play() } })
watch([mode, recommendation, movieId, variant, minRating, minCommon, minInternal, target, limit], () => {
  stop(); run.value = null; step.value = 0; selectedNode.value = null; selectedEdge.value = null; selectedPath.value = []
})
watch([mode, movieId, recommendation], async () => {
  keywordId.value = null
  topics.value = []
  if (recommendation.value !== 'keyword' || !movieId.value) return
  try {
    const data = await labGraph('movie-keyword', mode.value, movieId.value)
    topics.value = data.topics || []
  } catch { /* El endpoint de ejecución ofrecerá un error visible. */ }
})
watch(keywordId, () => { stop(); run.value = null; step.value = 0 })
watch([mode, graphType, movieId], async () => {
  const current = ++graphRequest
  try {
    const response = await labGraph(graphType.value, mode.value, movieId.value)
    if (current === graphRequest) graph.value = response
  } catch { if (current === graphRequest) graph.value = null }
}, { immediate: true })
watch(search, value => {
  clearTimeout(debounce)
  const current = ++searchRequest
  if (mode.value !== 'real' || value.trim().length < 2) { suggestions.value = []; return }
  debounce = setTimeout(async () => {
    try {
      const response = await searchMovies({ search: value.trim(), pageSize: 8 })
      if (current === searchRequest) suggestions.value = response.items
    } catch { if (current === searchRequest) suggestions.value = [] }
  }, 300)
})
watch(mode, () => { movieId.value = null; search.value = '' })
watch(area, value => { stop(); if (value === 'performance') labStatistics().then(result => statistics.value = result).catch(() => {}) })
async function execute() {
  stop(); busy.value = true; error.value = ''; run.value = null; step.value = 0
  selectedPath.value = []
  try {
    const response = await labRun({
      mode: mode.value, recommendation_type: area.value === 'preparation' ? 'preparation' : recommendation.value,
      seed_movie_id: movieId.value, keyword_id: keywordId.value, limit: Number(limit.value), trace_level: level.value,
      variant: variant.value, min_rating: Number(minRating.value), min_common: Number(minCommon.value),
      min_internal: Number(minInternal.value), target: Number(target.value),
    })
    run.value = response
    if (area.value !== 'preparation' || graphType.value === 'user-user') graph.value = response.graph
    if (recommendation.value === 'keyword') topics.value = response.result?.topics || []
  } catch (cause) { error.value = cause.message }
  finally { busy.value = false }
}
function selectMovie(movie) { movieId.value = movie.movie_id; search.value = movie.title; suggestions.value = [] }
function onNode(node) { selectedNode.value = node; selectedEdge.value = null }
function onEdge(edge) { selectedEdge.value = edge; selectedNode.value = null }
function showPath(path) {
  const id = node => `${node[0] === 'user' ? 'dataset-user' : node[0]}:${node[1]}`
  selectedPath.value = (path || []).slice(1).map((node, index) => [id(path[index]), id(node)])
}
function adjacency(node) {
  return (graph.value?.edges || []).filter(edge => edge.source === node.id || edge.target === node.id)
    .map(edge => ({ id: edge.source === node.id ? edge.target : edge.source, weight: edge.weight,
      rating: edge.rating }))
}
function keyboard(e) {
  if (['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName) || e.target.isContentEditable) return
  if (e.key === 'Escape') { exposing.value = false; document.exitFullscreen?.().catch(() => {}); return }
  if (!exposing.value) return
  if (e.key === 'ArrowRight') { e.preventDefault(); move(1) }
  if (e.key === 'ArrowLeft') { e.preventDefault(); move(-1) }
  if (e.key === ' ') { e.preventDefault(); play() }
  if (e.key.toLowerCase() === 'r') { e.preventDefault(); stop(); step.value = 0 }
}
function presentation() {
  exposing.value = !exposing.value
  if (exposing.value) document.querySelector('.lab-page')?.requestFullscreen?.().catch(() => {})
  else if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {})
}
onMounted(async () => {
  document.addEventListener('keydown', keyboard)
  if (/^\d+$/.test(String(route.query.movie || ''))) {
    mode.value = 'real'
    await nextTick()
    movieId.value = Number(route.query.movie)
    if (['keyword','genre','community'].includes(route.query.mode)) recommendation.value = route.query.mode
    try { search.value = (await getMovie(movieId.value)).title }
    catch { /* El endpoint de ejecución validará el ID. */ }
  }
  try { [examples.value, config.value] = await Promise.all([labExamples(), labConfiguration()]) }
  catch { error.value = 'No se pudo conectar con el laboratorio del servidor.' }
})
onBeforeUnmount(() => { stop(); clearTimeout(debounce); document.removeEventListener('keydown', keyboard) })
</script>

<template>
  <div class="lab-page" :class="{presentation:exposing}">
    <header class="lab-heading"><div><span class="eyebrow">BUSCAPELI · COMPLEJIDAD ALGORÍTMICA</span><h1>Laboratorio de algoritmos</h1><p>Ejecuta las implementaciones reales, examina sus estados y reproduce cada decisión.</p></div><div class="heading-actions"><button class="btn-secondary" @click="presentation">{{exposing?'Salir de exposición':'Modo exposición'}}</button><RouterLink class="btn-secondary" to="/graphs/legacy">Vista de grafos anterior</RouterLink><RouterLink class="btn-secondary" to="/app/home">Volver a BuscaPeli</RouterLink></div></header>
    <nav class="lab-tabs" aria-label="Espacios del laboratorio">
      <button v-for="item in [{id:'preparation',title:'Preparación del motor'},{id:'recommendations',title:'Recomendadores'},{id:'performance',title:'Rendimiento y complejidad'}]" :key="item.id" :aria-current="area===item.id?'page':undefined" :class="{active:area===item.id}" @click="area=item.id">{{item.title}}</button>
    </nav>
    <section class="lab-controls panel">
      <label>Origen de datos<select v-model="mode"><option value="demo">Demostración · datos sintéticos</option><option value="real">Real · MovieLens</option></select></label>
      <label v-if="area==='recommendations'">Modalidad<select v-model="recommendation"><option value="keyword">Temáticas</option><option value="genre">Géneros</option><option value="community">Comunidad</option></select></label>
      <label v-if="area==='preparation'">Grafo<select v-model="graphType"><option value="user-movie">Usuario–película</option><option value="user-user">Usuario–usuario</option><option value="movie-genre">Película–género</option><option value="movie-keyword">Película–temática</option></select></label>
      <label v-if="area==='recommendations' && mode==='demo'">Película<select v-model.number="movieId"><option :value="null">Ejemplo predeterminado</option><option v-for="movie in examples" :key="movie.movie_id" :value="movie.movie_id">{{movie.title}}</option></select></label>
      <label v-if="area==='recommendations' && recommendation==='keyword' && topics.length">Temática<select v-model.number="keywordId"><option :value="null">Todas las útiles</option><option v-for="topic in topics" :key="topic.id" :value="topic.id">{{topic.name}}</option></select></label>
      <div v-if="area==='recommendations' && mode==='real'" class="movie-picker"><label>Película del catálogo<input v-model="search" placeholder="Buscar por título…" autocomplete="off" /></label><div v-if="suggestions.length" class="picker-results"><button v-for="movie in suggestions" :key="movie.movie_id" @click="selectMovie(movie)">{{movie.title}}</button></div><small v-if="movieId">Seleccionada: {{currentMovie || `ID ${movieId}`}}</small></div>
      <label v-if="area!=='performance'">Nivel<select v-model="level"><option value="summary">Resumen</option><option value="detailed">Detallado</option><option value="advanced">Avanzado</option></select></label>
      <label v-if="area==='recommendations'">Top-N<input v-model.number="limit" type="number" min="1" max="10" /></label>
      <template v-if="area==='preparation' && mode==='demo'">
        <label>Kruskal<select v-model="variant"><option value="restricted">Restringido</option><option value="original">Original</option></select></label>
        <label>Rating mínimo<input v-model.number="minRating" type="number" min=".5" max="5" step=".5" /></label>
        <label>Coincidencias para arista<input v-model.number="minCommon" type="number" min="1" max="10" /></label>
        <label>Mínimo interno<input v-model.number="minInternal" type="number" min="1" max="20" /></label>
        <label>Comunidades objetivo<input v-model.number="target" type="number" min="1" max="4" /></label>
      </template>
      <button v-if="area!=='performance'" class="btn-primary" :disabled="busy || mode==='real' && area==='recommendations' && !movieId" @click="execute">{{busy?'Ejecutando…':area==='preparation'?'Ejecutar Kruskal + UFDS':'Ejecutar recomendador'}}</button>
    </section>
    <p class="source-notice" role="status">{{mode==='demo'?'DATOS SINTÉTICOS · No corresponden al catálogo real.':'DATOS REALES · MovieLens y temas TMDB locales.'}} <span v-if="mode==='real'&&area==='preparation'">El precálculo real se ejecuta aisladamente solo al pulsar Ejecutar; las comunidades de producción no se reemplazan.</span></p>
    <p v-if="error" class="empty-panel" role="alert">{{error}} <button class="btn-secondary" @click="execute">Reintentar</button></p>
    <template v-if="area==='performance'">
      <div v-if="statistics?.raw_csv" class="metrics"><article v-for="(value,name) in statistics.raw_csv" :key="name" class="panel"><small>CSV original · {{name}}</small><strong>{{value}}</strong></article></div>
      <div v-if="statistics" class="metrics"><article v-for="(value,name) in statistics.filtered" :key="name" class="panel"><small>{{name}}</small><strong>{{value}}</strong></article><article class="panel"><small>Comunidades precalculadas</small><strong>{{statistics.communities}}</strong></article><article class="panel"><small>Mayor comunidad</small><strong>{{statistics.largest_community}}</strong></article><article class="panel"><small>Relaciones de similitud</small><strong>{{statistics.similarity_relations}}</strong></article></div>
      <div v-if="run" class="metrics"><article class="panel"><small>Tiempo con instrumentación</small><strong>{{run.elapsed_ms}} ms</strong></article><article class="panel"><small>Operaciones emitidas</small><strong>{{run.trace.total_operations}}</strong></article><article class="panel"><small>Eventos conservados</small><strong>{{run.trace.captured_events}}</strong></article></div>
      <p v-if="run" class="muted">{{run.elapsed_note}} {{run.trace.partial?'Traza parcial: se alcanzó el límite de captura.':'Traza completa para esta ejecución.'}}</p>
      <div class="panel complexity"><h2>Complejidad teórica</h2><p>U: usuarios · S: relaciones de similitud · V/E: vértices/aristas · C: candidatas · N: límite Top-N. Las cotas no son los tiempos medidos.</p><table><thead><tr><th>Algoritmo</th><th>Tiempo</th><th>Espacio auxiliar</th></tr></thead><tbody><tr v-for="row in complexities" :key="row[0]"><td>{{row[0]}}</td><td>{{row[1]}}</td><td>{{row[2]}}</td></tr></tbody></table></div>
      <p class="muted">Comparaciones históricas de auditoría: no se muestran como mediciones vigentes. Las variantes adaptativas no están activas ni instrumentadas en producción.</p>
    </template>
    <template v-else>
      <div class="lab-workspace">
        <aside class="panel stage-panel"><h2>Etapas</h2><p v-if="!stages.length" class="muted">Ejecuta un algoritmo para ver su secuencia.</p><button v-for="item in stages" :key="item.name" :class="{active:event?.stage===item.name}" @click="stop();step=item.index">{{stageNames[item.name] || item.name}}</button></aside>
        <section class="panel visual-panel"><div class="visual-heading"><div><h2>{{area==='preparation'?'Listas de adyacencia y grafo':recommendation==='keyword'?'Película–temática':recommendation==='genre'?'Película–género':'Película–usuario'}}</h2><small v-if="graph">Visibles: {{graph.visible_vertices}} / {{graph.total_vertices}} vértices · {{graph.visible_relations}} / {{graph.total_relations}} relaciones</small></div><span v-if="graph?.sampled" class="sample-label">Muestra visual; el algoritmo recorre el conjunto completo</span></div>
          <GraphCanvas v-if="graph?.nodes?.length" :data="graph" height="440px" layout="movie" :active-edge="activeEdge" :path-edges="selectedPath" :focus-id="selectedNode?.id || ''" @select="onNode" @select-edge="onEdge" />
          <p v-else class="empty-panel">Selecciona una película o un grafo para comenzar.</p>
          <div v-if="selectedNode" class="inspect"><h3>{{selectedNode.label}}</h3><p>Grado visible: {{adjacency(selectedNode).length}}</p><div v-for="edge in adjacency(selectedNode)" :key="edge.id">{{edge.id}} · peso {{edge.weight}} <span v-if="edge.rating">· rating {{edge.rating}}</span></div><small v-if="graph.sampled">La adyacencia mostrada es solo la parte visible del grafo.</small></div>
          <div v-if="selectedEdge" class="inspect">Arista {{selectedEdge.source}} ↔ {{selectedEdge.target}} · Peso {{selectedEdge.weight}} <span v-if="selectedEdge.rating">· Rating {{selectedEdge.rating}}</span></div>
        </section>
        <aside class="panel state-panel"><h2>Estado interno</h2><p v-if="event" class="event-title">{{event.algorithm}} · {{event.type}}</p><p v-else class="muted">Avanza por la traza para inspeccionar sus estructuras.</p><template v-if="event"><div v-for="(value,name) in state" :key="name" class="state-block"><strong>{{name}}</strong><pre>{{JSON.stringify(value,null,2)}}</pre></div><div class="state-block"><strong>Operación actual</strong><pre>{{JSON.stringify(event.payload,null,2)}}</pre></div></template></aside>
      </div>
      <section v-if="run" class="panel playback">
        <div class="operation"><span class="eyebrow">{{stageNames[event?.stage] || event?.stage}}</span><h2>{{event?.algorithm}} · {{event?.type}}</h2><p>Operación {{event?.sequence}} de {{run.trace.total_operations}}. {{run.trace.partial?'La traza conservada es parcial.':'Traza completa.'}}</p><code v-if="event?.type==='inspect_edge' && event?.algorithm==='bellman_ford'">distance[u] + weight &lt; distance[v]</code><code v-else-if="event?.type==='check_internal_similarity'">películas comunes ≥ mínimo interno</code><code v-else-if="event?.algorithm==='bfs'">cola FIFO · profundidad máxima 2 (o 1 para fans)</code></div>
        <progress :value="step+1" :max="Math.max(events.length,1)" :aria-label="`Paso ${step+1} de ${events.length}`"></progress>
        <div class="playback-controls"><button @click="stop();step=0">Inicio</button><button :disabled="step===0" @click="stop();move(-1)">← Anterior</button><button @click="play">{{playing?'Pausar':'Reproducir'}}</button><button :disabled="step>=events.length-1" @click="stop();move(1)">Siguiente →</button><button @click="stop();step=Math.max(0,events.length-1)">Resultado</button><label>Velocidad <select v-model.number="speed"><option :value=".5">0,5×</option><option :value="1">1×</option><option :value="2">2×</option><option :value="4">4×</option></select></label><span>{{events.length?step+1:0}} / {{events.length}}</span></div>
      </section>
      <section v-if="run" class="panel result-panel"><h2>Resultado {{run.mode==='demo'?'sintético':'real'}}</h2><p v-if="run.type==='preparation'">{{run.result.communities.length}} comunidades: {{run.result.communities.map(group=>group.join(', ')).join(' · ')}}. Aristas aceptadas: {{run.result.accepted_edges}}. Uniones rechazadas por cohesión: {{run.result.rejected_internal_edges}}.</p><ol v-else><li v-for="item in run.result.items" :key="item.movie.movie_id">{{item.movie.title}} <span v-if="item.affinity_cost!=null">· costo {{item.affinity_cost}} · {{item.recommended_by_users}} votos · camino {{item.affinity_path?.map(node=>node.join(':')).join(' → ')}} <button class="btn-secondary" @click="showPath(item.affinity_path)">Ver camino</button></span><span v-else-if="item.shared_genres">· {{item.shared_genres.length}} géneros</span><span v-else>· {{item.keyword_score}} temas</span></li></ol><p v-if="run.result.items?.length===0">{{run.result.note}}</p></section>
    </template>
  </div>
</template>

<style scoped>
.lab-page { min-height: 100vh; padding: 28px clamp(16px,3vw,48px) 70px; background: var(--color-bg-app); color: var(--color-text-primary); display: flex; flex-direction: column; gap: 18px; }
.lab-heading { display: flex; justify-content: space-between; align-items: center; gap: 18px; flex-wrap: wrap; }.lab-heading p { color: var(--color-text-secondary); }.heading-actions { display: flex; gap: 8px; }.heading-actions a { display: inline-flex; align-items: center; }
.lab-tabs { display: flex; gap: 8px; overflow-x: auto; border-bottom: 1px solid var(--color-border-default); }.lab-tabs button { flex: none; min-height: 48px; padding: 0 18px; color: var(--color-text-secondary); border: 0; border-bottom: 2px solid transparent; background: none; }.lab-tabs .active { color: white; border-color: var(--color-brand-primary); font-weight: 700; }
.lab-controls { display: flex; gap: 12px; flex-wrap: wrap; align-items: end; }.lab-controls label,.movie-picker label,.playback label { display: grid; gap: 5px; font-size: 12px; color: var(--color-text-secondary); }.lab-controls select,.playback select { min-height: 42px; max-width: 235px; padding: 0 12px; border-radius: 8px; border: 1px solid var(--color-border-default); background: var(--color-bg-card); color: white; }.lab-controls input { min-height: 42px; width: 120px; }.lab-controls .movie-picker input { width: min(250px,100%); }.lab-controls .btn-primary { min-height: 42px; }.movie-picker { position: relative; }.picker-results { position: absolute; top: 100%; left: 0; z-index: 30; width: max(280px,100%); max-height: 280px; overflow: auto; background: var(--color-bg-card); border: 1px solid var(--color-border-default); border-radius: 8px; }.picker-results button { display: block; padding: 10px; width: 100%; text-align: left; border: 0; background: none; color: white; }.picker-results button:hover { background: #34343e; }
.source-notice { color: #f5c542; font-size: 13px; font-weight: 650; }.source-notice span { color: var(--color-text-secondary); font-weight: 400; }
.lab-workspace { display: grid; grid-template-columns: minmax(150px, .8fr) minmax(0, 3.5fr) minmax(210px, 1.1fr); gap: 12px; min-height: 480px; }.lab-workspace .panel { min-width: 0; padding: 16px; }.lab-workspace h2 { font-size: 17px; }.stage-panel { display: flex; flex-direction: column; align-items: stretch; gap: 7px; }.stage-panel button { text-align: left; padding: 10px; min-height: 42px; border-radius: 8px; border: 1px solid var(--color-border-default); background: var(--color-bg-card); color: var(--color-text-secondary); }.stage-panel button.active { color: white; border-color: var(--color-brand-primary); }.visual-panel { display: flex; flex-direction: column; gap: 10px; }.visual-heading { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }.visual-heading small,.sample-label { color: var(--color-text-secondary); font-size: 12px; }.state-panel { max-height: 600px; overflow: auto; }.event-title { color: #f5c542; overflow-wrap: anywhere; }.state-block { margin-top: 12px; border-top: 1px solid var(--color-border-default); padding-top: 10px; }.state-block strong { font-size: 13px; }.state-block pre { white-space: pre-wrap; overflow-wrap: anywhere; font-size: 11px; line-height: 1.5; color: var(--color-text-secondary); }.inspect { border: 1px solid var(--color-border-default); border-radius: 8px; padding: 12px; overflow-wrap: anywhere; font-size: 13px; }.inspect small { color: var(--color-text-secondary); }
.playback { display: grid; gap: 12px; }.operation h2 { font-size: 18px; }.operation p { color: var(--color-text-secondary); }.operation code { color: #f5c542; }.playback progress { width: 100%; accent-color: var(--color-brand-primary); }.playback-controls { display: flex; flex-wrap: wrap; align-items: end; gap: 8px; }.playback-controls button { min-height: 42px; padding: 6px 14px; border-radius: 8px; border: 1px solid var(--color-border-default); background: var(--color-bg-card); color: white; }.playback-controls button:hover { border-color: var(--color-brand-primary); }.result-panel ol { display: grid; gap: 8px; padding-left: 22px; }.result-panel li span { color: var(--color-text-secondary); font-size: 13px; }
.metrics { display: grid; grid-template-columns: repeat(auto-fit,minmax(180px,1fr)); gap: 12px; }.metrics article { display: grid; gap: 4px; }.metrics small { color: var(--color-text-secondary); }.metrics strong { font-size: 24px; }.complexity { overflow-x: auto; }.complexity p { color: var(--color-text-secondary); }.complexity table { width: 100%; border-collapse: collapse; min-width: 560px; margin-top: 16px; text-align: left; }.complexity th,.complexity td { padding: 10px; border-bottom: 1px solid var(--color-border-default); }
.presentation { position: fixed; z-index: 100; inset: 0; overflow: auto; font-size: 18px; }.presentation .lab-heading h1 { font-size: 42px; }
@media(max-width:1000px) { .lab-workspace { grid-template-columns: 1fr 2fr; }.state-panel { grid-column: 1 / -1; max-height: 260px; } }
@media(max-width:700px) { .lab-workspace { grid-template-columns: 1fr; }.state-panel { grid-column: auto; }.lab-heading h1 { font-size: 26px; } .lab-controls label { min-width: 130px; } }
</style>
