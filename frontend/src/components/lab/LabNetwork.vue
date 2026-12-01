<script setup>
import { computed } from 'vue'

const props = defineProps({
  graph: { type: Object, default: () => ({ nodes: [], edges: [] }) },
  active: { type: Object, default: () => ({}) },
  groups: { type: Object, default: () => ({}) },
  path: { type: Array, default: () => [] },
  showWeights: { type: Boolean, default: false },
  checks: { type: Array, default: () => [] },
  parentEdges: { type: Array, default: () => [] },
  showGroupSingles: { type: Boolean, default: false },
})
const WIDTH = 1400
const HEIGHT = 900
const palette = ['#65b8ff', '#caa4ff', '#6bddbb', '#ffb778', '#f38da7', '#f3d778']
const colors = {
  source: '#fa6676', 'dataset-user': '#65b8ff', movie: '#b998ff',
  keyword: '#62ded0', genre: '#ad8aff',
}
const isUserGraph = computed(() => (props.graph?.nodes || []).length > 0 &&
  props.graph.nodes.every(node => node.type === 'dataset-user'))
const nodes = computed(() => {
  const list = (props.graph?.nodes || []).slice(0, 8)
  if (!isUserGraph.value || !Object.keys(props.groups || {}).length) return list
  return [...list].sort((a, b) => (props.groups[a.id] ?? 99) - (props.groups[b.id] ?? 99))
})
const groupColumns = computed(() => {
  if (!isUserGraph.value) return 0
  return new Set(nodes.value.map(node => props.groups[node.id] ?? `single-${node.id}`)).size
})
const labelWidth = computed(() => groupColumns.value >= 6 ? 190 : 240)
const positions = computed(() => {
  const result = {}
  const list = nodes.value
  if (isUserGraph.value) {
    const hasGroups = list.some(node => props.groups[node.id] != null)
    if (hasGroups) {
      const rows = new Map()
      for (const node of list) {
        const key = props.groups[node.id] ?? `single-${node.id}`
        if (!rows.has(key)) rows.set(key, [])
        rows.get(key).push(node)
      }
      const entries = [...rows.values()]
      const gap = entries.length > 1 ? 660 / (entries.length - 1) : 0
      entries.forEach((items, row) => {
        const y = entries.length === 1 ? 300 : 130 + row * gap
        items.forEach((node, index) => {
          const x = items.length === 1 ? WIDTH / 2
            : 230 + index * ((WIDTH - 460) / (items.length - 1))
          result[node.id] = { x, y }
        })
      })
      return result
    }
    list.forEach((node, index) => {
      const x = list.length === 1 ? WIDTH / 2
        : 190 + index * (1020 / (list.length - 1))
      result[node.id] = { x, y: 300 }
    })
    return result
  }
  const source = list.find(node => node.source)
  const levelOne = list.filter(node => !node.source &&
    ['dataset-user', 'keyword', 'genre'].includes(node.type))
  const levelTwo = list.filter(node => !node.source &&
    !['dataset-user', 'keyword', 'genre'].includes(node.type))
  const layers = [source ? [source] : [], levelOne, levelTwo].filter(layer => layer.length)
  const span = layers.length > 1 ? WIDTH / layers.length : WIDTH
  layers.forEach((items, layer) => {
    const x = layers.length > 1 ? span * (layer + 0.5) : WIDTH / 2
    items.forEach((node, index) => {
      const y = items.length === 1 ? 460
        : 190 + index * (560 / (items.length - 1))
      result[node.id] = { x, y }
    })
  })
  return result
})
const edges = computed(() => (props.graph?.edges || []).filter(edge =>
  positions.value[edge.source] && positions.value[edge.target]).slice(0, 65))
const focused = edge => (edge.source === props.active.source && edge.target === props.active.target) ||
  (edge.target === props.active.source && edge.source === props.active.target)
const color = node => props.active.node === node.id ? '#f5d46f'
  : node.source ? colors.source
  : props.groups[node.id] != null ? palette[props.groups[node.id] % palette.length]
    : node.role === 'selected' ? '#6bddbb'
      : node.role === 'excluded' ? '#ef9b9b'
        : colors[node.type] || '#b998ff'
const groupBoxes = computed(() => {
  const groups = new Map()
  for (const item of nodes.value) {
    const group = props.groups[item.id]
    if (group === undefined || group === null) continue
    if (!groups.has(group)) groups.set(group, [])
    groups.get(group).push(item)
  }
  const padX = Math.max(96, labelWidth.value / 2 + 16)
  return [...groups].filter(([, items]) => items.length > 1 || props.showGroupSingles)
    .map(([group, items]) => {
      const points = items.map(item => positions.value[item.id])
      const first = items[0]
      const person = String(first.label || '').split('·')[0].trim()
      return {
        group, color: palette[Number(group) % palette.length],
        label: first.type === 'dataset-user' && person
          ? `Comunidad de ${person}` : `Comunidad ${Number(group) + 1}`,
        x: Math.min(...points.map(item => item.x)) - padX,
        y: Math.min(...points.map(item => item.y)) - 62,
        width: Math.max(...points.map(item => item.x)) - Math.min(...points.map(item => item.x)) + padX * 2,
        height: Math.max(...points.map(item => item.y)) - Math.min(...points.map(item => item.y)) + 210,
      }
    })
})
const view = computed(() => {
  const points = Object.values(positions.value)
  if (!points.length) return { x: 0, y: 0, width: WIDTH, height: HEIGHT }
  const boxes = groupBoxes.value
  const top = Math.min(...points.map(item => item.y - 50), ...boxes.map(item => item.y))
  const bottom = Math.max(...points.map(item => item.y + 150),
    ...boxes.map(item => item.y + item.height))
  const y = Math.max(0, top - 24)
  return { x: 0, y, width: WIDTH, height: Math.max(330, bottom - y + 20) }
})
const badgeSpot = (edge, index) => {
  const from = positions.value[edge.source]
  const to = positions.value[edge.target]
  const dx = to.x - from.x
  const dy = to.y - from.y
  const length = Math.hypot(dx, dy) || 1
  const fraction = [0.28, 0.5, 0.72, 0.4, 0.6][index % 5]
  const offset = 30
  return {
    x: from.x + dx * fraction - dy / length * offset - 52,
    y: from.y + dy * fraction - dx / length * offset - 17,
  }
}
const edgeLabel = edge => {
  if (edge.weight == null) return ''
  if (isUserGraph.value) return `1/${Math.round(1 / edge.weight)}`
  return Number(edge.weight).toFixed(2)
}
const shortLabel = text => String(text).length > 30 ? `${String(text).slice(0, 29)}…` : text
const pendingEdge = edge => nodes.value.some(item =>
  item.pending && (item.id === edge.source || item.id === edge.target))
</script>

<template>
  <div class="network" role="img" :aria-label="`Muestra visual de ${nodes.length} nodos y ${edges.length} conexiones reales`">
    <svg :viewBox="`${view.x} ${view.y} ${view.width} ${view.height}`"
      :style="{ aspectRatio: `${view.width} / ${view.height}` }" preserveAspectRatio="xMidYMid meet">
      <rect v-for="box in groupBoxes" :key="box.group" :x="box.x" :y="box.y"
        :width="box.width" :height="box.height" rx="24" :stroke="box.color" class="group-box" />
      <text v-for="box in groupBoxes" :key="`label-${box.group}`" :x="box.x + 18" :y="box.y + 30"
        :fill="box.color" class="group-label">{{box.label}}</text>
      <defs><marker id="parent-arrow" markerWidth="10" markerHeight="10" refX="9" refY="5"
        orient="auto"><path d="M0 0 L10 5 L0 10" fill="none" stroke="#f6bf85" stroke-width="2" /></marker></defs>
      <g v-for="(edge, index) in edges" :key="index">
        <line :x1="positions[edge.source].x" :y1="positions[edge.source].y"
          :x2="positions[edge.target].x" :y2="positions[edge.target].y"
          :class="{ focus: focused(edge), rejected: focused(edge) && active.rejected,
            accepted: focused(edge) && active.accepted,
            dimmed: active.source && active.target && !focused(edge),
            dormant: pendingEdge(edge) && !focused(edge),
            path: props.path.some(pair => (pair[0] === edge.source && pair[1] === edge.target) ||
              (pair[1] === edge.source && pair[0] === edge.target)) }" />
        <foreignObject v-if="(showWeights && !pendingEdge(edge)) || focused(edge)"
          :x="badgeSpot(edge, index).x" :y="badgeSpot(edge, index).y"
          width="104" height="34">
          <div xmlns="http://www.w3.org/1999/xhtml" class="edge-badge"
            :class="{focused: focused(edge)}">{{edgeLabel(edge)}}</div>
        </foreignObject>
      </g>
      <g v-for="(check, index) in checks.filter(item => positions[item.source] && positions[item.target])"
        :key="`check-${index}`">
        <path :d="`M ${positions[check.source].x} ${positions[check.source].y}
          Q ${(positions[check.source].x + positions[check.target].x) / 2} ${index ? view.y + view.height - 40 : view.y + 34}
          ${positions[check.target].x} ${positions[check.target].y}`" class="check-link"
          :class="{failed: !check.accepted}" />
        <foreignObject :x="(positions[check.source].x + positions[check.target].x) / 2 - 110"
          :y="index ? view.y + view.height - 82 : view.y + 20" width="220" height="44">
          <div xmlns="http://www.w3.org/1999/xhtml" class="check-badge"
            :class="{failed: !check.accepted}">
            {{check.common}} ≥ {{check.minimum}} · {{check.accepted ? 'Cumple' : 'No cumple'}}
          </div>
        </foreignObject>
      </g>
      <g v-for="(parent, index) in parentEdges.filter(item => positions[item.child] && positions[item.parent])"
        :key="`parent-${index}`">
        <path :d="`M ${positions[parent.child].x + 28} ${positions[parent.child].y + 17}
          Q ${(positions[parent.child].x + positions[parent.parent].x) / 2}
          ${(positions[parent.child].y + positions[parent.parent].y) / 2 + 100}
          ${positions[parent.parent].x + 28} ${positions[parent.parent].y + 17}`"
          class="parent-link" marker-end="url(#parent-arrow)" />
      </g>
      <g v-for="node in nodes" :key="node.id" :transform="`translate(${positions[node.id].x},${positions[node.id].y})`"
        class="vertex" :class="{ pending: node.pending, selected: active.node === node.id ||
          active.source === node.id || active.target === node.id }">
        <circle r="25" :fill="color(node)" />
        <foreignObject :x="-labelWidth / 2" y="34" :width="labelWidth" height="96">
          <div xmlns="http://www.w3.org/1999/xhtml" class="vertex-label"
            :title="node.label">{{shortLabel(node.type === 'dataset-user' && !node.alias ? `Usuario ${node.label}` : node.label)}}
            <small v-if="node.detail || node.distance !== undefined">{{node.detail || `Distancia: ${node.distance}`}}</small>
          </div>
        </foreignObject>
      </g>
    </svg>
    <p v-if="!nodes.length" class="network-empty">Los nodos aparecerán al avanzar.</p>
  </div>
</template>

<style scoped>
.network { position: relative; width: 100%; min-height: 340px; border: 1px solid #344154; border-radius: 18px;
  background: radial-gradient(ellipse at 45% 45%, #1b2937, #101821 75%); overflow: hidden; }
svg { display: block; width: 100%; height: auto; min-height: 260px; }
line { stroke: #64758b; stroke-width: 2.5; opacity: .6; transition: stroke .2s, opacity .2s; }
line.dimmed { opacity: .16; }
line.dormant { opacity: .18; }
line.focus { stroke: #f5d46f; stroke-width: 6; opacity: 1; }
line.rejected { stroke: #ef9b9b; stroke-width: 6; stroke-dasharray: 8 5; }
line.accepted { stroke: #6bddbb; }
line.path { stroke: #6bddbb; stroke-width: 5; opacity: 1; }
.check-link { fill: none; stroke: #69dcb0; stroke-width: 3; stroke-dasharray: 10 6; }
.check-link.failed { stroke: #f5a0a3; }
.parent-link { fill: none; stroke: #f6bf85; stroke-width: 2.5; stroke-dasharray: 6 5; }
.edge-badge,.check-badge { padding: 5px 7px; text-align: center; color: #f9e0aa; background: #14232feF;
  border: 1px solid #95795b; border-radius: 8px; font: 650 15px/1.1 system-ui, sans-serif; }
.edge-badge.focused { color: #fff; background: #6b4e1e; border-color: #f5d67d; }
.check-badge { color: #aff0cb; border-color: #69dcb0; }
.check-badge.failed { color: #ffd4d4; border-color: #f5a0a3; }
.vertex { transition: opacity .2s; }
.vertex.pending { opacity: .26; }
.vertex circle { stroke: #f9fbff; stroke-width: 2.5; }
.vertex.selected circle { stroke: #f5d46f; stroke-width: 4; }
.group-box { fill: #65b8ff0d; stroke-width: 2.5; stroke-dasharray: 8 6; }
.group-label { font: 800 17px/1 system-ui, sans-serif; letter-spacing: .02em; }
.vertex-label { color: #f1f6ff; font: 700 18px/1.15 system-ui, sans-serif; text-align: center;
  overflow-wrap: anywhere; background: #111d2bef; border-radius: 7px; padding: 4px 6px;
  max-height: 94px; overflow: hidden; }
.vertex-label small { display: block; color: #f5d67d; font-size: 14px; margin-top: 2px; }
.network-empty { position: absolute; top: 45%; width: 100%; text-align: center; color: #b9c6d5; }
@media (prefers-reduced-motion: reduce) { .vertex,line { transition: none; } }
</style>
