<script setup>
import { computed } from 'vue'

const props = defineProps({ merge: { type: Object, required: true } })
const short = title => title?.length > 19 ? `${title.slice(0, 18)}…` : title
const left = computed(() => props.merge.cards.slice(0, props.merge.middle))
const right = computed(() => props.merge.cards.slice(props.merge.middle))
const display = value => typeof value === 'number' ? Number(value.toFixed(2)) : value ?? '—'
const phaseName = computed(() => ({
  input: 'Subarreglo real, orden original', single: 'Subarreglos de un elemento',
  compare: 'Comparación real', combine: 'Sublista combinada',
  result: 'Orden final de la simulación',
})[props.merge.phase])
</script>

<template>
  <div class="merge-scene">
    <div class="sort-rules"><strong>Orden real</strong><span>{{merge.criterion}}</span></div>
    <template v-if="merge.phase === 'split'">
      <div class="array-row"><span class="row-label">Antes de dividir</span>
        <div v-for="(card,index) in merge.cards" :key="index" class="array-block">
          <strong :title="card.title">{{short(card.title)}}</strong>
          <b>{{display(card.values?.[0])}} <small>{{merge.labels[0]}}</small></b>
          <span v-for="(value, position) in card.values?.slice(1)" :key="position">
            {{merge.labels[position + 1]}}: {{display(value)}}</span>
        </div>
      </div>
      <div class="branch">↙ <span>Dividir</span> ↘</div>
      <div class="halves">
        <div><span class="row-label">Mitad izquierda</span><div class="array-row">
          <div v-for="(card,index) in left" :key="index" class="array-block left">
            <strong :title="card.title">{{short(card.title)}}</strong>
            <b>{{display(card.values?.[0])}} <small>{{merge.labels[0]}}</small></b>
            <span v-for="(value, position) in card.values?.slice(1)" :key="position">
              {{merge.labels[position + 1]}}: {{display(value)}}</span>
          </div></div></div>
        <div><span class="row-label">Mitad derecha</span><div class="array-row">
          <div v-for="(card,index) in right" :key="index" class="array-block right">
            <strong :title="card.title">{{short(card.title)}}</strong>
            <b>{{display(card.values?.[0])}} <small>{{merge.labels[0]}}</small></b>
            <span v-for="(value, position) in card.values?.slice(1)" :key="position">
              {{merge.labels[position + 1]}}: {{display(value)}}</span>
          </div></div></div>
      </div>
    </template>
    <template v-else>
      <span class="row-label">{{phaseName}}</span>
      <div class="array-row" :class="{singles: merge.phase === 'single'}">
        <div v-for="(card,index) in merge.cards" :key="`${card.id}-${index}`" class="array-block"
          :class="{compared:merge.phase === 'compare', winner:merge.phase === 'compare' && merge.winner === index,
            left:merge.phase === 'single' && index < Math.floor(merge.cards.length / 2),
            right:merge.phase === 'single' && index >= Math.floor(merge.cards.length / 2),
            ordered: merge.phase === 'result'}">
          <strong :title="card.title">{{short(card.title)}}</strong>
          <b>{{display(card.values?.[0])}} <small>{{merge.labels[0]}}</small></b>
          <span v-for="(value, position) in card.values?.slice(1)" :key="position">
            {{merge.labels[position + 1]}}: {{display(value)}}</span>
        </div>
      </div>
      <div v-if="merge.phase === 'compare' && merge.comparison" class="comparison">
        <strong>{{merge.comparison}}</strong>
        <span>Prioridad: {{merge.cards[merge.winner]?.title}}</span>
      </div>
      <div v-if="merge.phase === 'combine'" class="merge-arrow">
        ↑ Se eligió la clave prioritaria de cada sublista según la regla ↑
      </div>
      <div v-if="merge.phase === 'result'" class="merge-arrow">
        El orden mostrado es el real del recomendador para las películas de la simulación.
      </div>
    </template>
  </div>
</template>

<style scoped>
.merge-scene { width: 100%; display: grid; gap: 20px; align-content: center; }
.sort-rules { display: flex; gap: 14px; align-items: baseline; flex-wrap: wrap; padding: 12px 16px;
  justify-content: center; text-align: center; background: #273948; border-radius: 12px;
  font-size: 16px; color: #dfeefd; }
.sort-rules strong { color: #f3d17d; }
.row-label { display: block; text-align: center; color: #b8d2e7; font-weight: 750; font-size: 17px; margin-bottom: 7px; }
.array-row { display: flex; flex-wrap: nowrap; align-items: stretch; justify-content: safe center;
  gap: 6px; width: 100%; overflow-x: auto; padding: 5px 0 12px; }
.array-block { flex: 1 0 96px; min-width: 96px; max-width: 190px; min-height: 116px; display: grid;
  align-content: start; gap: 5px; text-align: center; border: 2px solid #7288a2; border-radius: 11px;
  background: #24384a; padding: 10px; transition: transform .25s, background .25s, border-color .25s; }
.array-block strong { font-size: 15px; line-height: 1.25; overflow-wrap: anywhere; min-height: 38px; }
.array-block b { color: #f6d879; font-size: 28px; white-space: nowrap; }
.array-block b small { color: #d8e7f5; font-size: 12px; }
.array-block span { color: #c5d9e9; font-size: 13px; white-space: nowrap; }
.array-block.left { border-color: #69adff; background: #213b57; }
.array-block.right { border-color: #c4a2ff; background: #3c3152; }
.array-block.compared { border-color: #f6d879; background: #4a3f29; }
.array-block.winner,.array-block.ordered { border-color: #8ce2aa; background: #244c3b; }
.singles { gap: 15px; }.singles .array-block { flex-grow: 0; }
.branch { display: flex; justify-content: center; gap: 30px; color: #f6d879;
  font-size: 36px; font-weight: 700; }
.branch span { font-size: 17px; align-self: center; }
.halves { display: grid; grid-template-columns: 1fr 1fr; gap: 15px; min-width: 0; }
.halves > div { min-width: 0; }
.comparison { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 10px;
  text-align: center; padding: 14px 20px; border-radius: 11px; background: #4b4029; color: #fff; }
.comparison strong { font-size: 25px; }
.comparison span { font-size: 16px; }
.merge-arrow { text-align: center; color: #c3e9d0; font-size: 16px; font-weight: 650; }
@media(max-width:700px) { .halves { grid-template-columns: 1fr; } }
@media(prefers-reduced-motion:reduce) { .array-block { transition: none; } }
</style>
