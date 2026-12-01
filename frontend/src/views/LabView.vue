<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { labLayout } from '../api/lab'
import LabScene from '../components/lab/LabScene.vue'
import { buildDemoSteps, demoLayoutGraphs } from './labDemo'

const route = useRoute()
const tabs = [
  { id: 'preparation', title: 'Preparación', color: '#69adff' },
  { id: 'keyword', title: 'Temáticas', color: '#62ded0' },
  { id: 'genre', title: 'Géneros', color: '#b994ff' },
  { id: 'community', title: 'Comunidad', color: '#f4747e' },
]
const currentTab = ref('preparation')
const layouts = ref({})
const index = ref(0)
const loading = ref(false)
let layoutId = 0

const tab = computed(() => tabs.find(item => item.id === currentTab.value))
const steps = computed(() => buildDemoSteps(currentTab.value))
const step = computed(() => steps.value[index.value])
const stages = computed(() => steps.value.reduce((items, item, position) => {
  if (!items.some(stage => stage.name === item.stage))
    items.push({ name: item.stage, title: item.stageLabel || item.algorithm, position })
  return items
}, []))
const stageIndex = computed(() => stages.value.findIndex(stage => stage.name === step.value?.stage))
const positionInStage = computed(() => steps.value.slice(0, index.value + 1)
  .filter(item => item.stage === step.value?.stage).length)
const stageLength = computed(() => steps.value.filter(item => item.stage === step.value?.stage).length)
const finished = computed(() => index.value >= steps.value.length - 1)

function move(amount) {
  index.value = Math.max(0, Math.min(steps.value.length - 1, index.value + amount))
}
async function prepareLayouts() {
  const request = ++layoutId
  const graphs = demoLayoutGraphs(steps.value)
  if (!graphs.length) { layouts.value = {}; return }
  loading.value = true
  try {
    const response = await labLayout({ graphs })
    if (request === layoutId) layouts.value = response.layouts || {}
  } catch {
    if (request === layoutId) layouts.value = {}
  } finally {
    if (request === layoutId) loading.value = false
  }
}
watch(currentTab, () => { index.value = 0; prepareLayouts() })
onMounted(() => {
  if (['keyword', 'genre', 'community'].includes(route.query.mode))
    currentTab.value = route.query.mode
  prepareLayouts()
})
</script>

<template>
  <main class="lab-page" :style="{ '--lab-accent': tab.color }">
    <header class="lab-header">
      <div><span class="eyebrow">BUSCAPELI / DEMOSTRACIÓN INTERACTIVA</span>
        <h1>Laboratorio de algoritmos</h1>
        <p>Una decisión visual por paso. Datos didácticos fijos y resultados coherentes en todo el recorrido.</p>
      </div>
      <RouterLink to="/app/home" class="back-link">Volver a BuscaPeli</RouterLink>
    </header>
    <nav class="tabs" aria-label="Modalidades del laboratorio">
      <button v-for="item in tabs" :key="item.id" :style="{ '--tab-color': item.color }"
        :class="{active:currentTab === item.id}" :aria-current="currentTab === item.id ? 'page' : undefined"
        @click="currentTab = item.id">{{item.title}}</button>
    </nav>
    <div v-if="step" class="lesson">
      <div class="lesson-heading" :class="{ 'merge-heading': step.scene === 'sort' }">
        <div><span class="eyebrow">{{tab.title.toUpperCase()}} · ETAPA {{stageIndex + 1}} DE {{stages.length}}</span>
          <h2>{{step.algorithm}} <span>· {{step.title}}</span></h2>
           <p>Paso {{positionInStage}} de {{stageLength}} en esta etapa · {{index + 1}} de {{steps.length}} en el recorrido</p>
        </div>
        <progress :value="index + 1" :max="steps.length" :aria-label="`Paso ${index + 1} de ${steps.length}`" />
      </div>
      <div class="stage-links" aria-label="Etapas del flujo">
        <button v-for="(item, position) in stages" :key="item.name"
          :class="{active:item.name === step.stage}" @click="index = item.position">
          {{position + 1}}. {{item.title}}
        </button>
      </div>
      <div v-if="loading" class="loading" role="status">Preparando el dibujo…</div>
      <LabScene v-else :step="step" :layouts="layouts" />
      <footer class="lesson-footer">
        <div class="legend" aria-label="Leyenda visual del paso">
          <span v-for="item in step.legend || []" :key="item.label">
            <i :class="{line:item.line}" :style="{ background:item.color }" />{{item.label}}</span>
        </div>
        <div class="actions">
          <button :disabled="index === 0" @click="move(-1)">Anterior</button>
          <button class="next" :disabled="finished" @click="move(1)">Siguiente</button>
          <button @click="index = 0">Reiniciar</button>
        </div>
      </footer>
    </div>
  </main>
</template>

<style scoped>
.lab-page { min-height: 100vh; background: #101923; color: #f1f6fd;
  padding: 28px clamp(16px,3vw,56px) 72px; }
.lab-header { display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap; }
.eyebrow { color: var(--lab-accent); font-size: 14px; font-weight: 800; letter-spacing: .12em; }
h1 { margin: 8px 0; font-size: clamp(29px,3vw,43px); letter-spacing: -.03em; }
.lab-header p,.lesson-heading p { color: #c4d3e0; font-size: 17px; line-height: 1.5; }
.back-link { color: #e3edf8; text-decoration: none; border: 1px solid #6a7d90;
  border-radius: 10px; padding: 13px 17px; }
.tabs { display: flex; flex-wrap: wrap; gap: 9px; margin: 22px 0; }
.tabs button,.stage-links button,.actions button { cursor: pointer; min-height: 48px; }
.tabs button { color: #e1ecf7; background: #213140; border: 1px solid #5a7185; border-radius: 11px;
  font-weight: 700; padding: 10px 22px; font-size: 16px; }
.tabs button.active { border-color: var(--tab-color); box-shadow: inset 0 -4px var(--tab-color); }
.tabs button:hover,.stage-links button:hover,.back-link:hover { background: #32495e; }
.loading { padding: 50px 20px; color: #d6e4f1; font-size: 19px; }
.lesson { display: grid; gap: 15px; }
.lesson-heading { display: flex; align-items: end; justify-content: space-between; gap: 20px; flex-wrap: wrap; }
.lesson-heading.merge-heading { flex-direction: column; align-items: center; text-align: center; }
.lesson-heading h2 { font-size: clamp(24px,2.4vw,34px); margin: 6px 0; }
.lesson-heading h2 span { color: #d7e3f0; font-weight: 550; }
.lesson-heading p { margin: 0; }
progress { width: min(390px,100%); height: 14px; accent-color: var(--lab-accent); }
.stage-links { display: flex; flex-wrap: wrap; gap: 8px; padding: 4px 0; }
.stage-links button { flex: none; color: #d8e4ef; background: #213140; border: 1px solid #516a80;
  border-radius: 22px; padding: 7px 14px; font-size: 14px; }
.stage-links button.active { color: #fff; background: #344a5e; border-color: var(--lab-accent); font-weight: 700; }
.lesson-footer { border: 1px solid #3c5369; background: #182633; border-radius: 15px;
  padding: 16px 20px; display: grid; gap: 14px; }
.legend { display: flex; flex-wrap: wrap; gap: 12px 22px; }
.legend span { display: inline-flex; align-items: center; gap: 9px; font-size: 15px; font-weight: 650; }
.legend i { display: inline-block; flex: none; width: 18px; height: 18px; border-radius: 50%;
  border: 1px solid #ffffffa0; }
.legend i.line { width: 27px; height: 5px; border: 0; border-radius: 4px; }
.actions { display: flex; justify-content: center; flex-wrap: wrap; gap: 12px; }
.actions button { min-width: 130px; background: #2a4155; color: white; border: 1px solid #7a90a3;
  padding: 10px 20px; border-radius: 10px; font-weight: 750; font-size: 17px;
  box-shadow: 0 4px 0 #152535, 0 8px 16px #0005; touch-action: manipulation;
  transition: transform .12s ease, box-shadow .12s ease, filter .12s ease; }
.actions .next { color: #101820; background: var(--lab-accent); border-color: var(--lab-accent); }
.actions button:not(:disabled):hover { transform: translateY(-2px); filter: brightness(1.12);
  box-shadow: 0 6px 0 #152535, 0 12px 18px #0006; }
.actions button:not(:disabled):active { transform: translateY(3px) scale(.97); filter: brightness(.85);
  box-shadow: 0 1px 0 #152535, 0 2px 5px #0006; }
.actions button:disabled { opacity: .42; cursor: not-allowed; box-shadow: none; }
button:focus-visible,input:focus-visible,a:focus-visible { outline: 3px solid #f5d67d; outline-offset: 2px; }
@media(max-width:600px) { .tabs button { flex: 1 1 40%; }.actions button { flex: 1; min-width: 85px; padding: 9px; } }
@media(prefers-reduced-motion:reduce) { .actions button { transition: none; } }
</style>
