<script setup>
import {ref,watch} from 'vue'
import {useRoute,useRouter} from 'vue-router'
import {useMoviesStore, formatRating} from '../stores/movies'
import MoviePoster from '../components/MoviePoster.vue'
import NavigationIcon from '../components/NavigationIcon.vue'
import '../assets/styles/views.css'
const store=useMoviesStore(),route=useRoute(),router=useRouter(),tab=ref('keyword'),movie=ref(null),results=ref([]),note=ref(''),loading=ref(false),failed=ref(false)
let requestId=0
watch([()=>route.params.id,tab],async([id,selected])=>{
  const current=++requestId
  loading.value=true;failed.value=false;results.value=[]
  try { const result=await store.fetchRecommendations(id,selected);if(current!==requestId)return;movie.value=result.movie;results.value=result.items;note.value=result.note||'' }
  catch { if(current!==requestId)return;failed.value=true;results.value=[];note.value='No se pudieron cargar las recomendaciones. Elige otra modalidad o inténtalo de nuevo.' }
  finally { if(current===requestId)loading.value=false }
},{immediate:true})
</script>
<template>
  <div v-if="movie" class="view" :aria-busy="loading">
    <button class="back" @click="router.push(`/app/movies/${movie.id}`)">← Volver al detalle</button>
    <div class="view-heading"><h1>Porque te interesó {{movie.title}}</h1></div>
    <section class="panel movie-row">
      <MoviePoster class="row-poster" :movie="movie"><template #fallback>{{movie.posterTitle}}</template></MoviePoster>
      <div class="row-copy"><h2>{{movie.title}}</h2><div class="chips"><span class="chip outline">{{movie.genre}}</span><span class="chip outline">{{movie.year}}</span></div></div>
    </section>
    <h2>Películas que podrían gustarte</h2>
    <div class="chips" role="group" aria-label="Modalidad de recomendaciones"><button class="chip" :aria-pressed="tab==='keyword'" :class="{active:tab==='keyword'}" @click="tab='keyword'">Por temática</button><button class="chip" :aria-pressed="tab==='genre'" :class="{active:tab==='genre'}" @click="tab='genre'">Por género</button><button class="chip" :aria-pressed="tab==='community'" :class="{active:tab==='community'}" @click="tab='community'">Por comunidad</button></div>
    <div class="row-stack">
      <article v-for="m in results" :key="m.id" class="movie-row">
        <button class="row-poster" :aria-label="`Ver detalles de ${m.title}`" @click="router.push(`/app/movies/${m.id}`)"><MoviePoster class="row-poster-image" :movie="m"><template #fallback>{{m.posterTitle}}</template></MoviePoster></button>
         <div class="row-copy"><RouterLink :to="`/app/movies/${m.id}`"><h3>{{m.title}}</h3></RouterLink><p>{{m.genre}}</p><div class="actions"><span class="rating-text">★ {{formatRating(m.rating)}}</span><span class="muted">{{m.year}}</span></div><p>{{tab==='keyword'?'Temas compartidos: '+(m.shared_keywords||[]).join(', '):tab==='genre'?'Géneros compartidos: '+(m.shared_genres||[]).join(', '):`Recomendada por ${m.recommended_by_users||0} usuarios con gustos similares`}}</p></div>
        <button class="btn-secondary" :aria-label="store.savedIds.includes(m.id)?'Quitar de favoritos':'Agregar a favoritos'" :aria-pressed="store.savedIds.includes(m.id)" @click="store.toggleSave(m)"><NavigationIcon name="heart" class="action-icon" :class="{ filled: store.savedIds.includes(m.id) }" /></button>
      </article>
       <p v-if="loading" class="muted" role="status">Cargando recomendaciones…</p>
       <p v-else-if="!results.length" class="muted" :role="failed?'alert':'status'">{{note||'No hay recomendaciones para mostrar.'}}</p>
    </div>
  </div>
   <div v-else class="view"><h1>{{loading?'Cargando película…':failed?'No se pudo cargar la película':'Película no encontrada'}}</h1><RouterLink to="/app/discover">Volver al catálogo</RouterLink></div>
</template>

<style scoped>
.row-poster { overflow: hidden; padding: 0; color: white; border: 0; }
.row-poster-image { width: 100%; height: 100%; }
.action-icon { width:20px; height:20px; }
.action-icon.filled { fill:var(--color-brand-primary); }
</style>
