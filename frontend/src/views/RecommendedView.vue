<script setup>
import { computed, ref, watch } from 'vue'
import MovieGrid from '../components/MovieGrid.vue'
import { useMoviesStore, genreLabel } from '../stores/movies'
import '../assets/styles/views.css'

const store = useMoviesStore()
const tab = ref('tastes'), genre = ref(''), genres = ref([])
const results = ref([]), reason = ref(''), cold = ref(false), loading = ref(false), error = ref('')
const liked = computed(() => store.ratedMovies.filter(movie => Number(store.ratings[movie.id]) >= 4))
const favorites = computed(() => {
  const counts = {}
  for (const movie of liked.value) for (const name of movie.genres || []) if (name !== 'IMAX') counts[name] = (counts[name]||0)+1
  return Object.entries(counts).sort((a,b) => b[1]-a[1]).slice(0,3).map(([name]) => name)
})
function explain(item) {
  if (tab.value === 'genres') return 'Relacionado con tus géneros favoritos'
  if (!item.seed_movie_id) return ''
  const seed = store.ratedMovies.find(movie => movie.id === item.seed_movie_id)
  return seed ? `Porque te gustó ${seed.title}` : 'Basado en tus valoraciones'
}
let request = 0
async function load() {
  const current = ++request
  loading.value = true; error.value = ''; results.value = []
  try {
    const result = tab.value === 'genres' ? await store.fetchGenresForMe(genre.value) : await store.fetchForMe()
    if (current !== request) return
    results.value = result.items
    cold.value = result.cold_start
    if (tab.value === 'genres') genres.value = result.available_genres || []
    reason.value = result.cold_start
      ? 'Califica algunas películas para recibir recomendaciones más cercanas a tus preferencias.'
      : tab.value === 'genres'
        ? genre.value ? `Relacionado con tu interés por ${genreLabel(genre.value)}.` : 'Relacionado con tus géneros favoritos.'
        : 'Basado en tus valoraciones y en los gustos de otros usuarios.'
  } catch { if (current === request) error.value = 'No pudimos cargar tus recomendaciones.' }
  finally { if (current === request) loading.value = false }
}
watch([tab, genre], load, { immediate: true })
</script>

<template>
  <div class="view for-you">
    <div class="view-heading"><span class="eyebrow">UNA SELECCIÓN SOLO PARA TI</span><h1>Tu cine, a tu manera</h1><p>Descubre películas seleccionadas según tus gustos y valoraciones.</p></div>
    <section class="taste-profile panel">
      <div><span class="eyebrow">TU PERFIL CINEMATOGRÁFICO</span><h2>{{store.ratedMovies.length}} películas calificadas</h2><p v-if="favorites.length">Géneros favoritos: {{favorites.join(', ')}}</p><p v-else>Califica películas para empezar a construir tu perfil.</p></div>
      <div v-if="liked.length" class="liked-sample"><span>Entre tus favoritas</span><strong v-for="movie in liked.slice(0,2)" :key="movie.id">{{movie.title}}</strong></div>
    </section>
    <div class="tabs" role="tablist" aria-label="Recomendaciones personales">
      <button role="tab" :aria-selected="tab==='tastes'" :class="{active:tab==='tastes'}" @click="tab='tastes'">Según tus gustos</button>
      <button role="tab" :aria-selected="tab==='genres'" :class="{active:tab==='genres'}" @click="tab='genres'">Tus géneros</button>
    </div>
    <div v-if="tab==='genres'&&genres.length" class="chips genre-tabs" role="group" aria-label="Mis géneros">
      <button class="chip" :class="{active:!genre}" @click="genre=''">Todos</button>
      <button v-for="name in genres.filter(name=>name!=='IMAX')" :key="name" class="chip" :class="{active:genre===name}" @click="genre=name">{{genreLabel(name)}}</button>
    </div>
    <div v-if="cold" class="empty-panel cold-start"><div><h2>Ayúdanos a conocer tus gustos</h2><p>{{reason}}</p><RouterLink class="btn-primary" to="/app/discover">Explorar y calificar películas</RouterLink></div></div>
    <p v-if="results.length && !cold" class="muted">{{reason}}</p>
    <p v-else-if="results.length && cold" class="muted">Sugerencias populares · todavía no son recomendaciones personalizadas.</p>
    <div v-if="loading" class="skeleton-grid" role="status" aria-label="Cargando recomendaciones"><div v-for="n in 10" :key="n" class="skeleton-card"></div></div>
    <div v-else-if="error" class="empty-panel" role="alert">{{error}} <button class="btn-secondary" @click="load">Reintentar</button></div>
    <MovieGrid v-else-if="results.length" :movies="results" :saved-ids="store.savedIds" :columns="5"
      :explanation="explain"
      @save="store.toggleSave" />
    <div v-else-if="!cold" class="empty-panel">No hay recomendaciones disponibles para esta modalidad. Prueba con otra.</div>
  </div>
</template>

<style scoped>
.for-you { gap: 24px; }.taste-profile { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 24px; padding: 24px; background: linear-gradient(120deg,#281b23,var(--color-bg-surface)); }.taste-profile h2 { margin: 8px 0; }.taste-profile p,.liked-sample span { color: var(--color-text-secondary); font-size: 14px; }.liked-sample { display: grid; align-content: center; gap: 4px; max-width: 300px; }.liked-sample strong { font-size: 14px; }
.tabs { display: flex; gap: 8px; border-bottom: 1px solid var(--color-border-default); }.tabs button { min-height: 48px; padding: 0 18px; border: 0; border-bottom: 2px solid transparent; background: transparent; color: var(--color-text-secondary); }.tabs button.active { color: var(--color-text-primary); border-color: var(--color-brand-primary); font-weight: 700; }
.genre-tabs { flex-wrap: nowrap; overflow-x: auto; }.genre-tabs .chip { flex: none; }
.cold-start { justify-content: flex-start; text-align: left; }.cold-start div { display: grid; justify-items: start; gap: 12px; }.cold-start p { color: var(--color-text-secondary); }.cold-start a { display: inline-flex; align-items: center; }
.skeleton-grid { display: grid; grid-template-columns: repeat(5,1fr); gap: 18px; }.skeleton-card { aspect-ratio: 2/3; border-radius: 12px; background: linear-gradient(100deg,var(--color-bg-surface),var(--color-bg-card),var(--color-bg-surface)); background-size: 200% 100%; animation: pulse 1.6s infinite linear; }@keyframes pulse { to { background-position-x: -200%; } }
@media(max-width:600px) { .skeleton-grid { grid-template-columns: repeat(2,1fr); }.taste-profile { padding: 18px; } }
</style>
