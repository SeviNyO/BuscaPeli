<script setup>
import MoviePoster from '../MoviePoster.vue'
import LabGraphviz from './LabGraphviz.vue'
import LabNetwork from './LabNetwork.vue'
import LabMergeScene from './LabMergeScene.vue'

defineProps({
  step: { type: Object, required: true },
  layouts: { type: Object, default: () => ({}) },
})
</script>

<template>
  <div class="scene-layout">
    <section class="scene-main" :aria-label="step.title">
      <div v-if="step.scene === 'metrics'" class="dataset">
        <h3>MovieLens original → dataset utilizado</h3>
        <div class="metric-grid">
          <article v-for="metric in step.metrics" :key="metric.name">
            <span>{{metric.name}}</span><strong>{{Number(metric.value).toLocaleString('es-PE')}}</strong>
            <small>de {{Number(metric.original).toLocaleString('es-PE')}} originales</small>
          </article>
        </div>
        <h3>Cuatro grafos, cuatro tipos de relación</h3>
        <div class="type-grid"><article v-for="item in step.graphTypes" :key="item[0]">
          <strong>{{item[0]}}</strong><span>{{item[1]}}</span><small>{{item[2]}}</small>
        </article></div>
      </div>
      <div v-else-if="step.scene === 'seed'" class="seed-display">
        <div class="seed-poster"><MoviePoster :movie="step.movie">
          <template #fallback><span>Póster no disponible</span></template>
        </MoviePoster></div>
        <div><span class="eyebrow">PELÍCULA DE ORIGEN</span><h3>{{step.movie.title}}</h3>
          <p>Las conexiones y recomendaciones siguientes parten de esta película del dataset didáctico.</p>
          <div class="chips"><span v-for="chip in step.chips?.slice(0, 10)" :key="chip">{{chip}}</span></div>
        </div>
      </div>
      <LabGraphviz v-if="step.layoutKey && layouts[step.layoutKey]?.svg"
        :layout="layouts[step.layoutKey]" :graph="step.graph" />
      <LabNetwork v-else-if="['bfs', 'kruskal', 'bellman'].includes(step.scene)"
        :graph="step.graph" :active="step.graph.active || {}" :groups="step.graph.groups || {}"
        :path="step.graph.path || []" :show-weights="step.graph.showWeights || false"
        :checks="step.graph.checks || []" :parent-edges="step.graph.parentEdges || []"
        :show-group-singles="step.graph.showGroupSingles || false" />
      <div v-if="step.scene === 'bfs'" class="bfs-structures">
        <div v-if="step.graph.operation" class="operation-banner">{{step.graph.operation}}</div>
        <div class="structure-row"><strong>Cola FIFO <span>frente → final</span></strong>
          <div class="structure-items">
            <span v-for="(item, index) in step.graph.queue" :key="index" class="fifo-item">{{item}}</span>
            <span v-if="!step.graph.queueTotal" class="empty-queue">Vacía</span>
          </div>
        </div>
        <div class="structure-row"><strong>Visitados <span>{{step.graph.visitedTotal}} en total</span></strong>
          <div class="structure-items"><span v-for="(item, index) in step.graph.visited"
            :key="index" class="visited-item">{{item}}</span>
            <span v-if="!step.graph.visited.length" class="empty-queue">Todavía ninguno</span></div>
        </div>
      </div>
      <div v-if="step.scene === 'bellman' && step.graph.calculation" class="relaxation"
        :class="{success: step.graph.calculation.decision === 'Mejora'}">
        <strong>{{step.graph.calculation.from == null ? '∞'
          : step.graph.calculation.from.toFixed(2)}} +
          {{step.graph.calculation.weight.toFixed(2)}} =
          {{step.graph.calculation.proposed == null ? '∞'
            : step.graph.calculation.proposed.toFixed(2)}}</strong>
        <span>{{step.graph.calculation.proposed?.toFixed(2)}} &lt;
          {{step.graph.calculation.before == null ? '∞' : step.graph.calculation.before.toFixed(2)}}
          · {{step.graph.calculation.decision}}</span>
      </div>
      <div v-if="step.scene === 'bellman' && step.graph.pathCost != null" class="relaxation success">
        <strong>Camino mínimo resaltado</strong><span>Costo total real: {{step.graph.pathCost.toFixed(2)}}</span>
      </div>
      <div v-if="step.scene === 'kruskal' && step.edgeCards?.length" class="edge-cards">
        <span class="section-caption">{{step.sortedEdges ? 'Aristas ordenadas por peso creciente' : 'Aristas en su orden original'}}</span>
        <div class="edge-card-list"><article v-for="(item, index) in step.edgeCards" :key="item.title">
          <b class="edge-number">{{index + 1}}</b><b>{{item.title}}</b>
          <strong>1/{{item.common}}</strong>
          <small v-if="step.sortedEdges && item.tie">
            Empate: orden por extremos</small>
        </article></div>
      </div>
      <div v-if="step.scene === 'kruskal' && step.validation" class="kruskal-verdict"
        :class="{denied:!step.validation.accepted}">
        <strong>{{step.validation.pair}}</strong>
        <span>¿Ciclo? <b>{{step.validation.cycle}}</b></span>
        <span>{{step.validation.common}} películas comunes</span>
        <span>{{step.validation.reason}}</span>
        <b>{{step.validation.accepted ? 'Se acepta la unión' : 'Se rechaza la arista'}}</b>
      </div>
      <div v-if="step.scene === 'kruskal' && step.ufdsRows" class="ufds-table">
        <strong>UFDS: cada usuario es su propia raíz</strong>
        <div><span v-for="item in step.ufdsRows" :key="item.code" class="ufds-person">
          <b>{{item.name}}</b>
          <small>Parent de {{item.name}}: <em>{{item.name}} → {{item.parent}}</em></small>
          <small>Rank de {{item.name}}: <em>{{item.rank}}</em></small>
        </span></div>
      </div>
      <div v-if="step.scene === 'kruskal' && step.rootsCompared" class="ufds-change">
        <b>Find: raíz {{step.rootsCompared[0]}}</b><span>≠</span>
        <b>raíz {{step.rootsCompared[1]}}</b><strong>Conjuntos diferentes</strong>
      </div>
      <div v-if="step.scene === 'kruskal' && step.unionChange" class="ufds-change">
        <b v-if="step.unionChange.parent">Parent de {{step.unionChange.parent.user}}:
          {{step.unionChange.parent.before}} → {{step.unionChange.parent.after}}</b>
        <b>Rank de {{step.unionChange.rank.root}}:
          <template v-if="step.unionChange.rank.before === step.unionChange.rank.after">
            {{step.unionChange.rank.after}} (sin cambio)</template>
          <template v-else>{{step.unionChange.rank.before}} → {{step.unionChange.rank.after}}</template></b>
      </div>
      <div v-if="step.scene === 'kruskal' && step.summary" class="final-equation">
        <b>{{step.summary[0]}} usuarios</b><span>→</span><b>{{step.summary[1]}} uniones</b>
        <span>→</span><b>{{step.summary[2]}} comunidades</b>
      </div>
      <div v-if="step.summaryNotes?.length" class="summary-notes">
        <span v-for="note in step.summaryNotes" :key="note">{{note}}</span>
      </div>
      <div v-if="step.scene === 'communities'" class="community-scene">
        <article v-for="group in step.communities" :key="group.id" :class="{selected:group.selected}">
          <span>Comunidad {{group.id}}</span><strong>{{Number(group.rating_sum).toFixed(1)}} puntos</strong>
          <small>{{group.fans}} {{group.fans === 1 ? 'fan directo' : 'fans directos'}}</small>
          <small v-if="group.size">Kruskal + UFDS: {{group.size}} usuarios</small>
          <small v-if="group.members?.length">Ej.: {{group.members.join(', ')}}</small>
          <b v-if="group.selected">Seleccionada</b>
        </article>
        <div v-if="step.people" class="people-groups">
          <div v-for="group in step.people" :key="group.label"><strong>{{group.label}}</strong>
            <span v-if="group.users.length">Integrantes: {{group.users.join(', ')}}</span>
            <span v-else>Ninguno en esta muestra</span></div>
        </div>
      </div>
      <div v-if="step.scene === 'intersection'" class="intersection-scene">
        <div class="set-box"><h3>{{step.sets.sourceTitle}}</h3><span>Película de origen</span>
          <div class="set-chips"><b v-for="name in [...step.sets.shared,
            ...step.sets.source.filter(item => !step.sets.shared.includes(item))].slice(0, 9)"
            :key="name" :class="{common:step.sets.shared.includes(name)}">{{name}}</b></div>
          <small>{{step.sets.source.length}} elementos en el conjunto</small>
        </div>
        <div class="intersection-count"><span>∩</span><strong>{{step.sets.count}}</strong>
          <b>compartidos</b></div>
        <div class="set-box"><h3>{{step.sets.candidateTitle}}</h3><span>Película candidata</span>
          <div class="set-chips"><b v-for="name in [...step.sets.shared,
            ...step.sets.candidate.filter(item => !step.sets.shared.includes(item))].slice(0, 9)"
            :key="name" :class="{common:step.sets.shared.includes(name)}">{{name}}</b></div>
          <small>{{step.sets.candidate.length}} elementos en el conjunto</small>
        </div>
      </div>
      <LabMergeScene v-if="step.scene === 'sort' && step.merge" :merge="step.merge" />
      <div v-if="!['metrics','seed','bfs','kruskal','bellman','communities','intersection'].includes(step.scene)
        && !(step.scene === 'sort' && step.merge)"
        class="card-scene" :class="{ranking: step.scene === 'ranking'}">
        <article v-for="(card, index) in step.cards" :key="`${card.id || card.title}-${index}`"
          :class="{selected:card.selected, rejected:card.selected === false,
            emphasis:card.emphasis, split:card.group === 'Derecha'}">
          <div v-if="['ranking', 'compare'].includes(step.scene) && card.movie" class="result-poster">
            <MoviePoster :movie="card.movie"><template #fallback><span>Sin póster</span></template></MoviePoster>
          </div>
          <div class="card-content"><small v-if="step.scene === 'ranking'">#{{index + 1}}</small>
            <strong>{{card.title}}</strong>
            <span v-if="card.group" class="group-tag">{{card.group}}</span>
            <p v-if="card.note">{{card.note}}</p>
          </div>
        </article>
        <p v-if="!step.cards?.length" class="empty">No hay películas que cumplan los criterios para esta semilla.</p>
      </div>
    </section>
    <aside class="scene-side">
      <h3>En este paso</h3>
      <dl><div v-for="([name,value], index) in step.facts" :key="index">
        <dt>{{name}}</dt><dd>{{value}}</dd>
      </div></dl>
      <p class="scene-description">{{step.description}}</p>
    </aside>
  </div>
</template>

<style scoped>
.scene-layout { display: grid; grid-template-columns: minmax(0,3fr) minmax(230px,.72fr); gap: 16px; }
.scene-main,.scene-side { min-width: 0; border: 1px solid #3c5369; border-radius: 18px;
  padding: clamp(18px,2vw,28px); background: #182633; }
.scene-main { display: flex; flex-direction: column; justify-content: center; min-height: 515px; }
.scene-side h3 { margin: 0 0 20px; font-size: 22px; }
.scene-side dl { margin: 0; display: grid; gap: 10px; }
.scene-side dl div { border: 1px solid #425a71; border-radius: 12px; padding: 12px 15px; background: #233544; }
.scene-side dt { color: #bed0df; font-size: 15px; margin-bottom: 5px; }
.scene-side dd { margin: 0; color: #f7faff; font-size: clamp(17px,1.4vw,20px); font-weight: 700;
  line-height: 1.38; overflow-wrap: anywhere; }
.scene-description { color: #cbddeb; font-size: 15px; line-height: 1.5; margin: 18px 0 0; }
.dataset h3 { font-size: 21px; margin: 0 0 15px; }.dataset h3:not(:first-child) { margin-top: 27px; }
.metric-grid,.type-grid { display: grid; gap: 12px; grid-template-columns: repeat(3,minmax(0,1fr)); }
.metric-grid article,.type-grid article { display: grid; gap: 5px; background: #233747; border-radius: 13px; padding: 16px; }
.metric-grid strong { font-size: clamp(26px,3vw,38px); color: var(--lab-accent); }
.metric-grid span,.type-grid strong { font-size: 17px; font-weight: 700; }
.metric-grid small,.type-grid small { color: #bdcedd; font-size: 14px; }
.type-grid { grid-template-columns: repeat(2,minmax(0,1fr)); }
.type-grid span { color: var(--lab-accent); font-size: 16px; }
.seed-display { display: flex; align-items: center; gap: 32px; }
.seed-poster { flex: none; width: clamp(145px,18vw,220px); height: clamp(220px,28vw,330px); border-radius: 14px;
  background: #32475b; overflow: hidden; }
.seed-poster :deep(div) { height: 100%; }
.seed-poster span,.result-poster span { display: grid; place-items: center; height: 100%; text-align: center; }
.seed-display h3 { font-size: clamp(26px,3vw,42px); margin: 10px 0; }
.seed-display p { color: #bed0df; font-size: 18px; }
.eyebrow { letter-spacing: .13em; font-weight: 700; color: var(--lab-accent); font-size: 14px; }
.chips { display: flex; flex-wrap: wrap; gap: 9px; margin-top: 20px; }
.chips span { padding: 7px 13px; border: 1px solid var(--lab-accent); border-radius: 30px;
  background: #203746; font-weight: 650; }
.card-scene { display: grid; grid-template-columns: repeat(auto-fit,minmax(240px,1fr)); gap: 14px; align-content: center; }
.card-scene article { display: flex; gap: 12px; align-items: center; min-height: 95px; padding: 16px;
  background: #26394a; border: 2px solid #5a7289; border-radius: 14px;
  transition: border-color .2s, background .2s, transform .2s; }
.card-scene article.split { transform: translateX(8px); border-color: #b994ff; }
.card-scene article.selected { border-color: #83dfa9; background: #214336; }
.card-scene article.rejected { border-color: #f5a0a3; background: #4c2b36; }
.card-scene article.emphasis { border-color: #f5d67d; background: #4a4129; }
.card-scene strong { display: block; font-size: 19px; line-height: 1.3; overflow-wrap: anywhere; }
.card-scene p { margin: 8px 0 0; color: #d1e1ef; font-size: 15px; line-height: 1.4; }
.card-scene small,.group-tag { color: #f5d67d; font-weight: 700; }
.group-tag { display: inline-block; margin-top: 8px; }
.card-scene.ranking { grid-template-columns: repeat(auto-fit,minmax(240px,1fr)); }
.card-scene.ranking article { padding: 9px; min-height: 105px; }
.result-poster { flex: none; width: 60px; height: 86px; overflow: hidden; background: #3f5365;
  border-radius: 6px; font-size: 12px; }
.result-poster :deep(div) { height: 100%; }
.community-scene { display: flex; flex-wrap: wrap; align-items: stretch; justify-content: center; gap: 15px; }
.community-scene article { display: grid; gap: 9px; min-width: 185px; padding: 22px; border: 2px solid #6a7f96;
  border-radius: 19px; background: #24394b; }
.community-scene strong { font-size: 26px; }.community-scene small { font-size: 16px; color: #bdd0e1; }
.community-scene article.selected { border-color: #83dfa9; background: #214838; }
.community-scene b { color: #a8f4c9; }
.people-groups { display: flex; flex-wrap: wrap; gap: 10px; width: 100%; margin-top: 18px; }
.people-groups div { display: grid; gap: 6px; flex: 1 1 170px; padding: 12px;
  border: 1px solid #6b8497; background: #263b4c; border-radius: 10px; }
.people-groups strong { font-size: 15px; }.people-groups span { color: #d7e8f3; }
.bfs-structures { display: grid; gap: 10px; margin-top: 14px; }
.operation-banner { width: fit-content; padding: 8px 16px; color: #fff; background: #4d472f;
  border-left: 4px solid #f5d67d; border-radius: 5px; font-size: 17px; font-weight: 700; }
.structure-row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; padding: 11px 14px;
  border: 1px solid #5a7289; border-radius: 10px; }
.structure-row strong { min-width: 138px; font-size: 17px; }
.structure-row strong span { display: block; color: #bed1e2; font-size: 13px; font-weight: 400; }
.structure-items { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.fifo-item,.visited-item,.more-items,.empty-queue { padding: 7px 10px; border-radius: 8px;
  background: #374d66; font-size: 15px; font-weight: 650; }
.fifo-item:first-child { border: 2px solid #f5d67d; background: #514d36; }
.visited-item { background: #245445; }.more-items,.empty-queue { background: #314253; color: #d4e2f0; }
.edge-cards { margin-top: 13px; }
.section-caption { display: block; margin-bottom: 10px; font-size: 17px; font-weight: 750; color: #e5eff8; }
.edge-card-list { display: flex; flex-wrap: wrap; gap: 9px; }
.edge-card-list article { display: grid; gap: 2px; min-width: 118px; flex: 1 1 118px; max-width: 220px;
  background: #263b4e; border: 1px solid #7088a1; border-radius: 9px; padding: 9px; }
.edge-number { display: grid; place-items: center; width: 30px; height: 30px;
  border-radius: 50%; background: #f6d77e; color: #18222d; }
.edge-card-list article strong { color: #f6d77e; font-size: 17px; }
.edge-card-list article span,.edge-card-list article small { font-size: 14px; color: #dbeaf6; }
.kruskal-verdict { display: flex; align-items: center; flex-wrap: wrap; gap: 14px; margin-top: 14px;
  border: 2px solid #7cdbab; background: #1f3e35; padding: 16px; border-radius: 12px;
  font-size: 18px; }
.kruskal-verdict.denied { border-color: #eea1a3; background: #443034; }
.kruskal-verdict strong { color: #f5d67d; }.kruskal-verdict > b { color: #c5f3d4; }
.kruskal-verdict.denied > b { color: #ffd0d0; }
.ufds-table { display: grid; gap: 10px; margin-top: 16px; }
.ufds-table > strong { font-size: 18px; }
.ufds-table > div { display: flex; flex-wrap: wrap; gap: 8px; }
.ufds-table span { display: grid; gap: 4px; padding: 11px 13px; border: 1px solid #83b8e8;
  border-radius: 9px; font-size: 16px; }
.ufds-table span b { color: #f6d77e; font-size: 18px; }
.ufds-table span small { color: #d7e6f3; font-size: 15px; }
.ufds-table span em { color: #b8f0d0; font-style: normal; font-weight: 700; }
.ufds-change { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-top: 12px; }
.ufds-change b,.ufds-change strong { padding: 10px 13px; background: #284f40;
  border: 1px solid #83dfa9; border-radius: 9px; font-size: 17px; }
.ufds-change span { color: #f5d67d; font-size: 25px; }
.final-equation { display: flex; flex-wrap: wrap; align-items: center; justify-content: center;
  gap: 12px; margin-top: 20px; }
.final-equation b { padding: 12px 16px; background: #273e57; border: 2px solid #81b4e3;
  border-radius: 11px; font-size: 19px; }
.final-equation span { color: #f6d77e; font-size: 29px; }
.summary-notes { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; margin-top: 12px; }
.summary-notes span { padding: 8px 12px; border: 1px solid #f87171; background: #40272e;
  border-radius: 9px; font-size: 15px; font-weight: 650; }
.relaxation { display: flex; flex-wrap: wrap; align-items: center; gap: 13px; margin-top: 14px;
  padding: 14px; border: 2px solid #f5d67d; background: #493e2c; border-radius: 10px; }
.relaxation.success { border-color: #83dfa9; background: #234938; }
.relaxation strong { font-size: 23px; }.relaxation span { font-size: 17px; }
.intersection-scene { display: grid; grid-template-columns: minmax(0,1fr) 125px minmax(0,1fr);
  gap: 10px; align-items: stretch; }
.set-box { border: 2px solid #7fa5c9; border-radius: 18px; background: #263f55; padding: 16px;
  min-height: 270px; }
.set-box h3 { font-size: 20px; line-height: 1.25; margin: 0 0 8px; }
.set-box > span,.set-box small { display: block; color: #c5d9ea; }
.set-box small { margin-top: 16px; font-size: 14px; }
.set-chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; }
.set-chips b { background: #3d5063; border: 1px solid #778ca1; border-radius: 9px;
  padding: 8px 10px; font-size: 15px; }
.set-chips b.common { background: #23563d; border-color: #83dfa9; color: #c1f5d5; }
.intersection-count { display: grid; align-content: center; justify-items: center; color: #bbf2d0; }
.intersection-count span { font-size: 40px; }.intersection-count strong { font-size: 76px; line-height: 1; }
.intersection-count b { font-size: 16px; }
.sample-info { color: #bcd0e0; font-size: 14px; margin: 12px 0 0; }
.empty { color: #d6e6f5; font-size: 18px; }
@media(max-width:950px) { .scene-layout { grid-template-columns: 1fr; }.scene-main { min-height: 380px; } }
@media(max-width:600px) { .metric-grid,.type-grid,.card-scene,.card-scene.ranking { grid-template-columns: 1fr; }
  .seed-display { flex-direction: column; align-items: start; }
  .intersection-scene { grid-template-columns: 1fr; }.intersection-count { padding: 10px; } }
@media(prefers-reduced-motion:reduce) { .card-scene article { transition: none; } }
</style>
