<script setup>
import { onMounted, ref, watch } from 'vue'

const props = defineProps({
  layout: { type: Object, required: true },
  graph: { type: Object, default: () => ({ nodes: [], edges: [] }) },
})
const host = ref(null)
const NS = 'http://www.w3.org/2000/svg'
const palette = ['#65b8ff', '#caa4ff', '#6bddbb', '#ffb778', '#f38da7', '#f3d778']
const pairKey = (source, target) => [source, target].sort().join('|')

function apply() {
  const root = host.value?.querySelector('svg')
  if (!root) return
  const active = props.graph?.active || {}
  root.querySelectorAll('.lab-node').forEach(item => item.classList.remove(
    'active', 'pending', 'selected', 'peer', 'rejected', 'accepted', 'group-dim'))
  root.querySelectorAll('.lab-edge').forEach(item => item.classList.remove(
    'focus', 'accepted', 'rejected', 'path', 'check', 'failed', 'dimmed', 'dormant'))

  for (const node of props.graph?.nodes || []) {
    const id = props.layout.node_ids?.[node.id]
    const element = id ? root.querySelector(`#${id}`) : null
    if (!element) continue
    element.classList.toggle('pending', Boolean(node.pending))
    element.classList.toggle('active', [active.node, active.source, active.target]
      .filter(Boolean).includes(node.id))
    element.classList.toggle('selected', node.role === 'selected')
    element.classList.toggle('peer', node.role === 'peer')
    element.classList.toggle('rejected', node.role === 'rejected')
    element.classList.toggle('accepted', node.role === 'accepted')
    const group = props.graph?.groups?.[node.id]
    element.classList.toggle('group-dim', (props.graph?.dimGroups || []).includes(Number(group)))
    const detail = node.detail ?? (node.distance !== undefined
      ? `distancia ${node.distance === null ? '∞' : node.distance}` : '')
    if (props.layout.detail) {
      const texts = element.querySelectorAll('text')
      if (texts.length > 1) {
        texts[texts.length - 1].textContent = detail || ' '
      } else if (texts.length) {
        const spans = texts[0].querySelectorAll('tspan')
        if (spans.length) spans[spans.length - 1].textContent = detail || ' '
      }
    }
  }

  const layoutEdges = new Map((props.layout.edges || []).map(item =>
    [pairKey(item.source, item.target), item.id]))
  const stepEdges = new Map((props.graph?.edges || []).map(item =>
    [pairKey(item.source, item.target), item]))
  const pathPairs = new Set((props.graph?.path || []).map(pair => pairKey(pair[0], pair[1])))
  const checkPairs = new Map((props.graph?.checks || []).map(item =>
    [pairKey(item.source, item.target), item]))
  const acceptedPairs = new Set((props.graph?.acceptedEdges || []).map(pair => pairKey(pair[0], pair[1])))
  const rejectedPairs = new Set((props.graph?.rejectedEdges || []).map(pair => pairKey(pair[0], pair[1])))
  const hasFocus = Boolean(active.source && active.target)
  for (const [key, id] of layoutEdges) {
    const element = root.querySelector(`#${id}`)
    if (!element) continue
    const step = stepEdges.get(key)
    const focus = hasFocus && step &&
      pairKey(step.source, step.target) === pairKey(active.source, active.target)
    element.classList.toggle('focus', Boolean(focus))
    element.classList.toggle('accepted', Boolean((focus && active.accepted) || acceptedPairs.has(key)))
    element.classList.toggle('rejected', Boolean((focus && active.rejected) || rejectedPairs.has(key)))
    element.classList.toggle('path', pathPairs.has(key))
    const check = checkPairs.get(key)
    element.classList.toggle('check', Boolean(check))
    element.classList.toggle('failed', Boolean(check && !check.accepted))
    element.classList.toggle('dimmed', Boolean(hasFocus && !focus && !pathPairs.has(key)))
    element.classList.toggle('dormant', Boolean(step && (step.source === undefined || step.target === undefined)))
  }
  drawCommunities(root)
}

function boxOf(element) {
  const box = element.getBBox()
  const match = /translate\(([-\d.]+)[ ,]([-\d.]+)\)/.exec(element.getAttribute('transform') || '')
  return { x: box.x + Number(match?.[1] || 0), y: box.y + Number(match?.[2] || 0),
    width: box.width, height: box.height }
}

function drawCommunities(root) {
  root.querySelector('.community-layer')?.remove()
  const groups = props.graph?.groups || {}
  if (!Object.keys(groups).length) return
  const buckets = new Map()
  for (const node of props.graph.nodes || []) {
    const group = groups[node.id]
    if (group === undefined || group === null) continue
    if (!buckets.has(group)) buckets.set(group, [])
    buckets.get(group).push(node)
  }
  const layer = document.createElementNS(NS, 'g')
  layer.setAttribute('class', 'community-layer')
  const graph = root.querySelector('#graph0') || root
  graph.insertBefore(layer, graph.firstChild)
  for (const [group, items] of buckets) {
    if (items.length < 2 && !props.graph.showGroupSingles) continue
    const nodes = items.map(node => props.layout.node_ids?.[node.id])
      .filter(Boolean).map(id => root.querySelector(`#${id}`)).filter(Boolean)
    if (!nodes.length) continue
    const bounds = nodes.map(boxOf)
    const x = Math.min(...bounds.map(item => item.x)) - 24
    const y = Math.min(...bounds.map(item => item.y)) - 50
    const width = Math.max(...bounds.map(item => item.x + item.width)) - x + 24
    const height = Math.max(...bounds.map(item => item.y + item.height)) - y + 32
    const color = palette[Number(group) % palette.length]
    const dim = (props.graph?.dimGroups || []).includes(Number(group))
    const rect = document.createElementNS(NS, 'rect')
    rect.setAttribute('x', x); rect.setAttribute('y', y)
    rect.setAttribute('width', width); rect.setAttribute('height', height)
    rect.setAttribute('rx', 16); rect.setAttribute('fill', `${color}${dim ? '08' : '18'}`)
    rect.setAttribute('stroke', color); rect.setAttribute('stroke-width', 2.5)
    rect.setAttribute('stroke-dasharray', '8 6')
    if (dim) rect.setAttribute('opacity', '0.35')
    rect.setAttribute('class', 'community-box')
    layer.appendChild(rect)
    const label = document.createElementNS(NS, 'text')
    label.setAttribute('x', x + 14); label.setAttribute('y', y + 26)
    label.setAttribute('fill', dim ? '#8ba0b5' : color); label.setAttribute('class', 'community-label')
    const name = String(items[0].label || '').split('·')[0].trim()
    label.textContent = name ? `Comunidad de ${name}` : `Comunidad ${Number(group) + 1}`
    layer.appendChild(label)
  }
}

onMounted(apply)
watch(() => [props.layout, props.graph], apply, { deep: true, flush: 'post' })
</script>

<template>
  <div ref="host" class="graphviz" v-html="layout.svg" />
</template>

<style scoped>
.graphviz { width: 100%; min-height: 300px; border: 1px solid #344154; border-radius: 18px;
  background: radial-gradient(ellipse at 45% 45%, #1b2937, #101821 75%);
  padding: 8px; overflow: hidden; }
:deep(svg) { display: block; width: auto; height: auto; max-width: 100%; max-height: 720px;
  min-height: 220px; margin: 0 auto; }
:deep(.lab-node path), :deep(.lab-node polygon), :deep(.lab-node ellipse) {
  stroke: #f7fbff; stroke-width: 2; transition: stroke .2s, fill .2s, opacity .2s; }
:deep(.lab-node text) { fill: #f7fbff; font-weight: 750; }
:deep(.lab-node.pending) { opacity: .4; }
:deep(.lab-node.group-dim) { opacity: .3; }
:deep(.lab-node.active path), :deep(.lab-node.active polygon), :deep(.lab-node.active ellipse),
:deep(.lab-node.selected path), :deep(.lab-node.selected polygon), :deep(.lab-node.selected ellipse) {
  stroke: #facc15; stroke-width: 5; }
:deep(.lab-node.peer path), :deep(.lab-node.peer polygon), :deep(.lab-node.peer ellipse) {
  stroke: #62ded0; stroke-width: 4; stroke-dasharray: 7 4; }
:deep(.lab-node.accepted path), :deep(.lab-node.accepted polygon), :deep(.lab-node.accepted ellipse) {
  stroke: #4ade80; stroke-width: 4; }
:deep(.lab-node.rejected path), :deep(.lab-node.rejected polygon), :deep(.lab-node.rejected ellipse) {
  stroke: #f87171; stroke-width: 4; }
:deep(.lab-node.rejected) { opacity: .55; }
:deep(.lab-edge path), :deep(.lab-edge polygon) { stroke: #6f879c; stroke-width: 2.2;
  transition: stroke .2s, opacity .2s; }
:deep(.lab-edge text) { fill: #ffe08a; font-weight: 650; }
:deep(.lab-edge.dimmed) { opacity: .16; }
:deep(.lab-edge.focus path), :deep(.lab-edge.focus polygon) { stroke: #facc15; stroke-width: 5; }
:deep(.lab-edge.accepted path), :deep(.lab-edge.accepted polygon) { stroke: #4ade80; stroke-width: 5; }
:deep(.lab-edge.rejected path), :deep(.lab-edge.rejected polygon) { stroke: #f87171;
  stroke-width: 5; stroke-dasharray: 9 6; }
:deep(.lab-edge.path path), :deep(.lab-edge.path polygon) { stroke: #4ade80; stroke-width: 5; }
:deep(.community-label) { font: 800 15px/1 system-ui, sans-serif; }
</style>
