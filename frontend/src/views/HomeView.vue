<script setup>
import { onMounted, ref } from 'vue'
import MovieGrid from '../components/MovieGrid.vue'
import MovieSearch from '../components/MovieSearch.vue'
import { useMoviesStore } from '../stores/movies'
import '../assets/styles/views.css'

const store = useMoviesStore()
const starters = ref([])
const loading = ref(true)
const error = ref(false)
async function load() {
  loading.value = true; error.value = false
  try { starters.value = await store.fetchPopular(5) }
  catch { error.value = true }
  finally { loading.value = false }
}
onMounted(load)
</script>

<template>
  <div class="view home-view">
    <section class="search-hero">
      <span class="eyebrow">TU PRÓXIMA HISTORIA EMPIEZA AQUÍ</span>
      <h1>Encuentra tu próxima película favorita</h1>
      <p>Busca una película que te haya gustado y descubre otras relacionadas con su historia, género o los gustos de otros usuarios.</p>
      <MovieSearch large />
      <RouterLink to="/app/discover" class="explore-link">¿No tienes una película en mente? Explora nuestro catálogo <span aria-hidden="true">→</span></RouterLink>
    </section>
    <section class="starter-section">
      <div class="section-heading"><span class="eyebrow">EL PRIMER PASO</span><h2>¿No sabes qué buscar?</h2><p>Prueba con alguna de estas películas y descubre adónde te llevan.</p></div>
      <div v-if="loading" class="skeleton-grid" aria-label="Cargando películas" role="status"><div v-for="n in 5" :key="n" class="skeleton-card"></div></div>
      <MovieGrid v-else-if="starters.length" :movies="starters" :saved-ids="store.savedIds" @save="store.toggleSave" />
      <div v-else-if="error" class="empty-panel" role="alert">No pudimos cargar las películas. <button class="btn-secondary" @click="load">Reintentar</button></div>
    </section>
  </div>
</template>

<style scoped>
.home-view { gap: 52px; }
.search-hero { position: relative; isolation: isolate; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 20px; min-height: 410px; padding: 48px 28px; text-align: center; border: 1px solid var(--color-border-default); border-radius: 20px; overflow: visible; background: radial-gradient(ellipse at 72% 25%,#4b141d 0,transparent 47%),linear-gradient(120deg,#19171d,#111217 68%); }
.search-hero h1 { font-size: clamp(30px,4vw,50px); max-width: 760px; line-height: 1.15; letter-spacing: -.035em; }
.search-hero p { max-width: 650px; color: var(--color-text-secondary); }
.eyebrow { color: #ff535d; font-size: 12px; font-weight: 700; letter-spacing: .15em; }
.explore-link { color: var(--color-text-secondary); font-size: 14px; text-decoration: underline; text-underline-offset: 4px; }
.explore-link:hover { color: var(--color-text-primary); }
.starter-section { display: grid; gap: 24px; }
.section-heading { display: grid; gap: 6px; }
.section-heading p { color: var(--color-text-secondary); }
.skeleton-grid { display: grid; grid-template-columns: repeat(5,1fr); gap: 18px; }
.skeleton-card { aspect-ratio: 2/3; border-radius: 12px; background: linear-gradient(100deg,var(--color-bg-surface),var(--color-bg-card),var(--color-bg-surface)); background-size: 200% 100%; animation: pulse 1.6s infinite linear; }
@keyframes pulse { to { background-position-x: -200%; } }
@media(max-width:600px) { .search-hero { min-height: 430px; padding: 36px 18px; } .skeleton-grid { grid-template-columns: repeat(2,1fr); } .skeleton-card:nth-child(n+5) { display: none; } }
</style>
