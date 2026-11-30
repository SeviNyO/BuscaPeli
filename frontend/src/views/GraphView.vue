<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import GraphCanvas from '../components/GraphCanvas.vue'
import AppFooter from '../components/AppFooter.vue'
import { graphOverview, graphAccounts, accountNetwork, accountRecommendationPaths, accountGenres, movieNetwork } from '../api/graphs'
import { getMovie, searchMovies } from '../api/movies'
import { genreLabel, formatRating, useMoviesStore } from '../stores/movies'

const router = useRouter()
const route = useRoute()
const store = useMoviesStore()
const graphType = ref('user-movie')
const overview = ref(null)
const detail = ref(null)
const target = ref('')
const selectedAccount = ref(null)
const selectedMovie = ref(null)
const selectedNode = ref(null)
const pathGuide = ref(null)
let scrollToPath = false
const accountSearch = ref('')
const accounts = ref([])
const accountPage = ref(1)
const accountTotal = ref(0)
const movieSearch = ref('')
const movieResults = ref([])
const genre = ref('')
const minRating = ref(4)
const accountMode = ref('recommendations')
const selectedRecommendationId = ref(null)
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
const showingRecommendationPaths = computed(() => target.value === 'account' &&
  graphType.value === 'user-movie' && accountMode.value === 'recommendations')
const selectedRecommendation = computed(() => detail.value?.recommendations?.find(
  item => item.movie_id === selectedRecommendationId.value) || detail.value?.recommendations?.[0] || null)
const visibleDetail = computed(() => {
  if (!detail.value) return null
  if (showingRecommendationPaths.value) {
    const path = selectedRecommendation.value?.path || []
    if (!path.length) return { ...detail.value, nodes: detail.value.nodes.map(node => ({
      ...node, layer: node.type === 'account' ? 0 : 1,
    })) }
    const ids = new Set(path)
    const nodes = detail.value.nodes.filter(node => ids.has(node.id)).map(node => ({
      ...node, layer: path.indexOf(node.id),
    }))
    const edges = detail.value.edges.filter(edge => ids.has(edge.source) && ids.has(edge.target) &&
      (path.some((node, index) => index && node === edge.target && path[index - 1] === edge.source) ||
       path.some((node, index) => index && node === edge.source && path[index - 1] === edge.target)))
    return { ...detail.value, nodes, edges }
  }
  return { ...detail.value, nodes: connectedOnly.value
    ? detail.value.nodes.filter((node, index) => !detail.value.edges.length && index === 0 ||
      detail.value.edges.some(edge => edge.source === node.id || edge.target === node.id))
    : detail.value.nodes }
})
const selectedPathSteps = computed(() => {
  const nodes = new Map((detail.value?.nodes || []).map(node => [node.id, node]))
  return (selectedRecommendation.value?.path || []).map((id, index, path) => {
    const node = nodes.get(id)
    const previous = path[index - 1]
    const edge = index ? detail.value.edges.find(item => item.source === previous && item.target === id ||
      item.source === id && item.target === previous) : null
    return { id, label: node?.label || id, type: node?.type,
      rating: edge?.rating, cost: edge?.cost, isLast: index === path.length - 1 }
  })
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
    ? showingRecommendationPaths.value
      ? selectedPathSteps.value.length
        ? selectedPathSteps.value.map((step, index) => step.type === 'account' ? 'Cuenta registrada'
          : step.type === 'dataset-user' ? step.label
            : index === 1 ? `Favorita: ${step.label}`
              : step.isLast ? `Recomendada: ${step.label}` : `Intermedia: ${step.label}`)
        : ['Cuenta registrada', 'Película favorita', 'Usuarios del CSV', 'Película recomendada']
      : ['Cuenta registrada', 'Películas calificadas', 'Usuarios que coincidieron']
    : ['Película elegida', 'Usuarios del CSV (≥ 4)', 'Películas candidatas (≥ 4)']
})
const currentNeighbors = computed(() => {
  if (!selectedNode.value || !detail.value) return []
  const nodes = new Map(visibleDetail.value.nodes.map(node => [node.id, node]))
  return visibleDetail.value.edges.filter(edge => edge.source === selectedNode.value.id || edge.target === selectedNode.value.id)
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
  selectedRecommendationId.value = null
  genre.value = ''
  accountMode.value = 'recommendations'
  target.value = 'account'
  if (graphType.value === 'user-movie' && overview.value) {
    const node = overview.value.nodes.find(item => item.id === `account:${account.id}`)
    if (node) {
      overviewSelection.value = node
      focusedOverviewId.value = node.id
      if (!connectedIds.value.has(node.id)) connectedOnly.value = false
    }
  }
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
  if (node.type === 'account') { scrollToPath = true; chooseAccount({ id: node.id.slice(8), name: node.label }) }
  else if (node.type === 'movie') { scrollToPath = true; chooseMovie(node) }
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
        : accountMode.value === 'recommendations'
          ? await accountRecommendationPaths(selectedAccount.value.id)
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
watch([graphType, target, selectedAccount, selectedMovie, genre, minRating, accountMode], loadDetail)
watch(detail, async result => {
  if (result && scrollToPath) {
    scrollToPath = false
    await nextTick()
    pathGuide.value?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
})
watch(globalSearch, () => { visibleNodes.value = 40 })
onMounted(async () => {
  loadOverview(); loadAccounts()
  if (route.query.movie && /^\d+$/.test(String(route.query.movie))) {
    if (route.query.mode === 'genre') graphType.value = 'movie-genre'
    try { chooseMovie(await getMovie(Number(route.query.movie))) }
    catch { error.value = 'No se pudo abrir la película solicitada en el grafo.' }
  }
})
</script>

<template>
  <div class="graph-page">
    <header class="graph-header">
      <div><h1>Laboratorio de grafos</h1><p>Descubre cómo BuscaPeli relaciona películas, usuarios y géneros. El grafo película–temática todavía no tiene visualización interactiva.</p><p class="algorithm-note">Kruskal y UFDS forman comunidades · BFS descubre candidatos · Bellman-Ford calcula rutas · Merge Sort ordena · Greedy elige el Top-N.</p></div>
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
      <div class="sample-explain"><span class="sample-icon">✦</span><div><strong>{{ connectedOnly ? 'Solo nodos con conexiones visibles' : 'Todos los nodos del catálogo' }}</strong>
        <p>{{ connectedOnly ? graphType === 'user-movie'
          ? `Se muestran TODAS las películas que cada cuenta calificó con 4 o más, junto a una pequeña muestra de usuarios del CSV (${visibleOverview?.nodes.length || 0} nodos, ${overview?.edges.length || 0} aristas). Haz clic en una cuenta para destacar todas sus conexiones.`
          : `Ves ${visibleOverview?.nodes.length || 0} nodos unidos por ${overview?.edges.length || 0} aristas reales seleccionadas para explicar el grafo.`
          : 'Todos los nodos están disponibles; la cámara empieza ampliada sobre la muestra. Muévete y aléjate para explorar el resto.' }}</p></div></div>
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
          <p v-if="showingRecommendationPaths">Sigue la ruta desde una de sus películas favoritas hasta cada película recomendada. Elige una recomendación para ver quién la calificó y por qué llegó a ella.</p>
          <p v-else-if="target === 'account' && graphType === 'user-movie'">Sus calificaciones conectan con usuarios del CSV y otras cuentas a través de películas compartidas. Estas aristas de cuentas son exploratorias; el ranking colaborativo usa los usuarios del CSV.</p>
          <p v-else-if="target === 'account'">Películas calificadas con 4 o más → géneros → otras películas. Las candidatas son una muestra.</p>
          <p v-else>Se muestran caminos reales de dos saltos hacia las películas recomendadas. Las aristas del ranking completo pueden ser más numerosas.</p>
        </div>
        <label v-if="target === 'account' && graphType === 'user-movie' && accountMode === 'connections'">Nota mínima <select v-model.number="minRating"><option :value="0.5">0.5</option><option :value="3">3</option><option :value="4">4</option><option :value="4.5">4.5</option><option :value="5">5</option></select></label>
        <label v-if="target === 'account' && graphType === 'movie-genre'">Género <select v-model="genre"><option value="">Todos mis géneros</option><option v-for="name in detail?.available_genres || []" :key="name" :value="name">{{ genreLabel(name) }}</option></select></label>
      </div>
      <div v-if="target === 'account' && graphType === 'user-movie'" class="graph-tabs account-modes" role="group" aria-label="Tipo de relaciones de la cuenta">
        <button :class="{ active: accountMode === 'recommendations' }" @click="accountMode = 'recommendations'">Cómo llega a las recomendaciones</button>
        <button :class="{ active: accountMode === 'connections' }" @click="accountMode = 'connections'">Coincidencias con otros usuarios</button>
      </div>
      <div v-if="target" ref="pathGuide" class="path-guide"><template v-for="(step, index) in flowSteps" :key="step"><span class="path-step"><small>PASO {{ index + 1 }}</small>{{ step }}</span><span v-if="index < flowSteps.length - 1" class="path-arrow">→</span></template></div>
      <p v-if="target" class="graph-note">{{ graphType === 'user-movie' ? target === 'account'
        ? showingRecommendationPaths
          ? 'El recomendador usa hasta cinco películas favoritas como puntos de partida. BFS encuentra candidatas en dos saltos y Bellman-Ford determina el camino de menor costo (puede tener más saltos); Kruskal y UFDS calculan comunidades globales de usuarios del CSV.'
          : 'Este camino cuenta → película → usuario es exploratorio. Las cuentas registradas no se usan para calcular comunidades; Kruskal las precalcula globalmente con los usuarios del CSV.'
        : 'Este es el camino de BFS del recomendador. Bellman-Ford usa costo 5.5 − calificación; Kruskal y UFDS aportan comunidades globales de usuarios del CSV.'
        : 'BFS recorre película → género → película. El ranking por género ordena las candidatas por coincidencia y calificación.' }}</p>
      <p v-if="loadingDetail">Cargando relaciones…</p>
      <template v-else-if="detail">
        <div v-if="showingRecommendationPaths" class="recommendation-explorer">
          <p v-if="detail.cold_start" class="graph-note">Esta cuenta necesita al menos una película con 4 o más para seguir el camino de una recomendación.</p>
          <template v-else><h3>Películas favoritas usadas por el algoritmo (máximo cinco)</h3>
            <div class="seed-list"><span v-for="seed in detail.seeds" :key="seed.movie.movie_id">{{ seed.movie.title }} <strong>★ {{ formatRating(seed.rating) }}</strong></span></div>
            <h3>Elige una recomendación para ver el camino completo</h3>
            <p v-if="!detail.recommendations.length">No se encontraron recomendaciones colaborativas para estas películas.</p>
            <div class="recommendation-list"><button v-for="item in detail.recommendations" :key="item.movie_id" :class="{ active: selectedRecommendation?.movie_id === item.movie_id }" @click="selectedRecommendationId = item.movie_id; selectedNode = null">
              <strong>{{ item.movie.title }}</strong><small>Desde {{ detail.seeds.find(seed => seed.movie.movie_id === item.seed_movie_id)?.movie.title }} · costo {{ item.affinity_cost.toFixed(2) }}</small></button></div>
          </template>
        </div>
        <div v-if="showingRecommendationPaths && selectedRecommendation" class="path-legend">
          <span><i class="legend-dot account-dot"></i> Cuenta</span>
          <span><i class="legend-dot seed-dot"></i> Película que le gustó</span>
          <span><i class="legend-dot user-dot"></i> Usuario del CSV</span>
          <span><i class="legend-dot intermediate-dot"></i> Película intermedia</span>
          <span><i class="legend-dot recommended-dot"></i> Película recomendada</span>
        </div>
        <p class="graph-note">{{ detail.note || (detail.truncated ? `Mostrando 50 de ${detail.total_rated} películas calificadas.` : `${detail.total || detail.total_rated || 0} películas relacionadas.`) }} · {{ visibleDetail.nodes.length }} nodos · {{ visibleDetail.edges.length }} aristas visibles.</p>
        <GraphCanvas :data="visibleDetail" :focus-id="showingRecommendationPaths ? '' : (selectedNode?.id || '')" :layout="showingRecommendationPaths ? 'account-recommendations' : target === 'account' && graphType === 'movie-genre' ? 'account-genres' : target === 'account' ? 'account' : graphType === 'movie-genre' ? 'movie-genre' : 'movie'" height="610px" @select="selectedNode = $event" />
        <div v-if="showingRecommendationPaths && selectedRecommendation" class="path-evidence">
          <h3>Así se llegó a {{ selectedRecommendation.movie.title }}</h3>
          <p>La ruta resaltada usa calificaciones reales de usuarios del CSV. Costo de afinidad: <strong>{{ selectedRecommendation.affinity_cost.toFixed(2) }}</strong>. {{ selectedRecommendation.recommended_by_users }} usuarios de las comunidades afines calificaron bien la película; la ruta muestra el camino mínimo de Bellman-Ford, no a todos ellos.</p>
          <ol><li v-for="(step, index) in selectedPathSteps" :key="`${step.id}-${index}`">
            <span class="path-index">{{ index + 1 }}</span><span><strong>{{ step.label }}</strong><small>{{ step.type === 'account' ? 'Cuenta registrada' : step.type === 'dataset-user' ? 'Usuario del CSV' : step.isLast ? 'Película recomendada' : index === 1 ? 'Película favorita' : 'Película intermedia' }}</small></span>
            <span v-if="step.rating" class="path-rating">★ {{ step.rating.toFixed(1) }}<small v-if="step.cost">Costo 5.5 − {{ step.rating.toFixed(1) }} = {{ step.cost.toFixed(1) }}</small></span>
          </li></ol>
        </div>
        <div v-if="selectedNode" class="selection"><h3>{{ selectedNode.label }}</h3><p>{{ selectedNode.type }} <span v-if="selectedNode.shared_movies">· {{ selectedNode.shared_movies }} películas en común</span></p>
          <button v-if="selectedNode.type === 'movie'" class="btn-secondary" @click="chooseMovie(selectedNode)">Explorar desde esta película</button>
          <button v-if="selectedNode.type === 'account' && selectedNode.id !== `account:${selectedAccount?.id}`" class="btn-secondary" @click="chooseAccount({ id: selectedNode.id.slice(8), name: selectedNode.label })">Explorar esta cuenta</button>
          <p>{{ currentNeighbors.length }} conexiones visibles:</p>
          <div class="neighbor-list"><span v-for="item in currentNeighbors.slice(0, 50)" :key="item.node.id">{{ item.node.label }} <strong v-if="item.edge.rating">★ {{ formatRating(item.edge.rating) }} ({{ item.edge.origin }})</strong></span></div>
          <p v-if="currentNeighbors.length > 50">Se muestran las primeras 50 conexiones de este nodo.</p>
        </div>
      </template>
      <p v-else-if="!target">Elige una cuenta o película para construir su subgrafo.</p>
    </section>
    <div class="graph-legend"><span class="node-dot account"></span> Cuenta registrada <span class="node-dot dataset-user"></span> Usuario del CSV <span class="node-dot movie"></span> Película <span class="node-dot genre"></span> Género</div>
    <AppFooter />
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
.path-guide { scroll-margin-top:92px; }
.path-step { display:flex; flex-direction:column; gap:3px; justify-content:center; padding:11px 16px; border-radius:12px; background:#202b3c; border:1px solid #43516a; font-weight:650; }
.path-step small { color:#68b6ff; font-weight:800; font-size:10px; letter-spacing:.1em; }.path-arrow { align-self:center; color:#69dbab; font-size:24px; }
.account-modes { margin:20px 0 8px; }
.recommendation-explorer { display:grid; gap:13px; margin:20px 0; }
.recommendation-explorer h3 { font-size:16px; }
.seed-list,.recommendation-list { display:flex; flex-wrap:wrap; gap:9px; }
.seed-list span { padding:10px 13px; border-radius:9px; border:1px solid #665623; background:#292819; }
.seed-list strong { color:#f5c518; margin-left:8px; }
.recommendation-list button { display:flex; flex-direction:column; gap:5px; min-width:200px; max-width:300px; padding:12px; text-align:left; background:#202c3c; border:1px solid #44536b; border-radius:10px; color:#f3f6ff; cursor:pointer; }
.recommendation-list button.active { border-color:#69dbab; box-shadow:inset 0 0 0 1px #69dbab; background:#224039; }
.recommendation-list small { color:#bacada; font-size:12px; }
.path-legend { display:flex; flex-wrap:wrap; gap:12px; margin:14px 0; color:#d5dfec; }
.path-legend span { display:inline-flex; align-items:center; gap:7px; font-size:12px; }
.legend-dot { display:inline-block; width:12px; height:12px; border-radius:50%; background:#f05a65; }
.legend-dot.account-dot { background:#f5c518; }.legend-dot.seed-dot { background:#ffc16e; }
.legend-dot.user-dot { background:#68b6ff; }.legend-dot.recommended-dot { background:#69dbab; }
.path-evidence { background:#172537; border:1px solid #3c6681; border-radius:14px; padding:22px; margin-top:18px; }
.path-evidence h3 { color:#f4f7fb; }.path-evidence p { max-width:850px; }
.path-evidence ol { padding:0; margin:14px 0 0; list-style:none; display:flex; flex-wrap:wrap; gap:10px; }
.path-evidence li { display:flex; align-items:center; gap:10px; border:1px solid #384b64; background:#1d2d41; padding:11px; border-radius:10px; min-width:170px; flex:1; }
.path-evidence li > span:nth-child(2) { display:flex; flex-direction:column; gap:3px; }.path-evidence li small { display:block; color:#b1c0d4; font-size:11px; }
.path-index { display:grid; place-items:center; flex:none; width:26px; height:26px; border-radius:50%; background:#335b70; color:white; font-weight:700; }
.path-rating { margin-left:auto; color:#f5c518; white-space:nowrap; font-weight:700; }.path-rating small { white-space:normal; }
select { display:block; width:100%; margin-top:6px; background:#141722; border:1px solid var(--color-border-default); border-radius:10px; padding:12px; color:var(--color-text-primary); }
.selection { background:#141722; padding:18px; border-radius:12px; margin-top:14px; }.selection button { margin:10px 0; }
.neighbor-list span { border:1px solid var(--color-border-default); padding:6px 10px; border-radius:8px; }.neighbor-list strong { color:#f5c518; }
.graph-error { color:#ff8080; } .graph-legend { display:flex; flex-wrap:wrap; align-items:center; gap:6px; color:var(--color-text-secondary); padding-bottom:24px; }
@media(max-width:760px) { .graph-page { padding:18px; }.graph-header,.panel-heading,.detail-heading { align-items:flex-start; flex-direction:column; }.picker-grid { grid-template-columns:1fr; }.graph-panel { padding:16px; }.stats { white-space:normal; }.graph-controls .muted { margin:0; }.path-step { flex:1; min-width:130px; }.path-arrow { display:none; } }
</style>
