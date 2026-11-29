<script setup>
import { ref, watch } from 'vue'
import MovieGrid from '../components/MovieGrid.vue'
import { useMoviesStore } from '../stores/movies'
import { genreLabel } from '../stores/movies'
import '../assets/styles/views.css'

const store = useMoviesStore()
const tab = ref('Para ti')
const genre = ref('')
const genres = ref([])
const results = ref([])
const reason = ref('')
let request = 0

async function load() {
  const current = ++request
  try {
    if (tab.value === 'Por género') {
      const result = await store.fetchGenresForMe(genre.value)
      if (current !== request) return
      results.value = result.items
      genres.value = result.available_genres
      reason.value = result.cold_start
        ? 'Califica películas con 4 estrellas o más para recibir recomendaciones por género.'
        : genre.value
          ? `Películas del género ${genreLabel(genre.value)} que coincide con tus películas favoritas.`
          : 'Combinamos los géneros de todas las películas que calificaste con 4 estrellas o más. No repetimos películas que ya calificaste.'
    } else {
      const result = await store.fetchForMe()
      if (current !== request) return
      results.value = result.items
      reason.value = result.cold_start
        ? 'Califica películas con 4 estrellas o más para conocerte mejor. Mientras tanto, te mostramos las más populares.'
        : 'Basadas en películas que te gustaron y en lo que disfrutaron otros usuarios con gustos similares.'
    }
  } catch (error) { if (current === request) { results.value = []; reason.value = error.message } }
}

watch([tab, genre], load, { immediate: true })
</script>

<template>
  <div class="view">
    <div class="view-heading"><h1>Recomendadas para ti</h1><p>Descubre películas seleccionadas según tus gustos y calificaciones.</p></div>
    <div class="chips"><button v-for="item in ['Para ti', 'Por género']" :key="item" class="chip" :class="{ active: tab === item }" @click="tab = item">{{ item }}</button></div>
    <div v-if="tab === 'Por género' && genres.length" class="chips" role="group" aria-label="Filtrar recomendaciones por género">
      <button class="chip" :class="{ active: !genre }" @click="genre = ''">Todos mis géneros</button>
      <button v-for="name in genres" :key="name" class="chip" :class="{ active: genre === name }" @click="genre = name">{{ genreLabel(name) }}</button>
    </div>
    <p class="muted">{{ reason }}</p>
    <MovieGrid :movies="results" :saved-ids="store.savedIds" size="M" :columns="5" @save="store.toggleSave" />
    <p v-if="!results.length" class="muted">Todavía no hay recomendaciones para mostrar.</p>
  </div>
</template>
