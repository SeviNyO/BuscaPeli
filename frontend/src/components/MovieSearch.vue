<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { searchMovies } from '../api/movies'
import { mapMovie } from '../stores/movies'
import MoviePoster from './MoviePoster.vue'
import NavigationIcon from './NavigationIcon.vue'

defineProps({ large: Boolean })
const router = useRouter()
const query = ref('')
const items = ref([])
const open = ref(false)
const busy = ref(false)
const active = ref(-1)
const box = ref(null)
let timer, request = 0
watch(query, value => {
  clearTimeout(timer)
  const current = ++request
  const term = value.trim()
  active.value = -1
  items.value = []
  open.value = term.length >= 2
  busy.value = open.value
  if (!open.value) return
  timer = setTimeout(async () => {
    try {
      const result = await searchMovies({ search: term, sort: 'popular', pageSize: 6 })
      if (current === request) items.value = result.items
    } catch { if (current === request) items.value = [] }
    finally { if (current === request) busy.value = false }
  }, 250)
})
function select(movie) {
  query.value = ''
  open.value = false
  router.push(`/app/movies/${movie.movie_id}`)
}
function submit() {
  if (active.value >= 0 && items.value[active.value]) return select(items.value[active.value])
  if (!query.value.trim()) return
  open.value = false
  router.push({ path: '/app/discover', query: { search: query.value.trim() } })
}
function onOutside(event) { if (!box.value?.contains(event.target)) open.value = false }
document.addEventListener('pointerdown', onOutside)
onBeforeUnmount(() => { clearTimeout(timer); request++; document.removeEventListener('pointerdown', onOutside) })
</script>

<template>
  <div ref="box" class="movie-search" :class="{large}">
    <form class="search-field" role="search" @submit.prevent="submit">
      <NavigationIcon name="search" class="search-icon" />
      <input v-model="query" type="search" aria-label="Buscar películas por título"
        aria-autocomplete="list" :aria-expanded="open" aria-controls="movie-search-results"
        placeholder="Busca una película en específico..." autocomplete="off"
        @focus="open=query.trim().length>=2"
        @keydown.down.prevent="active=(active+1)%Math.max(1,items.length)"
        @keydown.up.prevent="active=(active-1+items.length)%Math.max(1,items.length)"
        @keydown.esc="open=false" />
      <button v-if="large" class="btn-primary" type="submit">Buscar</button>
    </form>
    <div v-if="open" id="movie-search-results" class="search-results" role="listbox">
      <p v-if="busy" class="search-status" role="status">Buscando películas…</p>
      <button v-for="(movie,index) in items" :key="movie.movie_id" type="button" role="option"
        :aria-selected="active===index" class="search-result" :class="{selected:active===index}" @click="select(movie)">
        <MoviePoster :movie="mapMovie(movie)" class="search-thumb"><template #fallback><span class="thumb-fallback">BP</span></template></MoviePoster>
        <span><strong>{{movie.title}}</strong><small>{{movie.year||'Año no disponible'}}</small></span>
      </button>
      <p v-if="!busy&&!items.length" class="search-status">No encontramos películas con ese título.</p>
      <button v-if="query.trim()" class="search-all" type="button" @click="submit">Ver resultados en Descubrir →</button>
    </div>
  </div>
</template>

<style scoped>
.movie-search { width: min(100%, 480px); position: relative; z-index: 10; }
.movie-search.large { width: min(100%, 680px); }
.search-field { display: flex; align-items: center; gap: 12px; padding: 5px 5px 5px 16px; min-height: 52px; border: 1px solid var(--color-border-default); border-radius: 12px; background: var(--color-bg-surface); }
.search-field:focus-within { border-color: var(--color-brand-hover); }
.search-field input { border: 0; background: transparent; min-height: 42px; padding: 0; min-width: 0; flex: 1; }
.search-field input:focus-visible { outline: 0; }
.search-icon { width: 20px; height: 20px; flex: none; color: var(--color-text-secondary); }
.search-field .btn-primary { min-height: 44px; padding: 0 22px; }
.large .search-field { min-height: 68px; }
.search-results { position: absolute; top: calc(100% + 8px); left: 0; right: 0; z-index: 50; max-height: 430px; overflow: auto; border: 1px solid var(--color-border-default); border-radius: 12px; padding: 6px; background: var(--color-bg-card); box-shadow: 0 24px 60px #000b; text-align: left; }
.search-result { display: flex; align-items: center; gap: 14px; width: 100%; min-height: 64px; padding: 6px 10px; border: 0; border-radius: 8px; text-align: left; color: var(--color-text-primary); background: transparent; }
.search-result:hover,.search-result.selected { background: #34313a; }
.search-result span { display: flex; flex-direction: column; min-width: 0; }
.search-result small { color: var(--color-text-secondary); }
.search-thumb { flex: none; width: 36px; height: 52px; overflow: hidden; border-radius: 4px; background: var(--color-bg-app); }
.thumb-fallback { display: grid; place-items: center; height: 100%; font-size: 11px; }
.search-status { padding: 12px; color: var(--color-text-secondary); }
.search-all { width: 100%; min-height: 44px; border: 0; border-top: 1px solid var(--color-border-default); color: var(--color-text-primary); text-align: left; background: transparent; padding: 8px 12px; }
@media(max-width:600px) { .large .search-field { flex-wrap: wrap; } .large .search-field .btn-primary { width: 100%; } }
</style>
