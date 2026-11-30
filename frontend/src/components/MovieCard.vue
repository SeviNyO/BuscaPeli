<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import MoviePoster from './MoviePoster.vue'
import NavigationIcon from './NavigationIcon.vue'
import StarRating from './StarRating.vue'
import { formatRating } from '../stores/movies'

const props = defineProps({
  movie: { type: Object, required: true },
  size: { type: String, default: 'M' },
  saved: { type: Boolean, default: false },
  explanation: { type: String, default: '' },
  details: { type: String, default: '' },
  rateable: { type: Boolean, default: false },
  userRating: { type: Number, default: 0 },
})
const emit = defineEmits(['save', 'rate'])
const router = useRouter()
const whyOpen = ref(false)
const id = computed(() => props.movie.id ?? props.movie.movie_id)
const genre = computed(() => (props.movie.genres || []).find(name => name !== 'IMAX') || props.movie.genre || '')
function openMovie() { router.push(`/app/movies/${id.value}`) }
</script>

<template>
  <article class="movie-card">
    <div class="poster-wrap">
      <MoviePoster :movie="movie" class="poster">
        <template #fallback><div class="poster-fallback"><span>BUSCA<span>PELI</span></span><strong>{{ movie.title }}</strong></div></template>
      </MoviePoster>
      <button type="button" class="poster-link" :aria-label="`Ver detalles de ${movie.title}`" @click="openMovie"></button>
      <button type="button" class="save-button" :class="{saved}" :aria-label="saved?'Quitar de favoritos':'Agregar a favoritos'"
        :aria-pressed="saved" @click.stop="emit('save',movie)"><NavigationIcon name="heart" /></button>
    </div>
    <button type="button" class="movie-title" @click="openMovie">{{movie.title}}</button>
    <p class="metadata"><span class="star">★</span> {{formatRating(movie.average_rating ?? movie.rating)}} <span class="sep">·</span> {{movie.year || '—'}}<span v-if="genre" class="genre"> · {{genre}}</span></p>
    <p v-if="explanation" class="explanation">{{explanation}}</p>
    <div v-if="details" class="why">
      <button type="button" :aria-expanded="whyOpen" @click="whyOpen=!whyOpen">¿Por qué esta recomendación?</button>
      <p v-if="whyOpen">{{details}}</p>
    </div>
    <div v-if="rateable" class="rate-card"><span>Tu calificación</span><StarRating :model-value="userRating" @update:model-value="emit('rate',$event)" /><button type="button" class="remove-rating" @click="emit('rate',0)">Quitar calificación</button></div>
  </article>
</template>

<style scoped>
.movie-card { min-width: 0; display: flex; flex-direction: column; gap: 8px; }
.poster-wrap { position: relative; width: 100%; aspect-ratio: 2/3; border-radius: 12px; overflow: hidden; background: var(--color-bg-card); border: 1px solid var(--color-border-default); transition: transform .22s ease,border-color .22s ease,box-shadow .22s ease; }
.movie-card:hover .poster-wrap { transform: translateY(-3px) scale(1.015); border-color: var(--color-brand-primary); box-shadow: 0 16px 28px #0007; }
.poster { height: 100%; width: 100%; }
.poster-fallback { height: 100%; display: flex; align-items: center; justify-content: space-between; flex-direction: column; padding: 25% 12px 15%; text-align: center; background: linear-gradient(145deg,#28202a,#161720 70%); }
.poster-fallback > span { font-size: 11px; letter-spacing: .1em; font-weight: 800; }
.poster-fallback > span span { color: var(--color-brand-primary); }
.poster-fallback strong { font-size: clamp(12px,1.5vw,19px); line-height: 1.25; overflow-wrap: anywhere; }
.poster-link { position: absolute; inset: 0; width: 100%; border: 0; background: transparent; }
.save-button { position: absolute; right: 8px; top: 8px; z-index: 2; display: grid; place-items: center; width: 44px; height: 44px; background: #111217d9; color: white; border: 1px solid #ffffff40; border-radius: 50%; }
.save-button:hover,.save-button.saved { background: var(--color-brand-primary); }
.save-button svg { width: 21px; height: 21px; }
.save-button.saved svg { fill: white; }
.movie-title { padding: 0; width: 100%; border: 0; background: transparent; color: var(--color-text-primary); font-size: 15px; font-weight: 650; line-height: 1.35; text-align: left; }
.movie-title:hover { text-decoration: underline; }
.metadata { color: var(--color-text-secondary); font-size: 13px; line-height: 1.4; }
.star { color: var(--color-star); } .sep { padding: 0 2px; }
.explanation { font-size: 13px; color: var(--color-text-secondary); line-height: 1.4; }
.why button { padding: 0; background: transparent; color: #f3a1a6; border: 0; font-size: 12px; text-align: left; text-decoration: underline; text-underline-offset: 3px; }
.why p { margin-top: 7px; font-size: 13px; color: var(--color-text-secondary); }
.rate-card { display: grid; gap: 5px; font-size: 12px; color: var(--color-text-secondary); }.remove-rating { justify-self: start; padding: 0; border: 0; color: var(--color-text-secondary); background: transparent; font-size: 12px; text-decoration: underline; }
</style>
