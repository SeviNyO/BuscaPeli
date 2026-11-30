<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import MovieGrid from '../components/MovieGrid.vue'
import MoviePoster from '../components/MoviePoster.vue'
import StarRating from '../components/StarRating.vue'
import NavigationIcon from '../components/NavigationIcon.vue'
import { formatRating, useMoviesStore } from '../stores/movies'
import '../assets/styles/views.css'

const route = useRoute(), router = useRouter(), store = useMoviesStore()
const detail = ref(null), loadingMovie = ref(true), movieError = ref('')
const mode = ref('keyword'), topic = ref(null), topics = ref([])
const items = ref([]), loadingResults = ref(false), resultsError = ref(''), note = ref('')
const tag = ref(''), editing = ref(false)
const movie = computed(() => detail.value?.movie)
const tabs = [
  { id:'keyword', icon:'sparkles', title:'Temáticas similares', description:'Historias y conceptos en común' },
  { id:'genre', icon:'discover', title:'Géneros similares', description:'Categorías cinematográficas compartidas' },
  { id:'community', icon:'recommended', title:'Gustos similares', description:'Lo que disfrutaron otros usuarios' },
]
// Traducciones de etiquetas existentes: el identificador y el filtro siguen
// viniendo de TMDB, no se crean temas nuevos.
const topicLabels = {
  zombie:'Zombis', virus:'Virus', apocalypse:'Apocalipsis', epidemic:'Epidemias',
  'zombie apocalypse':'Apocalipsis zombi', dystopia:'Distopía',
  'end of the world':'Fin del mundo', jerusalem:'Jerusalén',
  'multiple perspectives':'Perspectivas múltiples',
  'new jersey':'Nueva Jersey', 'nuclear weapons':'Armas nucleares',
  'philadelphia, pennsylvania':'Filadelfia, Pensilvania',
}
function topicLabel(name) { return topicLabels[name.toLowerCase()] || name }
let revision = 0, request = 0
const cache = new Map()
const key = () => `${route.params.id}:${mode.value}:${topic.value ?? 'all'}`

async function loadResults() {
  const id = Number(route.params.id)
  if (!id || !movie.value) return
  const current = ++request, currentRevision = revision, cacheKey = key()
  resultsError.value = ''
  if (cache.has(cacheKey)) {
    const result = cache.get(cacheKey)
    items.value = result.items; note.value = result.note || ''
    if (mode.value === 'keyword') topics.value = result.topics || []
    loadingResults.value = false
    return
  }
  loadingResults.value = true; items.value = []
  try {
    const result = await store.fetchRecommendations(id, mode.value, mode.value === 'keyword' ? topic.value : null)
    if (current !== request || currentRevision !== revision) return
    cache.set(cacheKey, result)
    items.value = result.items; note.value = result.note || ''
    if (mode.value === 'keyword') topics.value = result.topics || []
  } catch {
    if (current !== request || currentRevision !== revision) return
    resultsError.value = 'No pudimos cargar estas recomendaciones.'
  } finally { if (current === request && currentRevision === revision) loadingResults.value = false }
}
watch(() => route.params.id, async id => {
  const current = ++revision
  request++; cache.clear(); detail.value = null; topics.value = []; topic.value = null
  mode.value = 'keyword'; items.value = []; loadingMovie.value = true; movieError.value = ''
  try {
    const result = await store.fetchMovie(id)
    if (current !== revision) return
    detail.value = result
    loadResults()
  } catch { if (current === revision) movieError.value = 'No pudimos cargar esta película.' }
  finally { if (current === revision) loadingMovie.value = false }
}, { immediate: true })
watch([mode, topic], () => { if (movie.value) loadResults() })
function selectMode(value) { mode.value = value }
async function addTag() {
  if (!tag.value.trim()) return
  await store.addTag(movie.value.id, tag.value); tag.value = ''; editing.value = false
}
function explanation(item) {
  if (mode.value === 'keyword') return `${item.keyword_score || item.shared_keywords?.length || 0} temas compartidos`
  if (mode.value === 'genre') return `Comparte ${(item.shared_genres || []).join(' y ')}`
  return `${item.recommended_by_users || 0} usuarios de la comunidad la valoraron positivamente`
}
function detailsFor(item) {
  if (mode.value === 'keyword') return `Temas compartidos: ${(item.shared_keywords || []).map(topicLabel).join(', ')}.`
  if (mode.value === 'genre') return `Géneros compartidos: ${(item.shared_genres || []).join(', ')}.`
  return `La calificaron positivamente ${item.recommended_by_users || 0} usuarios de la comunidad seleccionada.`
}
</script>

<template>
  <div class="view detail-view">
    <button class="back" type="button" @click="router.push('/app/home')">← Buscar otra película</button>
    <div v-if="loadingMovie" class="detail-skeleton" role="status" aria-label="Cargando película"><div></div><div></div></div>
    <template v-else-if="movie">
      <section class="movie-hero" :style="detail.backdrop_url?{'--backdrop':`url('${detail.backdrop_url}')`}:{}">
        <MoviePoster :movie="{...movie,poster:detail.poster_url}" class="hero-poster">
          <template #fallback><div class="hero-fallback">{{movie.title}}</div></template>
        </MoviePoster>
        <div class="hero-copy">
          <span class="eyebrow">TU PELÍCULA SELECCIONADA</span>
          <h1>{{movie.title}}</h1>
          <p class="hero-meta"><span>{{movie.year||'—'}}</span><span class="rating-text">★ {{formatRating(movie.rating)}} / 5</span><span>{{movie.rating_count}} calificaciones</span></p>
          <div class="chips"><span v-for="genre in movie.genres.filter(g=>g!=='IMAX')" :key="genre" class="chip outline">{{genre}}</span></div>
          <p class="synopsis">{{detail.overview || 'Sinopsis no disponible.'}}</p>
          <div class="hero-actions">
            <button class="btn-secondary" :aria-pressed="store.savedIds.includes(movie.id)" @click="store.toggleSave(movie)">
              <NavigationIcon name="heart" :class="{filled:store.savedIds.includes(movie.id)}" />{{store.savedIds.includes(movie.id)?'En favoritos':'Guardar en favoritos'}}
            </button>
            <button class="btn-secondary" :aria-pressed="store.watchIds.includes(movie.id)" @click="store.toggleWatch(movie)"><NavigationIcon name="bookmark" />{{store.watchIds.includes(movie.id)?'En pendientes':'Quiero ver'}}</button>
          </div>
          <div class="rate-inline"><span>Tu calificación</span><StarRating :model-value="store.ratings[movie.id]||0" @update:model-value="store.rate(movie.id,$event)" /></div>
        </div>
      </section>
      <section class="recommendation-section">
        <div class="section-heading"><span class="eyebrow">ENCUENTRA TU SIGUIENTE HISTORIA</span><h2>¿Qué tipo de películas buscas?</h2><p>Elige una forma de descubrir películas relacionadas.</p></div>
        <div class="recommendation-tabs" role="tablist" aria-label="Tipo de recomendaciones">
          <button v-for="tab in tabs" :key="tab.id" type="button" role="tab" :id="`tab-${tab.id}`"
            :aria-selected="mode===tab.id" aria-controls="recommendation-panel" :class="{active:mode===tab.id}" @click="selectMode(tab.id)">
            <NavigationIcon :name="tab.icon" /><span><strong>{{tab.title}}</strong><small>{{tab.description}}</small></span>
          </button>
        </div>
        <div id="recommendation-panel" role="tabpanel" :aria-labelledby="`tab-${mode}`">
          <div v-if="mode==='keyword' && topics.length" class="topic-group">
            <p>Explora un tema específico</p>
            <div class="chips topic-chips" role="group" aria-label="Temas de la película">
              <button class="chip" :class="{active:topic===null}" :aria-pressed="topic===null" @click="topic=null">Todos</button>
              <button v-for="item in topics" :key="item.id" class="chip" :class="{active:topic===item.id}" :aria-pressed="topic===item.id" @click="topic=item.id">{{topicLabel(item.name)}}</button>
            </div>
          </div>
          <div v-if="loadingResults" class="skeleton-grid" role="status" aria-label="Cargando recomendaciones"><div v-for="n in 10" :key="n" class="skeleton-card"></div></div>
          <div v-else-if="resultsError" class="empty-panel" role="alert">{{resultsError}} <button class="btn-secondary" @click="loadResults">Reintentar</button></div>
          <MovieGrid v-else-if="items.length" :movies="items" :columns="5" :saved-ids="store.savedIds"
            :explanation="explanation" :details="detailsFor" @save="store.toggleSave" />
          <div v-else class="empty-panel">{{mode==='keyword'?'No encontramos suficientes películas con temas en común.':'No hay recomendaciones disponibles para esta modalidad.'}}</div>
        </div>
      </section>
      <section class="extras panel"><div><h3>Tus etiquetas personales</h3><p class="muted">Solo tú puedes verlas.</p></div><div class="chips"><span v-for="value in store.tags[movie.id]||[]" :key="value" class="chip">{{value}}</span><button class="chip" @click="editing=!editing">+ Añadir etiqueta</button></div><form v-if="editing" class="filter-row" @submit.prevent="addTag"><input v-model="tag" aria-label="Nueva etiqueta" placeholder="Nueva etiqueta" required /><button class="btn-primary">Guardar</button></form></section>
      <RouterLink :to="{path:'/graphs',query:{movie:movie.id,mode}}" class="graph-link">Examinar esta recomendación en el laboratorio de algoritmos →</RouterLink>
    </template>
    <div v-else class="empty-panel" role="alert">{{movieError||'Película no encontrada.'}} <RouterLink to="/app/discover">Volver al catálogo</RouterLink></div>
  </div>
</template>

<style scoped>
.detail-view { gap: 30px; }
.movie-hero { position: relative; isolation: isolate; display: grid; grid-template-columns: 176px minmax(0,1fr); align-items: center; gap: 30px; padding: 26px; border: 1px solid var(--color-border-default); border-radius: 18px; background: linear-gradient(90deg,#14151bed,#14151bdc),var(--backdrop,none) center/cover,var(--color-bg-surface); }
.hero-poster { width: 100%; aspect-ratio: 2/3; border-radius: 10px; overflow: hidden; background: var(--color-bg-card); }
.hero-fallback { display: grid; place-items: center; height: 100%; padding: 16px; text-align: center; }
.hero-copy { display: flex; flex-direction: column; gap: 12px; }
.hero-copy h1 { font-size: clamp(24px,2.5vw,36px); }
.hero-meta,.hero-actions,.rate-inline { display: flex; align-items: center; flex-wrap: wrap; gap: 12px; }
.hero-meta { color: var(--color-text-secondary); font-size: 14px; }
.hero-meta span+span::before { content: '·'; color: var(--color-text-secondary); margin-right: 12px; }
.synopsis { max-width: 780px; font-size: 14px; line-height: 1.6; color: var(--color-text-secondary); display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.hero-actions .btn-secondary { display: inline-flex; align-items: center; gap: 8px; min-height: 42px; padding: 0 14px; font-size: 13px; }
.hero-actions svg { width: 18px; height: 18px; }.hero-actions svg.filled { fill: var(--color-brand-primary); }
.rate-inline { font-size: 13px; color: var(--color-text-secondary); }
.recommendation-section { display: grid; gap: 22px; }
.section-heading { display: grid; gap: 5px; }.section-heading p { color: var(--color-text-secondary); font-size: 14px; }
.recommendation-tabs { display: grid; grid-template-columns: repeat(3,1fr); gap: 12px; }
.recommendation-tabs button { display: flex; align-items: center; gap: 14px; min-height: 74px; padding: 14px; border-radius: 12px; border: 1px solid var(--color-border-default); background: var(--color-bg-surface); color: var(--color-text-primary); text-align: left; transition: border-color .2s,background .2s; }
.recommendation-tabs button.active { border-color: var(--color-brand-primary); background: #321c23; }
.recommendation-tabs svg { flex: none; width: 24px; height: 24px; color: var(--color-brand-hover); }
.recommendation-tabs button span { display: grid; gap: 3px; }.recommendation-tabs small { color: var(--color-text-secondary); font-size: 12px; }
.topic-group { display: grid; gap: 10px; margin-bottom: 22px; }.topic-group p { font-size: 14px; font-weight: 600; }
.topic-chips { max-height: 110px; overflow: auto; }
.skeleton-grid { display: grid; grid-template-columns: repeat(5,1fr); gap: 18px; }
.skeleton-card { aspect-ratio: 2/3; border-radius: 12px; background: linear-gradient(100deg,var(--color-bg-surface),var(--color-bg-card),var(--color-bg-surface)); background-size: 200% 100%; animation: pulse 1.6s infinite linear; }
@keyframes pulse { to { background-position-x: -200%; } }
.extras { display: grid; gap: 14px; }.graph-link { align-self: flex-start; color: var(--color-text-secondary); font-size: 13px; text-decoration: underline; }
.detail-skeleton { display: grid; grid-template-columns: 176px 1fr; gap: 30px; min-height: 290px; padding: 26px; border-radius: 14px; background: var(--color-bg-surface); }.detail-skeleton div { background: var(--color-bg-card); border-radius: 10px; }
@media(max-width:780px) { .recommendation-tabs button { flex-direction: column; align-items: flex-start; } .movie-hero { grid-template-columns: 130px 1fr; gap: 18px; } }
@media(max-width:600px) { .movie-hero { grid-template-columns: 96px 1fr; padding: 16px; align-items: start; } .hero-poster { grid-row: span 2; }.hero-copy h1 { font-size: 21px; }.hero-copy { gap: 7px; }.hero-meta { gap: 5px; }.hero-meta span+span::before { margin-right: 5px; }.synopsis,.hero-actions,.rate-inline,.hero-copy .chips { grid-column: 1 / -1; }.movie-hero .hero-copy { display: contents; }.hero-copy .eyebrow,.hero-copy h1,.hero-copy .hero-meta { grid-column: 2; }.recommendation-tabs { display: flex; overflow-x: auto; scroll-snap-type: x mandatory; }.recommendation-tabs button { min-width: 190px; scroll-snap-align: start; }.skeleton-grid { grid-template-columns: repeat(2,1fr); }.skeleton-card:nth-child(n+5) { display:none; } }
</style>
