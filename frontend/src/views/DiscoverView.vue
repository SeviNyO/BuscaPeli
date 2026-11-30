<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import MovieGrid from '../components/MovieGrid.vue'
import NavigationIcon from '../components/NavigationIcon.vue'
import { searchMovies } from '../api/movies'
import { mapMovie, useMoviesStore } from '../stores/movies'
import '../assets/styles/views.css'

const genres = ['Todos', 'Acción', 'Aventura', 'Animación', 'Comedia', 'Crimen', 'Drama', 'Fantasía', 'Terror', 'Ciencia ficción', 'Romance', 'Documental', 'Familia', 'Cine negro', 'Música', 'Misterio', 'Suspenso', 'Guerra', 'Western']
const route = useRoute(), store = useMoviesStore()
const query = ref(''), genre = ref('Todos'), year = ref(''), sort = ref('popular')
const page = ref(1), total = ref(0), results = ref([]), loading = ref(false), error = ref('')
let timer, request = 0
const activeFilters = computed(() => [query.value.trim() && `Título: ${query.value.trim()}`, genre.value !== 'Todos' && genre.value, year.value && `Año: ${year.value}`].filter(Boolean))
function reset() { query.value=''; genre.value='Todos'; year.value=''; sort.value='popular' }
async function load(append = false) {
  const current = ++request
  loading.value = true; error.value = ''
  try {
    const result = await searchMovies({
      search: query.value.trim() || undefined, genre: genre.value === 'Todos' ? undefined : genre.value,
      year: year.value || undefined, sort: sort.value, page: append ? page.value + 1 : 1, pageSize: 30,
    })
    if (current !== request) return
    results.value = append ? [...results.value, ...result.items.map(mapMovie)] : result.items.map(mapMovie)
    total.value = result.total
    page.value = append ? page.value + 1 : 1
  } catch { if (current === request) error.value = 'No pudimos cargar el catálogo.' }
  finally { if (current === request) loading.value = false }
}
watch(() => route.query, value => { query.value = String(value.search || ''); genre.value = genres.includes(value.genre) ? value.genre : 'Todos' }, { immediate: true })
watch([query, genre, year, sort], () => { clearTimeout(timer); request++; timer = setTimeout(() => load(), query.value ? 300 : 0) }, { immediate: true })
onBeforeUnmount(() => { clearTimeout(timer); request++ })
</script>

<template>
  <div class="view discover-view">
    <div class="view-heading"><span class="eyebrow">EL CATÁLOGO, A TU RITMO</span><h1>Descubre películas</h1><p>Explora nuestro catálogo y encuentra algo nuevo para ver.</p></div>
    <section class="filters panel" aria-label="Filtros del catálogo">
      <div class="filter-row">
        <label class="discover-search"><span class="sr-only">Buscar por título</span><NavigationIcon name="search" class="discover-search-icon" /><input v-model="query" placeholder="Buscar por título…" /></label>
        <label class="year-filter"><span class="sr-only">Año de estreno</span><input v-model="year" type="number" min="1880" max="2100" placeholder="Año de estreno" /></label>
        <label class="sort-filter"><span class="sr-only">Ordenar por</span><select v-model="sort"><option value="popular">Más calificadas</option><option value="top_rated">Mayor valoración</option><option value="title">Título</option></select></label>
        <button type="button" class="btn-secondary clear" @click="reset">Limpiar filtros</button>
      </div>
      <div class="chips genre-chips" role="group" aria-label="Filtrar por género">
        <button v-for="name in genres" :key="name" type="button" class="chip" :class="{active:genre===name}" :aria-pressed="genre===name" @click="genre=name">{{name}}</button>
      </div>
    </section>
    <div class="results-heading"><p role="status">{{loading && !results.length?'Buscando películas…':`${total} películas encontradas`}}</p><div v-if="activeFilters.length" class="chips"><span v-for="filter in activeFilters" :key="filter" class="chip outline">{{filter}}</span></div></div>
    <div v-if="loading && !results.length" class="skeleton-grid" role="status" aria-label="Cargando catálogo"><div v-for="n in 10" :key="n" class="skeleton-card"></div></div>
    <div v-else-if="error && !results.length" class="empty-panel" role="alert">{{error}} <button class="btn-secondary" @click="load()">Reintentar</button></div>
    <MovieGrid v-else-if="results.length" :movies="results" :saved-ids="store.savedIds" :columns="5" @save="store.toggleSave" />
    <div v-else class="empty-panel">No encontramos películas con esos filtros. <button class="btn-secondary" @click="reset">Limpiar filtros</button></div>
    <button v-if="results.length<total" class="btn-secondary center-button" :disabled="loading" @click="load(true)">{{loading?'Cargando…':'Cargar más películas'}}</button>
    <p v-if="error && results.length" class="error" role="alert">{{error}} <button class="btn-secondary" @click="load(true)">Reintentar</button></p>
  </div>
</template>

<style scoped>
.discover-view { gap: 24px; }
.filters { gap: 18px; }.filter-row { flex-wrap: wrap; }
.discover-search { position: relative; flex: 2; min-width: 220px; }.discover-search-icon { position: absolute; top: 50%; left: 15px; transform: translateY(-50%); width: 19px; height: 19px; color: var(--color-text-secondary); }.discover-search input { padding-left: 44px; }
.year-filter { flex: 1; min-width: 130px; }.sort-filter { flex: 1; min-width: 170px; }.sort-filter select { width: 100%; height: 52px; }.clear { min-height: 52px; }
.genre-chips { max-height: 94px; overflow-y: auto; }.results-heading { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; color: var(--color-text-secondary); }
.skeleton-grid { display: grid; grid-template-columns: repeat(5,1fr); gap: 18px; }.skeleton-card { aspect-ratio: 2/3; border-radius: 12px; background: linear-gradient(100deg,var(--color-bg-surface),var(--color-bg-card),var(--color-bg-surface)); background-size: 200% 100%; animation: pulse 1.6s infinite linear; }@keyframes pulse { to { background-position-x: -200%; } }
@media(max-width:600px) { .genre-chips { flex-wrap: nowrap; overflow-x: auto; overflow-y: hidden; max-height: none; padding-bottom: 8px; }.genre-chips .chip { flex: none; }.filter-row>* { width: 100%; }.skeleton-grid { grid-template-columns: repeat(2,1fr); } }
</style>
