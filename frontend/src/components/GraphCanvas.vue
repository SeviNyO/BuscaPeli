<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Graph from 'graphology'
import Sigma from 'sigma'
import { DEFAULT_STYLES } from 'sigma/types'

const props = defineProps({
  data: { type: Object, default: null },
  height: { type: String, default: '600px' },
  layout: { type: String, default: 'overview' },
  focusId: { type: String, default: '' },
  activeEdge: { type: Object, default: null },
  pathEdges: { type: Array, default: () => [] },
})
const emit = defineEmits(['select', 'select-edge'])
const container = ref(null)
let renderer
let graph
let neighbors = new Set()

const colors = { movie: '#f05a65', account: '#f5c518', 'dataset-user': '#68b6ff',
  genre: '#b58aff', keyword: '#63d9cf' }

function laneFor(node, firstMovie, firstAccount) {
  if (props.layout === 'account-recommendations') return node.layer ?? 0
  if (props.layout === 'account-genres') {
    if (node.id === firstAccount) return 0
    if (node.type === 'movie') return node.recommended ? 3 : 1
    return 2
  }
  if (props.layout === 'account') {
    if (node.id === firstAccount) return 0
    return node.type === 'movie' ? 1 : 2
  }
  if (props.layout === 'movie') return node.id === firstMovie ? 0 : node.type === 'movie' ? 2 : 1
  if (props.layout === 'movie-genre') return node.id === firstMovie ? 0 : node.type === 'genre' ? 1 : 2
  if (node.type === 'movie') return props.data.nodes.some(item => item.type === 'genre') ? 0 : 2
  return node.type === 'genre' ? 1 : node.type === 'dataset-user' ? 1 : 0
}

function focus() {
  if (!renderer || !graph?.hasNode(props.focusId)) return
  neighbors = new Set([props.focusId, ...graph.neighbors(props.focusId)])
  renderer.refresh()
  const position = renderer.getNodeDisplayData(props.focusId)
  if (position) renderer.getCamera().animate({ x: position.x, y: position.y,
    ratio: graph.order > 120 ? 0.13 : Math.min(renderer.getCamera().ratio, 0.7) }, { duration: 350 })
}

function render() {
  renderer?.kill()
  renderer = null
  graph = null
  neighbors = new Set()
  if (!container.value || !props.data?.nodes?.length) return
  graph = new Graph({ multi: false })
  const grouped = new Map()
  const firstMovie = props.data.nodes.find(node => node.type === 'movie')?.id
  const firstAccount = props.data.nodes.find(node => node.type === 'account')?.id
  const dense = props.data.nodes.length > 100
  for (const node of props.data.nodes) {
    const lane = laneFor(node, firstMovie, firstAccount)
    if (!grouped.has(lane)) grouped.set(lane, [])
    grouped.get(lane).push(node)
  }
  const columnsFor = items => dense ? Math.ceil(Math.sqrt(items.length / 2)) : 1
  const laneWidths = [...grouped.values()].map(items => columnsFor(items) * (dense ? 5 : 1))
  const laneGap = dense ? Math.max(...laneWidths, 0) + 20 : 52
  const lastLane = Math.max(...grouped.keys())
  for (const [lane, items] of grouped) {
    const columns = columnsFor(items)
    const rows = Math.ceil(items.length / columns)
    items.forEach((node, index) => {
      const column = index % columns
      const row = Math.floor(index / columns)
      graph.addNode(node.id, {
        x: lane * laneGap + (column - (columns - 1) / 2) * 5,
        y: ((rows - 1) / 2 - row) * (dense ? 5 : 8),
        label: node.label.length > 29 ? `${node.label.slice(0, 27)}…` : node.label,
        labelColor: '#f3f6ff',
        labelSize: 13,
        labelVisibility: !dense && items.length <= 14 ? 'visible' : 'auto',
        labelBackgroundColor: '#1d2637',
        labelBackgroundPadding: 3,
        labelPosition: lane === lastLane ? 'left' : 'right',
        color: node.source ? '#e50914' : node.recommended ? '#69dbab' : node.seed ? '#ffc16e' : colors[node.type] || '#ffffff',
        size: node.recommended || node.id === firstAccount || node.id === firstMovie ? 9 : 6,
        details: node,
      })
    })
  }
  props.data.edges.forEach((edge, index) => {
    if (graph.hasNode(edge.source) && graph.hasNode(edge.target) && !graph.hasEdge(edge.source, edge.target)) {
      graph.addEdgeWithKey(`edge-${index}`, edge.source, edge.target, {
        size: edge.rating ? 2 : 1.3,
        color: edge.origin === 'account' ? '#a98839' : '#56657c',
        details: edge,
        opacity: props.layout === 'overview' ? 0.4 : 0.85,
      })
    }
  })
  renderer = new Sigma(graph, container.value, {
    settings: { itemSizesReference: 'screen', renderLabels: true,
      labelRenderedSizeThreshold: dense ? 10 : 6 },
    styles: { ...DEFAULT_STYLES, nodes: {
      ...DEFAULT_STYLES.nodes,
      labelColor: '#f3f6ff', labelSize: 13, labelBackgroundColor: '#1d2637',
      labelVisibility: { attribute: 'labelVisibility', defaultValue: 'auto' },
      labelPosition: { attribute: 'labelPosition', defaultValue: 'right' },
    }, edges: { ...DEFAULT_STYLES.edges, opacity: { attribute: 'opacity', defaultValue: 0.85 } } },
    nodeReducer: (node, data) => props.focusId && graph.hasNode(props.focusId) && !neighbors.has(node)
      ? { ...data, color: '#343b4c', labelVisibility: 'hidden' } : data,
    edgeReducer: (edge, data) => props.activeEdge &&
      [props.activeEdge.source, props.activeEdge.target].every(id => graph.extremities(edge).includes(id))
      ? { ...data, color: '#f5c542', opacity: 1, size: 4 }
      : props.pathEdges.some(path => path.every(id => graph.extremities(edge).includes(id)))
      ? { ...data, color: '#69dbab', opacity: 1, size: 3 }
      : props.focusId && graph.hasNode(props.focusId) && !graph.extremities(edge).includes(props.focusId)
      ? { ...data, visibility: 'hidden' }
      : props.focusId && graph.hasNode(props.focusId) ? { ...data, opacity: 1, size: 2.2 } : data,
  })
  renderer.on('clickNode', ({ node }) => emit('select', graph.getNodeAttribute(node, 'details')))
  renderer.on('clickEdge', ({ edge }) => emit('select-edge', graph.getEdgeAttribute(edge, 'details')))
  if (dense) {
    // La vista «todos» empieza ampliada: el mapa completo sigue disponible al alejarse.
    const anchor = props.data.edges[0]?.source || props.data.nodes[0]?.id
    const position = renderer.getNodeDisplayData(anchor)
    if (position) renderer.getCamera().setState({ x: position.x, y: position.y, ratio: 0.18 })
  }
  focus()
}

onMounted(render)
watch(() => [props.data, props.layout], render)
watch(() => props.focusId, () => {
  if (!props.focusId) { neighbors = new Set(); renderer?.refresh() }
  else focus()
})
watch(() => props.activeEdge, () => renderer?.refresh())
watch(() => props.pathEdges, () => renderer?.refresh())
onBeforeUnmount(() => renderer?.kill())
</script>

<template>
  <div ref="container" class="graph-canvas" :style="{ height }" role="img"
    aria-label="Grafo interactivo: arrastra para mover, usa la rueda para ampliar y selecciona nodos" />
</template>

<style scoped>
.graph-canvas { width: 100%; min-height: 360px; background: radial-gradient(ellipse at 50% 40%, #20283b, #121722 75%); border: 1px solid #394358; border-radius: 18px; }
</style>
