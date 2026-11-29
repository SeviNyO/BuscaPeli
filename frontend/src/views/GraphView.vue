<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import GraphCanvas from '../components/GraphCanvas.vue'
import { graphOverview, graphAccounts, accountNetwork, accountGenres, movieNetwork } from '../api/graphs'
import { searchMovies } from '../api/movies'
import { genreLabel, useMoviesStore } from '../stores/movies'

const router = useRouter()
const store = useMoviesStore()
const graphType = ref('user-movie')
const overview = ref(null)
const detail = ref(null)
const target = ref('')
const selectedAccount = ref(null)
const selectedMovie = ref(null)
const selectedNode = ref(null)
const accountSearch = ref('')
const accounts = ref([])
const accountPage = ref(1)
const accountTotal = ref(0)
const movieSearch = ref('')
const movieResults = ref([])
const genre = ref('')
const minRating = ref(4)
const globalSearch = ref('')
const nodeCategory = ref('all')
const connectedOnly = ref(true)
const focusedOverviewId = ref('')
const overviewSelection = ref(null)
const visibleNodes = ref(40)
const loadingOverview = ref(false)
const loadingDetail = ref(false)
const error = ref('')
let overviewRequest = 0
let detailRequest = 0

const categories = computed(() => graphType.value === 'movie-genre'
  ? [{ value: 'all', label: 'Todas las categorías' }, { value: 'movie', label: 'Película' },
    { value: 'genre', label: 'Género' }]
  : [{ value: 'all', label: 'Todas las categorías' }, { value: 'movie', label: 'Película' },
    { value: 'account', label: 'Cuenta registrada' }, { value: 'dataset-user', label: 'Usuario del CSV' }])
const connectedIds = computed(() => new Set((overview.value?.edges || []).flatMap(edge => [edge.source, edge.target])))
const visibleOverview = computed(() => !overview.value ? null : {
  ...overview.value,
  nodes: connectedOnly.value ? overview.value.nodes.filter(node => connectedIds.value.has(node.id)) : overview.value.nodes,
})
const visibleDetail = computed(() => !detail.value ? null : {
  ...detail.value,
  nodes: connectedOnly.value
    ? detail.value.nodes.filter((node, index) => !detail.value.edges.length && index === 0 ||
      detail.value.edges.some(edge => edge.source === node.id || edge.target === node.id))
    : detail.value.nodes,
})
const filteredNodes = computed(() => (overview.value?.nodes || []).filter(node =>
  (nodeCategory.value === 'all' || node.type === nodeCategory.value) &&
  node.label.toLocaleLowerCase().includes(globalSearch.value.trim().toLocaleLowerCase())))
const sampleNeighbors = computed(() => overviewSelection.value && overview.value
  ? overview.value.edges.filter(edge => edge.source === overviewSelection.value.id || edge.target === overviewSelection.value.id).length : 0)
const flowSteps = computed(() => {
  if (graphType.value === 'movie-genre') return target.value === 'account'
    ? ['Cuenta registrada', 'Películas favoritas (≥ 4)', 'Géneros', 'Películas sugeridas']
    : ['Película elegida', 'Géneros compartidos', 'Películas candidatas']
  return target.value === 'account'
    ? ['Cuenta registrada', 'Películas calificadas', 'Usuarios que coincidieron']
    : ['Película elegida', 'Usuarios del CSV (≥ 4)', 'Películas candidatas (≥ 4)']
})
const currentNeighbors = computed(() => {
  if (!selectedNode.value || !detail.value) return []
  const nodes = new Map(detail.value.nodes.map(node => [node.id, node]))
  return detail.value.edges.filter(edge => edge.source === selectedNode.value.id || edge.target === selectedNode.value.id)
    .map(edge => ({ node: nodes.get(edge.source === selectedNode.value.id ? edge.target : edge.source), edge }))
    .filter(item => item.node)
})

async function loadOverview() {
  const request = ++overviewRequest
  loadingOverview.value = true
  overview.value = null
  overviewSelection.value = null
  focusedOverviewId.value = ''
  visibleNodes.value = 40
  try {
    const result = await graphOverview(graphType.value)
    if (request === overviewRequest) overview.value = result
  } catch (e) { if (request === overviewRequest) error.value = e.message }
  finally { if (request === overviewRequest) loadingOverview.value = false }
}

async function loadAccounts(page = 1) {
  try {
    const result = await graphAccounts(accountSearch.value, page)
    accounts.value = result.items
    accountTotal.value = result.total
    accountPage.value = page
  } catch (e) { error.value = e.message }
}

async function findMovies() {
  movieResults.value = []
  if (!movieSearch.value.trim()) return
  try {
    movieResults.value = (await searchMovies({ search: movieSearch.value.trim(), pageSize: 8 })).items
  } catch (e) { error.value = e.message }
}

function chooseAccount(account) {
  selectedAccount.value = account
  selectedMovie.value = null
  selectedNode.value = null
  genre.value = ''
  target.value = 'account'
}

function chooseMovie(movie) {
  selectedMovie.value = { id: movie.movie_id ?? Number(movie.id.split(':')[1]), title: movie.title || movie.label }
  selectedAccount.value = null
  selectedNode.value = null
  target.value = 'movie'
  movieResults.value = []
}

function chooseGlobalNode(node) {
  overviewSelection.value = node
  focusedOverviewId.value = node.id
  if (!connectedIds.value.has(node.id)) connectedOnly.value = false
  if (node.type === 'account') chooseAccount({ id: node.id.slice(8), name: node.label })
  else if (node.type === 'movie') chooseMovie(node)
}

async function loadDetail() {
  const request = ++detailRequest
  selectedNode.value = null
  detail.value = null
  if (!target.value) return
  loadingDetail.value = true
  try {
    let result
    if (target.value === 'account') {
      result = graphType.value === 'movie-genre'
        ? await accountGenres(selectedAccount.value.id, genre.value)
        : await accountNetwork(selectedAccount.value.id, minRating.value)
      if (request === detailRequest && graphType.value === 'movie-genre' && genre.value && !result.available_genres.includes(genre.value)) {
        genre.value = ''
        return
      }
    } else {
      result = await movieNetwork(selectedMovie.value.id, graphType.value === 'movie-genre' ? 'genre' : 'collaborative')
    }
    if (request === detailRequest) detail.value = result
  } catch (e) { if (request === detailRequest) error.value = e.message }
  finally { if (request === detailRequest) loadingDetail.value = false }
}

watch(graphType, () => { genre.value = ''; nodeCategory.value = 'all'; loadOverview() })
watch([graphType, target, selectedAccount, selectedMovie, genre, minRating], loadDetail)
watch(globalSearch, () => { visibleNodes.value = 40 })
onMounted(() => { loadOverview(); loadAccounts() })
</script>

<template>
  <div class="graph-page">
    <header class="graph-header">
      <div><h1>Vista de grafos</h1><p>Explora las conexiones reales de MovieLens, las cuentas de prueba y los géneros.</p></div>
      <button class="btn-secondary" @click="router.push(store.authenticated ? '/app/home' : '/login')">Volver a BuscaPeli</button>
    </header>
    <div class="graph-tabs" role="group" aria-label="Tipo de grafo">
      <button :class="{ active: graphType === 'user-movie' }" @click="graphType = 'user-movie'">Usuarios ↔ películas</button>
      <button :class="{ active: graphType === 'movie-genre' }" @click="graphType = 'movie-genre'">Películas ↔ géneros</button>
    </div>
    <p v-if="error" class="graph-error" role="alert">{{ error }}</p>

    <section class="graph-panel">
      <div class="panel-heading"><div><span class="eyebrow">01 / PANORAMA</span><h2>Una muestra que sí se puede leer</h2><p>Arrastra para mover, amplía con la rueda y selecciona un nodo para seguir su relación.</p></div>
        <span v-if="overview" class="stats">{{ overview.nodes.length }} nodos en total · {{ overview.total_edges }} aristas reales</span></div>
      <div class="sample-explain"><span class="sample-icon">✦</span><div><strong>{{ connectedOnly ? 'Solo nodos de la muestra' : 'Todos los nodos del catálogo' }}</strong>
        <p>{{ connectedOnly ? `Ves ${visibleOverview?.nodes.length || 0} nodos unidos por ${overview?.edges.length || 0} aristas reales seleccionadas para explicar el grafo.` : 'Todos los nodos están disponibles; la cámara empieza ampliada sobre la muestra. Muévete y aléjate para explorar el resto.' }}</p></div></div>
      <div class="graph-controls" role="group" aria-label="Nodos del panorama">
        <button :class="{ active: connectedOnly }" :aria-pressed="connectedOnly" @click="connectedOnly = true">Solo nodos conectados</button>
        <button :class="{ active: !connectedOnly }" :aria-pressed="!connectedOnly" @click="connectedOnly = false">Todos los nodos</button>
        <span v-if="overview" class="muted">{{ visibleOverview?.nodes.length }} visibles en el mapa · {{ overview.edges.length }} aristas de muestra</span>
      </div>
      <p v-if="loadingOverview">Cargando panorama…</p>
      <GraphCanvas v-if="visibleOverview" :data="visibleOverview" :focus-id="focusedOverviewId" layout="overview" height="610px" @select="chooseGlobalNode" />
      <p v-if="overviewSelection" class="selection-hint"><strong>{{ overviewSelection.label }}</strong> · {{ sampleNeighbors ? `${sampleNeighbors} conexiones en la muestra.` : 'Sin aristas en esta muestra; selecciona una cuenta o película para ver sus relaciones reales.' }}</p>
      <div class="node-browser">
        <div class="browser-filters"><label>Encontrar cualquier nodo <input v-model="globalSearch" placeholder="Escribe un nombre o identificador…" /></label>
          <label>Categoría <select v-model="nodeCategory" aria-label="Categoría de nodo"><option v-for="category in categories" :key="category.value" :value="category.value">{{ category.label }}</option></select></label></div>
        <p>{{ filteredNodes.length }} nodos encontrados en {{ nodeCategory === 'all' ? 'todas las categorías' : categories.find(item => item.value === nodeCategory)?.label }}</p>
        <div class="node-list">
          <button v-for="node in filteredNodes.slice(0, visibleNodes)" :key="node.id" @click="chooseGlobalNode(node)">
            <span class="node-dot" :class="node.type"></span>{{ node.label }} <small>{{ categories.find(item => item.value === node.type)?.label }}</small>
          </button>
        </div>
        <button v-if="visibleNodes < filteredNodes.length" class="btn-secondary" @click="visibleNodes += 40">Mostrar más nodos</button>
      </div>
    </section>

    <section class="graph-panel">
      <span class="eyebrow">02 / RELACIONES</span><h2>Seguir un camino de verdad</h2>
      <p>Selecciona una cuenta registrada o busca una película. Las cuentas de prueba se pueden explorar sin iniciar sesión.</p>
      <div class="picker-grid">
        <div class="picker">
          <h3>Cuentas registradas</h3>
          <form @submit.prevent="loadAccounts(1)"><input v-model="accountSearch" placeholder="Buscar por nombre…" aria-label="Buscar cuenta" /><button class="btn-secondary">Buscar</button></form>
          <div class="picker-list"><button v-for="account in accounts" :key="account.id" :class="{ active: selectedAccount?.id === account.id }" @click="chooseAccount(account)">{{ account.name }} <small>{{ account.rating_count }} calificaciones</small></button>
            <p v-if="!accounts.length">No hay cuentas coincidentes.</p></div>
          <div v-if="accountTotal > 20" class="pager"><button :disabled="accountPage === 1" @click="loadAccounts(accountPage - 1)">Anterior</button><span>{{ accountPage }} / {{ Math.ceil(accountTotal / 20) }}</span><button :disabled="accountPage * 20 >= accountTotal" @click="loadAccounts(accountPage + 1)">Siguiente</button></div>
        </div>
        <div class="picker">
          <h3>Buscar una película</h3>
          <form @submit.prevent="findMovies"><input v-model="movieSearch" placeholder="Ej. Toy Story" aria-label="Buscar película para grafo" /><button class="btn-secondary">Buscar</button></form>
          <div class="picker-list"><button v-for="movie in movieResults" :key="movie.movie_id" @click="chooseMovie(movie)">{{ movie.title }} <small>{{ movie.genres.join(', ') }}</small></button></div>
        </div>
      </div>
      <div v-if="target" class="detail-heading">
        <div><h3>{{ target === 'account' ? selectedAccount?.name : selectedMovie?.title }}</h3>
          <p v-if="target === 'account' && graphType === 'user-movie'">Sus calificaciones conectan con usuarios del CSV y otras cuentas a través de películas compartidas. Estas aristas de cuentas son exploratorias; el ranking colaborativo usa los usuarios del CSV.</p>
          <p v-else-if="target === 'account'">Películas calificadas con 4 o más → géneros → otras películas. Las candidatas son una muestra.</p>
          <p v-else>Se muestran caminos reales de dos saltos hacia las películas recomendadas. Las aristas del ranking completo pueden ser más numerosas.</p>
        </div>
        <label v-if="target === 'account' && graphType === 'user-movie'">Nota mínima <select v-model.number="minRating"><option :value="0.5">0.5</option><option :value="3">3</option><option :value="4">4</option><option :value="4.5">4.5</option><option :value="5">5</option></select></label>
        <label v-if="target === 'account' && graphType === 'movie-genre'">Género <select v-model="genre"><option value="">Todos mis géneros</option><option v-for="name in detail?.available_genres || []" :key="name" :value="name">{{ genreLabel(name) }}</option></select></label>
      </div>
      <div v-if="target" class="path-guide"><template v-for="(step, index) in flowSteps" :key="step"><span class="path-step"><small>PASO {{ index + 1 }}</small>{{ step }}</span><span v-if="index < flowSteps.length - 1" class="path-arrow">→</span></template></div>
      <p v-if="target" class="graph-note">{{ graphType === 'user-movie' ? target === 'account'
        ? 'Este camino cuenta → película → usuario es exploratorio. Las cuentas registradas no se usan para calcular comunidades; Kruskal las precalcula globalmente con los usuarios del CSV.'
        : 'Este es el camino de BFS del recomendador. Bellman-Ford usa costo 5.5 − calificación; Kruskal y UFDS aportan comunidades globales de usuarios del CSV.'
        : 'BFS recorre película → género → película. El ranking por género ordena las candidatas por coincidencia y calificación.' }}</p>
      <p v-if="loadingDetail">Cargando relaciones…</p>
      <template v-else-if="detail">
        <p class="graph-note">{{ detail.note || (detail.truncated ? `Mostrando 50 de ${detail.total_rated} películas calificadas.` : `${detail.total || detail.total_rated || 0} películas relacionadas.`) }} · {{ visibleDetail.nodes.length }} nodos · {{ detail.edges.length }} aristas visibles.</p>
        <GraphCanvas :data="visibleDetail" :focus-id="selectedNode?.id || ''" :layout="target === 'account' && graphType === 'movie-genre' ? 'account-genres' : target === 'account' ? 'account' : graphType === 'movie-genre' ? 'movie-genre' : 'movie'" height="610px" @select="selectedNode = $event" />
        <div v-if="selectedNode" class="selection"><h3>{{ selectedNode.label }}</h3><p>{{ selectedNode.type }} <span v-if="selectedNode.shared_movies">· {{ selectedNode.shared_movies }} películas en común</span></p>
          <button v-if="selectedNode.type === 'movie'" class="btn-secondary" @click="chooseMovie(selectedNode)">Explorar desde esta película</button>
          <button v-if="selectedNode.type === 'account' && selectedNode.id !== `account:${selectedAccount?.id}`" class="btn-secondary" @click="chooseAccount({ id: selectedNode.id.slice(8), name: selectedNode.label })">Explorar esta cuenta</button>
          <p>{{ currentNeighbors.length }} conexiones visibles:</p>
          <div class="neighbor-list"><span v-for="item in currentNeighbors.slice(0, 50)" :key="item.node.id">{{ item.node.label }} <strong v-if="item.edge.rating">★ {{ item.edge.rating }} ({{ item.edge.origin }})</strong></span></div>
          <p v-if="currentNeighbors.length > 50">Se muestran las primeras 50 conexiones de este nodo.</p>
        </div>
      </template>
      <p v-else-if="!target">Elige una cuenta o película para construir su subgrafo.</p>
    </section>
    <footer><span class="node-dot account"></span> Cuenta registrada <span class="node-dot dataset-user"></span> Usuario del CSV <span class="node-dot movie"></span> Película <span class="node-dot genre"></span> Género</footer>
  </div>
</template>

<style scoped>
.graph-page { max-width: 1500px; margin: auto; padding: 32px; color: var(--color-text-primary); }
.graph-header h1 { font-size:clamp(30px,4vw,44px); line-height:1.15; }
.eyebrow { display:block; color:#f59a9e; font-weight:800; letter-spacing:.14em; font-size:11px; margin-bottom:9px; }
.graph-header,.panel-heading,.detail-heading { display:flex; justify-content:space-between; gap:20px; align-items:center; }
.graph-header p,.graph-panel p { color:var(--color-text-secondary); margin:8px 0 14px; }
.stats { color:#c8d1e5; font-size:13px; white-space:nowrap; background:#222b3d; padding:11px 15px; border-radius:50px; }
.graph-tabs { display:flex; gap:10px; margin:26px 0; flex-wrap:wrap; }
.graph-tabs button,.graph-controls button,.pager button { background:var(--color-bg-surface); color:var(--color-text-primary); border:1px solid #3b4456; border-radius:10px; padding:12px 18px; cursor:pointer; }
.graph-tabs button.active,.picker-list button.active { border-color:var(--color-brand-primary); background:#42141c; }
.graph-controls button.active { background:#324c66; border-color:#69b8f5; color:#fff; }
.graph-controls { display:flex; flex-wrap:wrap; align-items:center; gap:9px; margin:18px 0; }
.graph-controls .muted { margin-left:auto; }
.graph-panel { padding:26px; background:var(--color-bg-surface); border:1px solid #303a50; border-radius:20px; margin-bottom:24px; box-shadow:0 20px 50px #07091030; }
.sample-explain { display:flex; gap:15px; align-items:center; padding:15px 19px; background:#1a3040; border:1px solid #3b6370; border-radius:13px; margin-top:12px; }
.sample-explain p { margin:4px 0 0; }.sample-icon { font-size:24px; color:#69dbab; }
.selection-hint { background:#1e3043; border-left:3px solid #68b6ff; padding:10px 14px; border-radius:6px; }
.graph-note { font-size:13px; }
.node-browser { padding:18px 0 0; }
.browser-filters { display:flex; gap:14px; align-items:end; flex-wrap:wrap; }
.browser-filters label { display:block; flex:1; min-width:215px; max-width:550px; }
.node-browser input { margin:8px 0; }
.node-list,.neighbor-list { display:flex; flex-wrap:wrap; gap:8px; max-height:230px; overflow:auto; margin:12px 0; }
.node-list button,.picker-list button { background:#222633; color:var(--color-text-primary); border:1px solid var(--color-border-default); border-radius:8px; padding:9px 12px; text-align:left; cursor:pointer; }
.node-list small,.picker-list small { color:var(--color-text-secondary); margin-left:6px; }
.node-dot { width:10px; height:10px; background:#e50914; display:inline-block; border-radius:50%; margin-right:6px; }
.node-dot.account { background:#f5c518; }.node-dot.dataset-user { background:#54a6ff; }.node-dot.genre { background:#62d39c; }
.picker-grid { display:grid; grid-template-columns:1fr 1fr; gap:20px; margin:20px 0; }
.picker { padding:16px; background:#141722; border-radius:12px; min-width:0; }
.picker form { display:flex; gap:8px; margin:12px 0; }.picker input { min-width:0; }
.picker-list { max-height:225px; overflow:auto; display:flex; flex-direction:column; gap:6px; }
.pager { display:flex; justify-content:space-between; align-items:center; margin-top:10px; }.pager button:disabled { opacity:.4; }
.detail-heading { margin:22px 0 12px; }.detail-heading label { min-width:200px; }
.path-guide { display:flex; align-items:stretch; flex-wrap:wrap; gap:9px; margin:20px 0 14px; }
.path-step { display:flex; flex-direction:column; gap:3px; justify-content:center; padding:11px 16px; border-radius:12px; background:#202b3c; border:1px solid #43516a; font-weight:650; }
.path-step small { color:#68b6ff; font-weight:800; font-size:10px; letter-spacing:.1em; }.path-arrow { align-self:center; color:#69dbab; font-size:24px; }
select { display:block; width:100%; margin-top:6px; background:#141722; border:1px solid var(--color-border-default); border-radius:10px; padding:12px; color:var(--color-text-primary); }
.selection { background:#141722; padding:18px; border-radius:12px; margin-top:14px; }.selection button { margin:10px 0; }
.neighbor-list span { border:1px solid var(--color-border-default); padding:6px 10px; border-radius:8px; }.neighbor-list strong { color:#f5c518; }
.graph-error { color:#ff8080; } footer { display:flex; flex-wrap:wrap; align-items:center; gap:6px; color:var(--color-text-secondary); padding-bottom:24px; }
@media(max-width:760px) { .graph-page { padding:18px; }.graph-header,.panel-heading,.detail-heading { align-items:flex-start; flex-direction:column; }.picker-grid { grid-template-columns:1fr; }.graph-panel { padding:16px; }.stats { white-space:normal; }.graph-controls .muted { margin:0; }.path-step { flex:1; min-width:130px; }.path-arrow { display:none; } }
</style>
