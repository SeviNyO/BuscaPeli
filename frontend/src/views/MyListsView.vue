<script setup>
import { ref, computed } from 'vue'
import MovieGrid from '../components/MovieGrid.vue'
import NavigationIcon from '../components/NavigationIcon.vue'
import { useMoviesStore } from '../stores/movies'
import '../assets/styles/views.css'

const store = useMoviesStore()
const active = ref('Favoritos')
const query = ref('')
const lists = computed(() => [
  { name: 'Favoritos', icon: 'heart', items: store.favorites },
  { name: 'Calificadas', icon: 'recommended', items: store.ratedMovies },
  { name: 'Quiero ver', icon: 'bookmark', items: store.watchlist },
])
const current = computed(() => lists.value.find(list => list.name === active.value))
const results = computed(() => current.value.items.filter(movie => movie.title.toLocaleLowerCase().includes(query.value.trim().toLocaleLowerCase())))
</script>

<template>
  <div class="view lists-view">
    <div class="view-heading"><span class="eyebrow">TU COLECCIÓN PERSONAL</span><h1>Mis listas</h1><p>Organiza las películas que forman parte de tu experiencia cinematográfica.</p></div>
    <div class="list-tabs" role="tablist" aria-label="Mis colecciones">
      <button v-for="list in lists" :key="list.name" role="tab" :aria-selected="active===list.name" :class="{active:active===list.name}" @click="active=list.name;query=''">
        <NavigationIcon :name="list.icon" /><span>{{list.name}}</span><small>{{list.items.length}}</small>
      </button>
    </div>
    <div class="list-heading"><div><h2>{{active}}</h2><p class="muted">{{current.items.length}} películas</p></div><label v-if="current.items.length>8" class="list-search"><span class="sr-only">Buscar en {{active}}</span><input v-model="query" placeholder="Buscar en esta lista…" /></label></div>
    <MovieGrid v-if="results.length" :movies="results" :saved-ids="store.savedIds" :columns="5" :rateable="active==='Calificadas'" :ratings="store.ratings" @save="store.toggleSave" @rate="store.rate" />
    <div v-else class="empty-panel"><span>{{query?'No encontramos películas en esta lista.':active==='Favoritos'?'Todavía no tienes películas favoritas.':active==='Calificadas'?'Todavía no has calificado películas.':'Todavía no tienes películas pendientes.'}}</span><RouterLink class="btn-secondary" to="/app/discover">Explorar catálogo</RouterLink></div>
  </div>
</template>

<style scoped>
.lists-view { gap: 26px; }.list-tabs { display: grid; grid-template-columns: repeat(3,1fr); gap: 12px; }.list-tabs button { display: flex; align-items: center; gap: 12px; min-height: 72px; padding: 16px; background: var(--color-bg-surface); color: var(--color-text-primary); border: 1px solid var(--color-border-default); border-radius: 12px; text-align: left; }.list-tabs button.active { border-color: var(--color-brand-primary); background: #321c23; }.list-tabs svg { width: 22px; height: 22px; color: var(--color-brand-hover); }.list-tabs small { margin-left: auto; color: var(--color-text-secondary); }.list-heading { display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }.list-search input { min-height: 44px; }.empty-panel a { display: inline-flex; align-items: center; }
@media(max-width:600px) { .list-tabs { gap: 6px; }.list-tabs button { flex-direction: column; gap: 3px; min-height: 80px; padding: 8px 4px; font-size: 12px; }.list-tabs small { margin: 0; } }
</style>
