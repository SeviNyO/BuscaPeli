// La traza viene de los algoritmos reales. Aquí solo escogemos qué estados
// enseñar; nunca se calculan recomendaciones ni se ordenan candidatas.
const sourceColor = '#f47782'
const userColor = '#75bbfa'
const topicColor = '#66ddd1'
const acceptedColor = '#83dfa9'
const yellow = '#f5d67d'
const rejectedColor = '#f5a0a3'

export const nodeId = node => Array.isArray(node)
  ? `${node[0] === 'user' ? 'dataset-user' : node[0]}:${node[1]}` : ''
const stages = run => run.trace.events
const inStage = (run, name, type) => stages(run).filter(event =>
  event.stage === name && (!type || event.type === type))
const first = (run, stage, type) => inStage(run, stage, type)[0]
const movieName = (run, id) => run.node_labels?.[`movie:${id}`] ||
  run.result.items?.find(item => item.movie.movie_id === id)?.movie.title || `Película ${id}`
const label = (run, node) => {
  if (!node) return '—'
  if (node[0] === 'movie') return movieName(run, node[1])
  return run.node_labels?.[nodeId(node)] ||
    (node[0] === 'user' ? `Usuario ${node[1]}` : String(node[1]))
}
const node = (run, value, extra = {}) => ({
  id: nodeId(value), type: value[0] === 'user' ? 'dataset-user' : value[0],
  label: label(run, value), source: value[0] === 'movie' && value[1] === run.seed_movie_id, ...extra,
})
const movieNode = (run, id, extra = {}) => node(run, ['movie', id], extra)
const edge = (from, to, weight) => ({ source: nodeId(from), target: nodeId(to), weight })
const legend = {
  bfs: [{ label: 'Origen', color: sourceColor }, { label: 'Actual', color: yellow },
    { label: 'Descubierto', color: acceptedColor }, { label: 'Pendiente', color: '#7d8fa5' }],
  kruskal: [{ label: 'Comunidades', color: userColor }, { label: 'Arista actual', color: yellow, line: true },
    { label: 'Unión', color: acceptedColor, line: true }, { label: 'Rechazo', color: rejectedColor, line: true }],
  bellman: [{ label: 'Origen', color: sourceColor }, { label: 'Arista evaluada', color: yellow, line: true },
    { label: 'Mejora', color: acceptedColor, line: true }, { label: 'Camino mínimo', color: topicColor, line: true }],
  cards: [{ label: 'En comparación', color: yellow }, { label: 'Seleccionada', color: acceptedColor }],
}
const create = (stage, algorithm, title, scene, extra = {}) => ({
  stage, algorithm, title, scene, facts: [], legend: legend[scene] || legend.cards, ...extra,
})
const facts = (...rows) => rows.filter(row => row[1] !== undefined && row[1] !== null)

function smallPreparation(run) {
  const data = run.result.preparation
  const sim = data.simulation
  const stats = data.statistics
  const names = ['Ana', 'Bruno', 'Carla', 'Diego', 'Elena', 'Fabián']
  const alias = Object.fromEntries(sim.users.map((id, index) => [id, names[index]]))
  const graph = data.graphs['user-user']
  const nodes = sim.users.map(id => ({
    id: `dataset-user:${id}`, type: 'dataset-user', label: `${alias[id]} · ${id}`, alias: true,
  }))
  const selected = sim.decisions.filter(item => item.type === 'union_decision')
  const rejected = sim.decisions.find(item => item.type === 'similarity_rejected')
    || sim.decisions.find(item => item.type === 'cycle_rejected')
  const decisionEdges = [...selected, rejected].filter(Boolean).map(item => item.payload)
  const used = new Set(decisionEdges.map(p => [nodeId(p.from), nodeId(p.to)].sort().join(':')))
  const connections = graph.edges.filter(item =>
    used.has([item.source, item.target].sort().join(':')))
  const sorted = [...connections].sort((a, b) => a.weight - b.weight ||
    a.source.localeCompare(b.source) || a.target.localeCompare(b.target))
  const name = user => alias[user?.[1]] || '—'
  const groups = decision => {
    if (!decision?.roots) return {}
    const values = [...new Set(sim.users.map(id => String(decision.roots[id])))]
    return Object.fromEntries(sim.users.map(id => [
      `dataset-user:${id}`, values.indexOf(String(decision.roots[id]))]))
  }
  const network = (decision, focus, showAll = false, edgeDecision = decision) => {
    const current = edgeDecision?.payload || {}
    return { nodes: nodes.map(item => ({ ...item })), edges: showAll ? graph.edges : connections,
      groups: groups(decision), showWeights: true,
      active: focus ? { source: nodeId(current.from), target: nodeId(current.to),
        accepted: focus === 'union', rejected: focus === 'reject' } : {} }
  }
  const review = (decision, title, rejectedDecision = false) => {
    const p = decision.payload
    const failed = rejectedDecision && decision.type === 'similarity_rejected'
      ? sim.events.findLast(event => event.type === 'check_internal_similarity' &&
        event.sequence < sim.events.find(item => item.type === 'similarity_rejected' &&
          item.payload.from?.[1] === p.from?.[1] && item.payload.to?.[1] === p.to?.[1])?.sequence &&
        event.payload.accepted === false)?.payload : null
    const reason = decision.type === 'cycle_rejected' ? 'Ciclo: mismas raíces'
      : failed ? `No: ${name(['user', failed.users[0]])}–${name(['user', failed.users[1]])} comparten ${failed.common} < ${failed.minimum}`
        : `${p.common} ≥ ${run.configuration.parameters.min_internal_common}: sí cumple`
    return create('kruskal', 'Kruskal + UFDS', title, 'kruskal', {
      graph: { ...network(rejectedDecision ? decision
        : selected[selected.indexOf(decision) - 1], rejectedDecision ? 'reject' : 'evaluate',
        false, decision),
        checks: failed ? [{ source: `dataset-user:${failed.users[0]}`,
          target: `dataset-user:${failed.users[1]}`, common: failed.common,
          minimum: failed.minimum, accepted: false }] : [] },
      validation: { pair: `${name(p.from)} — ${name(p.to)}`,
        cycle: decision.type === 'cycle_rejected' ? 'Sí' : 'No',
        common: p.common ?? Math.round(1 / p.weight),
        minimum: run.configuration.parameters.min_internal_common,
        reason, accepted: !rejectedDecision },
      description: 'Decisión tomada por Kruskal y UFDS sobre estos usuarios de la muestra.',
    })
  }
  const union = decision => {
    const p = decision.payload
    const changed = [0, 1].find(index => nodeId(p.parents_before[index]) !== nodeId(p.parents_after[index]))
    const root = p.root_after[1]
    const beforeRank = p.roots_before?.length
      ? p.ranks_before[nodeId(p.roots_before[0]) === nodeId(p.root_after) ? 0 : 1] : 0
    return create('kruskal', 'Kruskal + UFDS', `Unir ${name(p.from)} con ${name(p.to)}`, 'kruskal', {
      graph: { ...network(decision, 'union'),
        parentEdges: sim.users.filter(id => decision.parent[id] !== id).map(id => ({
          child: `dataset-user:${id}`, parent: `dataset-user:${decision.parent[id]}`,
        })) },
      unionChange: { parent: changed == null ? null : {
        user: name(changed ? p.to : p.from),
        before: alias[p.parents_before[changed][1]], after: alias[p.parents_after[changed][1]],
      }, rank: { root: alias[root], before: beforeRank, after: p.rank_after } },
      description: `Parent y Rank se muestran con nombres; el contorno marca la comunidad que acaba de formarse.`,
    })
  }
  const initial = create('dataset', 'Datos del catálogo', 'Resumen del dataset completo', 'metrics', {
    metrics: [{ name: 'Usuarios', value: stats.filtered.users, original: stats.raw_csv?.users },
      { name: 'Películas', value: stats.filtered.movies, original: stats.raw_csv?.movies },
      { name: 'Calificaciones', value: stats.filtered.ratings, original: stats.raw_csv?.ratings }],
    graphTypes: [
      ['Usuario ↔ usuario', `${stats.similarity_relations} conexiones`, '1 / gustos compartidos'],
      ['Usuario ↔ película', `${stats.user_movie_directed_edges / 2} conexiones`, '5,5 − rating'],
      ['Película ↔ género', `${stats.movie_genre_directed_edges / 2} conexiones`, 'peso 1'],
      ['Película ↔ temática', `${stats.movie_keyword_directed_edges / 2} conexiones`, 'peso 1'],
    ],
    description: 'Solo este resumen habla del dataset completo; lo siguiente simula los algoritmos con cinco usuarios reales.',
  })
  const list = create('kruskal', 'Kruskal + UFDS', 'Aristas por prioridad', 'kruskal', {
    graph: network(null, null), sortedEdges: true,
    edgeCards: sorted.map(item => ({ title: `${alias[item.source.split(':')[1]]} ↔ ${alias[item.target.split(':')[1]]}`,
      common: Math.round(1 / item.weight), weight: item.weight })),
    description: 'Ordenamiento real de Kruskal: peso creciente y desempate por extremos. No interviene Merge Sort.',
  })
  const start = create('kruskal', 'Kruskal + UFDS', 'Cada usuario es su propia raíz', 'kruskal', {
    graph: network(null, null), ufdsRows: sim.users.map(id => ({
      name: alias[id], code: id, parent: alias[id], rank: 0,
    })), description: 'Cinco conjuntos independientes antes de procesar las conexiones. Parent y Rank se leen con nombres, fuera del grafo.',
  })
  const finalRoots = (() => {
    const raw = Object.fromEntries(sim.users.map(id => [
      `dataset-user:${id}`,
      sim.users.find(user => sim.groups[user] === sim.groups[id])]))
    const values = [...new Set(Object.values(raw))]
    return Object.fromEntries(Object.entries(raw).map(([id, value]) => [id, values.indexOf(value)]))
  })()
  const final = create('kruskal', 'Kruskal + UFDS', 'Comunidades de la simulación', 'kruskal', {
    graph: { ...network(null, null), groups: finalRoots, showGroupSingles: true },
    summary: [sim.users.length, sim.accepted, sim.communities],
    description: 'Estas cantidades pertenecen solamente a los usuarios mostrados, no al dataset completo.',
  })
  return [initial,
    create('kruskal', 'Kruskal + UFDS', 'Grafo inicial de cinco usuarios reales', 'kruskal', {
      graph: network(null, null),
      facts: facts(['Objetivo de esta muestra', `${sim.target} comunidad`]),
      description: 'Con las reglas de similitud originales; solo el objetivo de parada se adapta al tamaño de la muestra.',
    }),
    list, start,
    ...selected.slice(0, 2).flatMap(item => [review(item, `Evaluar ${name(item.payload.from)} — ${name(item.payload.to)}`),
      union(item)]),
    ...selected.slice(2, 3).map(union),
    ...(rejected ? [review(rejected, 'Una arista que no se puede aceptar', true)] : []),
    final]
}

function preparationSteps(run) {
  if (run.result.preparation?.simulation) return smallPreparation(run)
  const data = run.result.preparation
  const stats = data.statistics
  const graph = data.graphs['user-user']
  const example = data.example || {}
  const selectedEdges = [
    ...(example.unions || []).map(event => event.payload),
    example.rejection?.payload,
  ].filter(Boolean)
  const users = (example.users || graph.nodes.map(item => Number(item.label))).slice(0, 6)
  const nodes = users.map(id => node(run, ['user', id]))
  const actualEdges = (example.edges_original || graph.edges).filter(item =>
    users.includes(Number(item.source.split(':')[1])) && users.includes(Number(item.target.split(':')[1])))
  const connection = p => actualEdges.find(item => p &&
    [item.source, item.target].includes(nodeId(p.from || p.first)) &&
    [item.source, item.target].includes(nodeId(p.to || p.second)))
  const decisionEdges = selectedEdges.map(item => actualEdges.find(candidate =>
    [candidate.source, candidate.target].includes(nodeId(item.from || item.first)) &&
    [candidate.source, candidate.target].includes(nodeId(item.to || item.second)))).filter(Boolean)
  const decisionKeys = new Set(decisionEdges.map(item => [item.source, item.target].sort().join('/')))
  const selectedKeys = new Set(decisionKeys)
  for (const item of actualEdges) {
    if (selectedKeys.size >= 6) break
    selectedKeys.add([item.source, item.target].sort().join('/'))
  }
  const visibleEdges = actualEdges.filter(item => selectedKeys.has([item.source, item.target].sort().join('/')))
  const cards = edges => edges.map(item => ({
    title: `${item.source.split(':')[1]} ↔ ${item.target.split(':')[1]}`,
    common: Math.round(1 / item.weight), weight: item.weight,
  }))
  const orderedEdges = [...visibleEdges].sort((a, b) => a.weight - b.weight ||
    (a.source < b.source ? -1 : a.source > b.source ? 1 :
      a.target < b.target ? -1 : a.target > b.target ? 1 : 0))
  const display = (groups = {}, current = {}, onlyEdges = visibleEdges) => ({
    nodes, edges: onlyEdges, groups, active: current, showWeights: true,
  })
  const firstUnion = example.unions?.[0]?.payload
  const secondUnion = example.unions?.[1]?.payload
  const rejected = example.rejection?.payload
  const failedPair = example.failed_pair
  const groupsAfter = (events) => {
    const groups = {}
    events.forEach((event, index) => {
      const p = event?.payload
      if (!p) return
      const a = nodeId(p.from || p.first), b = nodeId(p.to || p.second)
      const previous = groups[a] ?? groups[b] ?? index
      for (const key of Object.keys(groups)) if (groups[key] === groups[b]) groups[key] = previous
      groups[a] = previous; groups[b] = previous
    })
    return groups
  }
  const unionOne = groupsAfter(example.unions?.slice(0, 1) || [])
  const unionTwo = groupsAfter(example.unions?.slice(0, 2) || [])
  const rootsAfter = events => {
    const rootsByUser = {}
    for (const event of events) {
      const p = event.payload
      const previous = p.roots_before.map(nodeId)
      const next = nodeId(p.root_after)
      for (const id of Object.keys(rootsByUser))
        if (previous.includes(rootsByUser[id])) rootsByUser[id] = next
      rootsByUser[nodeId(p.from)] = next
      rootsByUser[nodeId(p.to)] = next
    }
    return rootsByUser
  }
  const rejectionGroups = Object.fromEntries(users.map(id => {
    if (rejected?.members_a?.includes(id)) return [`dataset-user:${id}`, 0]
    if (rejected?.members_b?.includes(id)) return [`dataset-user:${id}`, 1]
    return [`dataset-user:${id}`, 2 + users.indexOf(id)]
  }))
  const roots = (base) => ({ ...base })
  const chosenRankBefore = p => {
    if (!p) return undefined
    const index = nodeId(p.root_after) === nodeId(p.roots_before[0]) ? 0 : 1
    return p.ranks_before[index]
  }
  const showPair = p => ({ source: nodeId(p?.from || p?.first), target: nodeId(p?.to || p?.second) })
  const pretty = p => p ? `${label(run, p.from || p.first)} ↔ ${label(run, p.to || p.second)}` : '—'
  const weight = p => p?.weight ?? connection(p)?.weight
  const shared = p => p?.common ?? (weight(p) ? Math.round(1 / weight(p)) : undefined)
  const parentEdges = p => (p?.parents_after || []).map((parent, index) => ({
    child: nodeId(index ? p.to : p.from), parent: nodeId(parent),
  })).filter(item => item.child !== item.parent)
  const unionChange = p => {
    if (!p) return null
    const updated = (p.parents_after || []).findIndex((parent, index) =>
      nodeId(parent) !== nodeId(p.parents_before[index]))
    return { parent: updated < 0 ? null : {
      user: String((updated ? p.to : p.from)?.[1]),
      before: String(p.parents_before[updated]?.[1]),
      after: String(p.parents_after[updated]?.[1]),
    }, rank: { root: String(p.root_after?.[1]), before: chosenRankBefore(p), after: p.rank_after } }
  }
  const initial = create('dataset', 'MovieLens', 'El motor parte de datos reales', 'metrics', {
    metrics: [{ name: 'Usuarios', value: stats.filtered.users, original: stats.raw_csv?.users },
      { name: 'Películas', value: stats.filtered.movies, original: stats.raw_csv?.movies },
      { name: 'Calificaciones', value: stats.filtered.ratings, original: stats.raw_csv?.ratings }],
    graphTypes: [
      ['Usuario ↔ usuario', `${stats.similarity_relations} relaciones`, '1 / películas gustadas en común'],
      ['Usuario ↔ película', `${stats.user_movie_directed_edges / 2} relaciones`, '5,5 − calificación'],
      ['Película ↔ género', `${stats.movie_genre_directed_edges / 2} relaciones`, 'Peso 1'],
      ['Película ↔ temática', `${stats.movie_keyword_directed_edges / 2} relaciones`, 'Peso 1'],
    ],
    description: 'El filtro conserva las películas populares y usuarios con suficientes ratings. Los cuatro grafos se construyen con ese conjunto real.',
  })
  const steps = [initial,
    create('kruskal', 'Kruskal + UFDS', '1. Conexiones reales, todavía sin ordenar', 'kruskal', {
      graph: display(), edgeCards: cards(visibleEdges),
      facts: facts(['Muestra', `${users.length} de ${graph.total_vertices} usuarios reales`]),
      description: 'Cada conexión representa películas gustadas en común; el peso real es 1/k.',
    }),
    create('kruskal', 'Kruskal + UFDS', '2. Prioridad: menor peso primero', 'kruskal', {
      graph: display({}, { ...showPair(firstUnion), accepted: false }),
      edgeCards: cards(orderedEdges), sortedEdges: true,
      facts: facts(['Criterio real', 'Peso creciente; desempate por extremos de la arista']),
      description: 'Kruskal procesa primero las parejas con mayor número de películas gustadas en común.',
    }),
    create('kruskal', 'Kruskal + UFDS', '3. Cada usuario es su propio componente', 'kruskal', {
      graph: roots(display({}, {}, [])),
      ufdsRows: users.map(id => ({ name: String(id), code: id, parent: String(id), rank: 0 })),
      facts: facts(['Componentes globales', stats.filtered.users]),
      description: 'UFDS empieza con una raíz independiente por usuario. Todavía no hay comunidades fusionadas.',
    }),
    create('kruskal', 'Kruskal + UFDS', '4. Seleccionar la siguiente arista', 'kruskal', {
      graph: display({}, showPair(firstUnion)),
      facts: facts(['Arista', pretty(firstUnion)], ['Películas comunes', shared(firstUnion)]),
      description: 'Solo la arista amarilla está siendo evaluada; las otras permanecen pendientes.',
    }),
    create('kruskal', 'Kruskal + UFDS', '5. Find y similitud interna', 'kruskal', {
      graph: { ...roots(display({}, { ...showPair(firstUnion), check: true })),
        checks: [{ source: nodeId(firstUnion?.from), target: nodeId(firstUnion?.to),
          common: shared(firstUnion), minimum: run.configuration.parameters.min_internal_common,
          accepted: true }] },
      rootsCompared: firstUnion?.roots_before?.map(item => item[1]),
      facts: facts(['Raíces encontradas', firstUnion?.roots_before?.map(item => item[1]).join(' y ')],
        ['¿Mismo componente?', 'No; no se forma un ciclo'],
        ['Regla', 'Todos los pares cruzados deben cumplir la condición']),
      description: 'Antes de Union, Kruskal comprueba raíces diferentes y la restricción de similitud interna.',
    }),
    create('kruskal', 'Kruskal + UFDS', '6. Union aceptada', 'kruskal', {
      graph: { ...roots(display(unionOne, { ...showPair(firstUnion), accepted: true })),
        parentEdges: parentEdges(firstUnion) },
      unionChange: unionChange(firstUnion),
      facts: facts(['Comunidad creada', pretty(firstUnion)], ['Componentes globales', firstUnion?.components],
        ['Parent', firstUnion ? `${firstUnion.parents_before?.[1]?.[1]} → ${firstUnion.parents_after?.[1]?.[1]}` : undefined],
        ['Rank de la raíz', firstUnion ? `${chosenRankBefore(firstUnion)} → ${firstUnion.rank_after}` : undefined]),
      description: 'Los extremos comparten ahora una misma comunidad. Parent y Rank siguen la unión real.',
    }),
    create('kruskal', 'Kruskal + UFDS', '7. Otra unión válida', 'kruskal', {
      graph: { ...roots(display(unionTwo, { ...showPair(secondUnion), accepted: true })),
        parentEdges: [...parentEdges(firstUnion), ...parentEdges(secondUnion)] },
      unionChange: unionChange(secondUnion),
      facts: facts(['Nueva arista', pretty(secondUnion)], ['Componentes globales', secondUnion?.components],
        ['Películas comunes', shared(secondUnion)],
        ['Rank de la raíz', secondUnion ? `${chosenRankBefore(secondUnion)} → ${secondUnion.rank_after}` : undefined]),
      description: 'La segunda unión aceptada también procede de la ejecución completa. Los colores reflejan los componentes mostrados.',
    }),
    create('kruskal', 'Kruskal + UFDS', '8. Una unión rechazada', 'kruskal', {
      graph: { ...roots(display(rejectionGroups, { ...showPair(rejected), rejected: true })),
        checks: failedPair ? [
          { source: nodeId(rejected.from), target: nodeId(rejected.to),
            common: rejected.common, minimum: rejected.minimum, accepted: true },
          { source: `dataset-user:${failedPair.users[0]}`,
            target: `dataset-user:${failedPair.users[1]}`,
            common: failedPair.common, minimum: failedPair.minimum, accepted: false },
        ] : [] },
      facts: facts(['Arista rechazada', pretty(rejected)],
        ['Condición', `Cada pareja entre comunidades necesita ≥ ${rejected?.minimum || 3} películas en común`],
        ['Pareja que incumple', failedPair ? `${failedPair.users.join(' y ')}: ${failedPair.common} películas compartidas` : 'No supera el mínimo'],
        ['Otras uniones entre ambos ejemplos', secondUnion && rejected
          ? secondUnion.components - rejected.components : undefined],
        ['Componentes globales en ese momento', rejected?.components]),
      description: 'Se saltaron operaciones intermedias reales. En este punto la restricción falla y las comunidades no se fusionan.',
    }),
    create('kruskal', 'Kruskal + UFDS', '9. Comunidades resultantes', 'kruskal', {
      graph: display(Object.fromEntries(users.map(id =>
        [`dataset-user:${id}`, example.final_groups?.[id]]).filter(pair => pair[1] != null)), {}, []),
      summary: [stats.filtered.users, run.result.accepted_edges, run.result.community_count],
      facts: facts(['Mayor comunidad', `${stats.largest_community} usuarios`]),
      description: 'El cálculo completo procesó todas las aristas. El dibujo enseña solo comunidades de la muestra.',
    }),
  ]
  return steps
}

function smallBfsSteps(run, stage, depth, stageTitle) {
  const simulation = run.simulations[stage]
  const events = simulation.events
  const graph = simulation.graph
  const labels = Object.fromEntries(graph.nodes.map(item => [item.id,
    item.type === 'dataset-user' ? `Usuario ${item.label}` : item.label]))
  const readable = value => labels[nodeId(value)] || label(run, value)
  const discovered = events.filter(item => item.type === 'discover_vertex')
  const source = ['movie', run.seed_movie_id]
  const maxDepth = Math.max(1, ...discovered.map(item => item.payload.depth || 1))
  // La cola solo cambia en estos eventos; su estado guardado es completo.
  const fullTypes = new Set(['initialize', 'dequeue', 'discover_vertex', 'finish'])
  const fullState = event => [...events].reverse().find(item =>
    item.sequence <= event.sequence && fullTypes.has(item.type))?.state || {}
  const visibleEvents = events.filter(item => ['initialize', 'dequeue', 'discover_vertex',
    'already_visited', 'reject_edge', 'depth_limit', 'finish'].includes(item.type))
    .filter((item, index, list) => !(item.type === 'dequeue' &&
      list[index + 1]?.type === 'depth_limit' &&
      nodeId(list[index + 1].payload.node) === nodeId(item.payload.node)))
  return visibleEvents.map(event => {
    const p = event.payload
    const state = fullState(event)
    const queue = state.queue || []
    const seen = new Map([[nodeId(source), 0]])
    for (const item of discovered)
      if (item.sequence <= event.sequence) seen.set(nodeId(item.payload.node), item.payload.depth)
    const from = p.from || p.parent
    const to = p.to || (['discover_vertex', 'already_visited'].includes(event.type) ? p.node : null)
    const focus = ['dequeue', 'depth_limit'].includes(event.type) ? p.node : from
    const action = {
      initialize: `${readable(source)} entra en la cola; es el único nodo con distancia 0`,
      dequeue: `Sale ${readable(p.node)} del frente de la cola`,
      discover_vertex: `Examinar ${readable(from)} ↔ ${readable(to)}: se descubre ${readable(to)} ` +
        `(nivel ${p.depth}) y entra al final`,
      already_visited: `Examinar ${readable(from)} ↔ ${readable(to)}: ya estaba visitado, no se encola`,
      reject_edge: `Examinar ${readable(from)} ↔ ${readable(to)}: el filtro lo descarta, no se encola`,
      depth_limit: `Sale ${readable(p.node)}: está en el límite de profundidad y no se expande`,
      finish: `La cola quedó vacía: el recorrido visitó ${Object.keys(state.distances || {}).length} nodos`,
    }[event.type]
    const detail = {
      initialize: 'El origen es lo primero que se procesa. Todavía no se ha descubierto ningún vecino.',
      dequeue: 'El frente de la cola sale para examinar todas sus conexiones una por una.',
      discover_vertex: 'El vecino no estaba visitado: se registra su nivel y se coloca en el final de la cola FIFO.',
      already_visited: 'El vecino ya tenía distancia asignada; la cola no cambia y no se repite el trabajo.',
      reject_edge: 'La arista no cumple el filtro real de esta etapa; el nodo no se agrega a la cola.',
      depth_limit: 'El nodo pertenece al último nivel solicitado; se extrae pero sus vecinos quedan fuera del alcance.',
      finish: 'Se extrajeron todos los elementos: no quedan nodos pendientes y el recorrido termina de forma natural.',
    }[event.type]
    return create(stage, 'BFS · simulación', action || 'Avanzar', 'bfs', {
      stageLabel: stageTitle,
      graph: { nodes: graph.nodes.map(item => ({ ...item,
        pending: !seen.has(item.id), distance: seen.get(item.id),
        level: seen.get(item.id) ?? (item.id === nodeId(source) ? 0
          : ['keyword', 'genre'].includes(item.type) ? 1 : maxDepth) })),
      edges: graph.edges, showWeights: false,
      active: { node: nodeId(focus), source: nodeId(from), target: nodeId(to),
        accepted: event.type === 'discover_vertex',
        rejected: ['already_visited', 'reject_edge'].includes(event.type) },
      queue: queue.map(readable), queueTotal: queue.length,
      visited: graph.nodes.filter(item => seen.has(item.id)).map(item => labels[item.id]),
      visitedTotal: seen.size, operation: action,
      current: focus ? readable(focus) : null },
      description: `${detail} Simulación sobre ${graph.nodes.length} nodos reales del recorrido.`,
    })
  })
}

function bfsSteps(run, stage, depth, stageTitle, allowed) {
  if (run.simulations?.[stage]) return smallBfsSteps(run, stage, depth, stageTitle)
  const events = inStage(run, stage)
  const origin = ['movie', run.seed_movie_id]
  const discovered = events.filter(item => item.type === 'discover_vertex')
  const levelOne = discovered.filter(item => item.payload.depth === 1 &&
    (!allowed || allowed.includes(item.payload.node[1])))
  const levelTwo = discovered.filter(item => item.payload.depth === 2)
  const originDequeue = events.find(item => item.type === 'dequeue' && nodeId(item.payload.node) === nodeId(origin))
  const firstNeighbor = levelOne[0]
  const examine = events.find(item => item.type === 'inspect_edge' &&
    nodeId(item.payload.from) === nodeId(origin) &&
    nodeId(item.payload.to) === nodeId(firstNeighbor?.payload.node))
  const thirdNeighbor = levelOne[Math.min(2, levelOne.length - 1)]
  const nextDequeue = events.find(item => item.type === 'dequeue' && item.payload.node?.[0] !== 'movie')
  const firstMovie = levelTwo[0]
  const repeated = events.find(item => item.sequence > (firstMovie?.sequence || 0) &&
    (item.type === 'already_visited' && item.payload.from && item.payload.depth === 2 ||
     item.type === 'reject_edge' && item.payload.from && item.payload.to))
  const finish = events.findLast(item => item.type === 'finish')
  const readable = value => value?.[0] === 'user' ? `Usuario ${value[1]}` : label(run, value)

  // Se leen los estados posteriores a cada evento (cola y visitados) de BFS;
  // no se reconstruye una cola reducida a partir del dibujo.
  const snapshot = event => {
    const previous = [...events].reverse().find(item => item.sequence <= (event?.sequence ?? 0) && item.state)
    const state = event?.state || previous?.state || {}
    const queue = state.queue || []
    const total = state.queue_total ?? queue.length
    const visitedTotal = state.distances_total ?? Object.keys(state.distances || {}).length
    return { queue: queue.slice(0, 3).map(readable),
      queueTotal: total, visitedTotal }
  }
  const visual = (event, shownOne = [], shownTwo = [], pending = null) => {
    const nodes = new Map([[nodeId(origin), movieNode(run, run.seed_movie_id, { distance: 0 })]])
    const edges = []
    const add = (value, distance, waiting = false) => {
      if (!value) return
      const id = nodeId(value)
      if (!nodes.has(id) && nodes.size < 8)
        nodes.set(id, node(run, value, waiting ? { pending: true } : { distance }))
    }
    const connect = (from, to, weight) => {
      if (from && to && nodes.has(nodeId(from)) && nodes.has(nodeId(to)) &&
        !edges.some(item => [item.source, item.target].includes(nodeId(from)) &&
          [item.source, item.target].includes(nodeId(to))))
        edges.push(edge(from, to, weight))
    }
    for (const item of shownOne) add(item.payload.node, 1)
    for (const item of shownTwo) add(item.payload.node, 2)
    if (pending) add(pending.to, 1, true)
    for (const item of [...shownOne, ...shownTwo])
      connect(item.payload.parent, item.payload.node, item.payload.weight)
    if (pending) connect(pending.from, pending.to, pending.weight)
    const p = event?.payload || {}
    const from = p.from || p.parent
    const to = p.to || (event?.type === 'already_visited' ? p.node : event?.type === 'discover_vertex' ? p.node : null)
    if (from && to && !edges.some(item => [item.source, item.target].includes(nodeId(from)) &&
      [item.source, item.target].includes(nodeId(to)))) {
      add(from, from[0] === 'movie' ? 0 : 1)
      add(to, to[0] === 'movie' ? 2 : 1, event?.type === 'inspect_edge')
      connect(from, to, p.weight)
    }
    const { queue, queueTotal, visitedTotal } = snapshot(event)
    return { nodes: [...nodes.values()], edges: edges.slice(0, 8), showWeights: depth === 1,
      active: { source: nodeId(from), target: nodeId(to),
        node: event?.type === 'dequeue' ? nodeId(p.node) : '',
        accepted: event?.type === 'discover_vertex',
        rejected: ['already_visited', 'reject_edge'].includes(event?.type) },
      queue, queueTotal, visitedTotal,
      visited: [...nodes.values()].filter(item => !item.pending).slice(0, 4).map(item =>
        item.type === 'dataset-user' ? `Usuario ${item.label}` : item.label),
      current: event?.type === 'dequeue' ? readable(p.node) : null,
      operation: event?.type === 'inspect_edge' ? `Examinar ${readable(from)} ↔ ${readable(to)}`
        : event?.type === 'discover_vertex' ? `Descubierto ${readable(p.node)} · nivel ${p.depth}`
          : event?.type === 'already_visited' ? `${readable(p.node)} ya fue visitado`
            : event?.type === 'reject_edge' ? 'Arista descartada por el filtro real'
              : event?.type === 'dequeue' ? `Sale de la cola: ${label(run, p.node)}` : null,
    }
  }
  const lesson = (title, event, one, two, pending, description, rows = []) =>
    create(stage, 'BFS', title, 'bfs', { stageLabel: stageTitle, graph: visual(event, one, two, pending),
      facts: facts(...rows), description })
  const start = first(run, stage, 'initialize')
  const steps = [lesson('Inicializar origen y cola FIFO', start, [], [], null,
    'Solo el origen tiene distancia cero y entra en la cola.')]
  if (originDequeue) steps.push(lesson('Extraer el origen de la cola', originDequeue, [], [], null,
    'El primer elemento sale por el frente; no permanece en la cola.'))
  if (examine && firstNeighbor) steps.push(lesson('Examinar una arista real', examine, [], [],
    { from: origin, to: examine.payload.to, weight: examine.payload.weight },
    'Se observa la conexión antes de aceptar o descartar al vecino.'))
  if (firstNeighbor) steps.push(lesson('Descubrir el primer vecino', firstNeighbor, [firstNeighbor], [], null,
    'Distancia 1; el nuevo nodo entra al final de la cola.',
    [['Peso', firstNeighbor.payload.weight],
      ['Rating', depth === 1 ? 5.5 - firstNeighbor.payload.weight : null]]))
  if (thirdNeighbor && thirdNeighbor !== firstNeighbor) steps.push(lesson(
    'Agregar más vecinos al final de la cola', thirdNeighbor,
    levelOne.slice(0, Math.min(3, levelOne.length)), [], null,
    'Se muestran algunos vecinos; la cola conserva también los demás.'))
  if (depth === 2 && nextDequeue) steps.push(lesson('Extraer el siguiente nodo', nextDequeue,
    levelOne.slice(0, 3), [], null, 'Su extracción precede a la exploración de sus conexiones.'))
  if (depth === 2 && firstMovie) {
    const parent = levelOne.find(item => nodeId(item.payload.node) === nodeId(firstMovie.payload.parent))
    const visibleOne = [parent, ...levelOne.filter(item => item !== parent)].filter(Boolean).slice(0, 3)
    steps.push(lesson('Descubrir una película candidata', firstMovie, visibleOne, [firstMovie], null,
      'La película descubierta recibe distancia 2 y se encola realmente.'))
  }
  if (depth === 2 && repeated) {
    const p = repeated.payload
    const relevant = levelOne.find(item => nodeId(item.payload.node) === nodeId(p.from))
    const oldMovie = levelTwo.find(item => nodeId(item.payload.node) === nodeId(p.node || p.to))
    steps.push(lesson(repeated.type === 'already_visited' ? 'Evitar repetir una visita'
      : 'Descartar una conexión no permitida', repeated,
    [relevant, ...levelOne.filter(item => item !== relevant)].filter(Boolean).slice(0, 3),
    [oldMovie].filter(Boolean), null, 'La cola y las distancias se conservan cuando la arista se rechaza.'))
  }
  const finalMovies = depth === 2 ? levelTwo.slice(0, 3) : []
  const finalParents = finalMovies.map(item => levelOne.find(neighbor =>
    nodeId(neighbor.payload.node) === nodeId(item.payload.parent))).filter(Boolean)
  const finalNeighbors = [...new Set([...finalParents, ...levelOne])].slice(0, 3)
  if (finish) steps.push(lesson('Finalizar el recorrido real', finish, finalNeighbors,
    finalMovies, null,
    'Los nodos del límite de profundidad no se expanden; el recorrido completo sí usó todos los datos.',
    [['Vértices visitados', finish.payload.visited],
      ['Películas candidatas', depth === 2 ? finish.payload.depth_two_movies : null]]))
  return steps
}

const keywordLesson = ['friendship', 'toy comes to life', '3d animation',
  'buddy', 'rivalry', 'new toy']
const lessonTopics = run => {
  const topics = (run.result.original_topics || []).filter(item => item.useful)
  const rank = name => {
    const index = keywordLesson.indexOf(String(name).toLowerCase())
    return index < 0 ? keywordLesson.length : index
  }
  return [...topics].sort((a, b) => rank(a.name) - rank(b.name) || a.name.localeCompare(b.name))
}
const sampleMovieIds = (run, stage) => {
  const simulation = run.simulations?.[stage]
  if (!simulation) return null
  return new Set(simulation.graph.nodes.filter(item => item.type === 'movie')
    .map(item => Number(item.id.split(':')[1]))
    .filter(id => id !== run.seed_movie_id))
}
const lessonItems = (run, stage, limit = 4) => {
  const ids = sampleMovieIds(run, stage)
  const items = run.result.items || []
  const filtered = ids ? items.filter(item => ids.has(item.movie.movie_id)) : items
  return (filtered.length ? filtered : items).slice(0, limit)
}

function movieCards(run, ids, mode) {  const previews = first(run, sortStage(mode), 'input')?.payload.preview || []
  return ids.map(id => {
    const item = run.result.items?.find(entry => entry.movie.movie_id === id)
    const preview = previews.find(entry => entry.movie_id === id)
    const genres = item?.shared_genres || []
    const values = preview?.values || (item ? mode === 'keyword'
      ? [item.keyword_score, item.movie.rating_count, item.movie.average_rating]
      : mode === 'genre' ? [genres.length, item.movie.average_rating]
        : [item.affinity_cost, item.recommended_by_users] : [])
    return { id, title: preview?.title || movieName(run, id), movie: item?.movie,
      note: mode === 'keyword' ? `${values[0] ?? '—'} temáticas · ${values[1] ?? '—'} votos`
        : mode === 'genre' ? `${values[0] ?? '—'} géneros · promedio ${values[1] ?? '—'}`
          : `Costo ${values[0] ?? '—'} · ${values[1] ?? '—'} votos`,
      values,
  } })
}
const sortRule = mode => mode === 'keyword' ? 'Más temáticas → más votos → mayor promedio → título → ID'
  : mode === 'genre' ? 'Más géneros → mayor promedio → título'
    : 'Menor costo → más votos de la comunidad → título'
const sortStage = mode => mode === 'keyword' ? 'keyword_sort'
  : mode === 'genre' ? 'genre_sort' : 'community_sort'
const topStage = mode => mode === 'keyword' ? 'keyword_top'
  : mode === 'genre' ? 'genre_top' : 'community_top'
const sortLabels = mode => mode === 'keyword' ? ['temáticas', 'votos', 'promedio', 'título', 'ID']
  : mode === 'genre' ? ['géneros', 'promedio', 'título']
    : ['costo', 'votos', 'título']
const valuesFromKey = (key, mode) => key?.slice(0, mode === 'keyword' ? 3 : 2)
  .map((value, index) => mode === 'community' && index === 0 ? value : -value) || []

function sampleSortSteps(run, mode, sampleIds) {
  const stage = sortStage(mode)
  const cards = [...sampleIds].map(id => movieCards(run, [id], mode)[0])
    .filter(card => card.values?.length)
  if (cards.length < 2) return null
  const rule = sortRule(mode)
  const labels = sortLabels(mode)
  const ranking = run.result.items.map(item => item.movie.movie_id)
  const ordered = [...cards].sort((a, b) =>
    ranking.indexOf(Number(a.id)) - ranking.indexOf(Number(b.id)))
  const middle = Math.ceil(cards.length / 2)
  const limit = mode === 'keyword' ? 3 : 2
  const better = (a, b) => {
    for (let index = 0; index < limit; index += 1) {
      const left = Number(a.values[index] ?? 0)
      const right = Number(b.values[index] ?? 0)
      if (left !== right) return mode === 'community' && index === 0 ? left - right : right - left
    }
    return String(a.title).localeCompare(String(b.title))
  }
  const valueAt = (card, index) => Number(card.values?.[index] ?? 0)
  const differs = (left, right) => {
    for (let index = 0; index < limit; index += 1)
      if (valueAt(left, index) !== valueAt(right, index)) return true
    return false
  }
  const pair = (() => {
    for (let left = 0; left < cards.length; left += 1)
      for (let right = left + 1; right < cards.length; right += 1)
        if (differs(cards[left], cards[right])) return [cards[left], cards[right]]
    return cards.slice(0, 2)
  })()
  let differing = 0
  while (differing < limit && valueAt(pair[0], differing) === valueAt(pair[1], differing)) differing += 1
  const tied = differing >= limit
  const criterion = labels[Math.min(differing, labels.length - 1)]
  const leftValue = valueAt(pair[0], Math.min(differing, limit - 1))
  const rightValue = valueAt(pair[1], Math.min(differing, limit - 1))
  const pretty = value => Number.isInteger(value) ? value : Number(value).toFixed(2)
  const winner = better(pair[0], pair[1]) <= 0 ? 0 : 1
  const merge = (phase, items, extra = {}) => ({
    phase, cards: items, labels, criterion: rule, ...extra,
  })
  return [
    create(stage, 'Merge Sort', '1. Subarreglo de la simulación antes de ordenar', 'sort', {
      cards, merge: merge('input', cards),
      facts: facts(['Películas del recorrido', cards.length]),
      description: 'Este subarreglo usa las mismas películas que aparecieron en el BFS y en la intersección.',
    }),
    create(stage, 'Merge Sort', '2. Dividir en dos mitades', 'sort', {
      cards: cards.map((item, index) => ({ ...item, group: index < middle ? 'Izquierda' : 'Derecha' })),
      merge: merge('split', cards, { middle }),
      facts: facts(['Mitad izquierda', middle], ['Mitad derecha', cards.length - middle]),
      description: 'La división se aplica exactamente a las películas de esta simulación reducida.',
    }),
    create(stage, 'Merge Sort', '3. Sublistas de un elemento', 'sort', {
      cards: cards.map(item => ({ ...item, group: '1 elemento' })),
      merge: merge('single', cards),
      facts: facts(['Caso base', 'Una película por sublista'], ['Regla real', rule]),
      description: 'Una lista de un elemento ya está ordenada y puede combinarse con otra.',
    }),
    create(stage, 'Merge Sort', '4. Comparar dos películas', 'sort', {
      cards: pair.map(item => ({ ...item, emphasis: true })),
      merge: merge('compare', pair, {
        comparison: tied ? `Empate en ${labels.slice(0, limit).join(', ')}: decide el título`
          : `${pretty(leftValue)} ${leftValue === rightValue ? '=' : leftValue > rightValue ? '>' : '<'} ${pretty(rightValue)} ${criterion}`,
        winner,
      }),
      facts: facts(['Criterio decisivo', criterion], ['Ganadora', pair[winner]?.title]),
      description: 'La comparación usa los valores reales de estas dos candidatas; el desempate sigue la regla de la etapa.',
    }),
    create(stage, 'Merge Sort', '5. Combinar sublistas ordenadas', 'sort', {
      cards: ordered, merge: merge('combine', ordered),
      facts: facts(['Películas combinadas', ordered.length], ['Prioridad', rule]),
      description: 'Las dos mitades se combinan respetando la clave real de cada película.',
    }),
    create(stage, 'Merge Sort', '6. Orden final de la simulación', 'sort', {
      cards: ordered, merge: merge('result', ordered),
      facts: facts(['Películas del recorrido', ordered.length],
        ['Siguiente paso', 'Selección Top-10 con el ranking global']),
      description: 'Estas posiciones coinciden con el orden real del recomendador para las películas de la simulación. El Top-10 final usa todas las candidatas.',
    }),
  ]
}

function sortSteps(run, mode, sampleIds = null) {
  if (sampleIds?.size) {
    const lesson = sampleSortSteps(run, mode, sampleIds)
    if (lesson) return lesson
  }
  const stage = sortStage(mode)
  const original = first(run, stage, 'input')?.payload || { movie_ids: [] }
  const events = inStage(run, stage)
  const split = events.find(event => event.type === 'split' &&
    event.payload.size >= 4 && event.payload.size <= 6 &&
    event.payload.left_ids?.length + event.payload.right_ids?.length === event.payload.size)
  let ids = split ? [...split.payload.left_ids, ...split.payload.right_ids]
    : original.movie_ids.slice(0, 6)
  const ranking = run.result.items.map(item => item.movie.movie_id)
  if (sampleIds?.size) {
    const visible = ranking.filter(id => sampleIds.has(id))
    const extra = [...sampleIds].filter(id => !visible.includes(id))
    const lesson = [...visible, ...extra]
    if (lesson.length >= 2) ids = lesson.slice(0, 4)
  }
  const previews = new Map()
  for (const event of events)
    if (event.type === 'merge_complete')
      for (const item of event.payload.preview || []) previews.set(item.movie_id, item)
  const merged = events.find(event => event.type === 'merge_complete' &&
    event.sequence > (split?.sequence || 0) &&
    ids.every(id => event.payload.movie_ids?.includes(id)))
  const input = ids.map(id => {
    const info = previews.get(id)
    const fallback = movieCards(run, [id], mode)[0]
    return { ...fallback, title: info?.title || fallback.title,
      values: info ? valuesFromKey(info.key, mode) : fallback.values }
  })
  const comparison = events.find(event => event.type === 'compare' &&
    event.sequence > (split?.sequence || 0) &&
    (!merged || event.sequence < merged.sequence) &&
    ids.includes(event.payload.left_movie_id) && ids.includes(event.payload.right_movie_id))
    || first(run, stage, 'compare')
  const left = comparison?.payload.left_movie_id
  const right = comparison?.payload.right_movie_id
  const rule = sortRule(mode)
  const pair = [left, right].filter(id => id != null).map((id, index) => ({
    ...movieCards(run, [id], mode)[0],
    title: index ? comparison?.payload.right_title || movieName(run, id) :
      comparison?.payload.left_title || movieName(run, id),
    values: valuesFromKey(index ? comparison?.payload.right_key : comparison?.payload.left_key, mode),
    emphasis: true,
  }))
  const differing = comparison?.payload.left_key?.findIndex((value, index) =>
    value !== comparison.payload.right_key[index]) ?? -1
  const criterion = sortLabels(mode)[Math.max(0, differing)]
  const numeric = mode === 'keyword' ? 3 : 2
  const leftValue = differing < numeric ? pair[0]?.values[Math.max(0, differing)]
    : comparison?.payload.left_key?.[differing]
  const rightValue = differing < numeric ? pair[1]?.values[Math.max(0, differing)]
    : comparison?.payload.right_key?.[differing]
  const winner = differing < 0 || comparison?.payload.left_key?.[differing] <
    comparison?.payload.right_key?.[differing] ? 0 : 1
  const mergedCards = ranking.filter(id => ids.includes(id)).map(id => {
    const info = previews.get(id)
    const fallback = movieCards(run, [id], mode)[0]
    return { ...fallback, title: info?.title || fallback.title,
      values: info ? valuesFromKey(info.key, mode) : fallback.values }
  })
  const merge = (phase, cards, extra = {}) => ({
    phase, cards, labels: sortLabels(mode), criterion: rule, ...extra,
  })
  if (original.total < 2) return [create(stage, 'Merge Sort', 'La lista ya está ordenada', 'sort', {
    cards: input, merge: merge('result', input), facts: facts(['Candidatas', original.total]),
    description: 'Con menos de dos candidatas no se necesita dividir ni comparar.',
  })]
  return [
    create(stage, 'Merge Sort', '1. Subarreglo real antes de ordenar', 'sort', {
      cards: input, merge: merge('input', input), facts: facts(['Candidatas reales', original.total]),
      description: 'Estos bloques conservan su orden de entrada. Solo se muestran unas pocas películas de la lista completa.',
    }),
    create(stage, 'Merge Sort', '2. Dividir en dos mitades', 'sort', {
      cards: input.map((item, index) => ({ ...item, group: index < Math.floor(ids.length / 2) ? 'Izquierda' : 'Derecha' })),
      merge: merge('split', input, { middle: split?.payload.left || Math.floor(ids.length / 2) }),
      facts: facts(['Mitad izquierda visible', Math.floor(ids.length / 2)],
        ['Mitad derecha visible', ids.length - Math.floor(ids.length / 2)]),
      description: 'Es una división real de una sublista del ordenamiento completo.',
    }),
    create(stage, 'Merge Sort', '3. Sublistas de un elemento', 'sort', {
      cards: input.map(item => ({ ...item, group: '1 elemento' })),
      merge: merge('single', input),
      facts: facts(['Caso base', 'Una película por sublista'], ['Regla real', rule]),
      description: 'Una lista de un elemento ya está ordenada y puede combinarse con otra.',
    }),
    create(stage, 'Merge Sort', '4. Comparar dos películas', 'sort', {
      cards: pair, merge: merge('compare', pair, {
        comparison: comparison ? `${leftValue} ${differing < 0 ? '=' : leftValue > rightValue ? '>' : '<'} ${rightValue} ${criterion}` : '',
        winner: comparison ? winner : null,
      }),
      facts: facts(['Criterio decisivo', criterion]),
      description: 'Esta comparación procede de Merge Sort real. La clave menor tiene prioridad; ante empate decide la siguiente.',
    }),
    create(stage, 'Merge Sort', '5. Combinar sublistas ordenadas', 'sort', {
      cards: mergedCards, merge: merge('combine', mergedCards),
      facts: facts(['Tamaño real de la sublista', merged?.payload.size],
        ['Prioridad', rule]),
      description: 'Las comparaciones forman sublistas cada vez mayores. El orden dibujado procede de una combinación real.',
    }),
    create(stage, 'Merge Sort', '6. Orden final de la simulación', 'sort', {
      cards: movieCards(run, (sampleIds?.size
        ? ranking.filter(id => sampleIds.has(id)) : ranking).slice(0, 6), mode),
      merge: merge('result', movieCards(run, (sampleIds?.size
        ? ranking.filter(id => sampleIds.has(id)) : ranking).slice(0, 6), mode)),
      facts: facts(['Candidatas ordenadas en total', run.result.total],
        ['Siguiente paso', 'Selección Top-10 con el ranking global']),
      description: 'Tras combinar todas las sublistas, estas posiciones son las de las películas que ya aparecieron en el recorrido. El Top-10 final usa el ranking global.',
    }),
  ]
}

function greedySteps(run, mode) {
  const stage = topStage(mode)
  const cards = movieCards(run, run.result.items.map(item => item.movie.movie_id), mode)
  return [
    create(stage, 'Selección Top-10', '1. Recibir el orden de Merge Sort', 'sort', {
      cards: cards.slice(0, 6), facts: facts(['Candidatas ordenadas', run.result.total],
        ['Regla', 'Tomar en orden, sin recalcular ni reordenar']),
      description: 'La selección recibe el ranking completo ya calculado por Merge Sort.',
    }),
    create(stage, 'Selección Top-10', '2. Seleccionar las primeras posiciones', 'sort', {
      cards: cards.slice(0, 6).map((item, index) => ({ ...item, selected: index < 3 })),
      facts: facts(['Seleccionadas en esta muestra', Math.min(3, cards.length)],
        ['Límite', Math.min(10, cards.length)]),
      description: 'Las primeras películas se marcan en verde. Las restantes conservan el orden recibido.',
    }),
    create(stage, 'Selección Top-10', '3. Top-10 definitivo', 'ranking', {
      cards, facts: facts(['Recomendaciones', cards.length], ['Orden', 'Igual a la respuesta real de BuscaPeli']),
      description: 'Se seleccionaron las diez primeras, o todas las disponibles si había menos; sus pósteres provienen de TMDB.',
    }),
  ]
}

function sharedSteps(run, mode) {
  const seed = run.result.movie
  const stage = mode === 'keyword' ? 'keyword_intersection' : 'genre_intersection'
  const bfsStage = mode === 'keyword' ? 'keyword_bfs' : 'genre_bfs'
  const sample = lessonItems(run, bfsStage, 4)
  const ordered = lessonTopics(run)
  const names = mode === 'keyword' ? ordered.map(item => item.name).slice(0, 8)
    : seed.genres?.filter(item => item !== 'IMAX') || []
  const steps = [create('seed', 'Catálogo MovieLens', 'Película de origen', 'seed', {
    movie: seed, chips: names, facts: facts(['Géneros', seed.genres?.join(', ')],
      ['Película', seed.title]), description: 'La película y sus metadatos son reales; de ella parte el recorrido.',
  })]
  if (mode === 'keyword') steps.push(create('keyword_filter', 'Filtrado de temáticas',
    'Temáticas útiles y descartadas', 'filter', {
    cards: [...ordered.slice(0, 6),
      ...(run.result.original_topics || []).filter(item => !item.useful).slice(0, 2)].map(item =>
      ({ title: item.name, selected: item.useful, note: item.useful ? 'Útil' :
        `Descartada: aparece en ${item.frequency} películas` })),
    facts: facts(['Temáticas originales', run.result.original_topics?.length],
      ['Conservadas', run.result.topics?.length],
      ['Criterio', `Frecuencia ≤ ${run.configuration.keyword_frequency_cutoff}`]),
    description: 'Estas etiquetas sí describen Toy Story; las demasiado frecuentes quedarían fuera del grafo.',
  }))
  else steps.push(create('genre_filter', 'Grafo película–género', 'Géneros válidos', 'filter', {
    cards: (seed.genres || []).map(title => ({ title, selected: title !== 'IMAX',
      note: title === 'IMAX' ? 'Excluido del grafo' : 'Género utilizado' })),
    facts: facts(['Géneros válidos', (seed.genres || []).filter(name => name !== 'IMAX').length]),
    description: 'IMAX no participa en el grafo de géneros. Los demás géneros se recorren con BFS.',
  }))
  if (inStage(run, bfsStage).length)
    steps.push(...bfsSteps(run, bfsStage, 2,
      mode === 'keyword' ? 'Película–temática' : 'Película–género'))
  if (!run.result.items?.length) {
    steps.push(create('no_results', 'Resultado real', 'No hay candidatas', 'filter', {
      cards: [], facts: facts(['Resultado', run.result.note || 'Ninguna película cumple los criterios']),
      description: 'El recorrido termina aquí; no se ejecutaron Merge Sort ni la selección Top-10 porque no hay películas para ordenar.',
    }))
    return steps
  }
  for (const item of sample) {
    const sourceSet = mode === 'keyword' ? ordered.map(topic => topic.name)
      : seed.genres.filter(name => name !== 'IMAX')
    const candidateSet = mode === 'keyword'
      ? run.result.intersection_sample?.[item.movie.movie_id] || []
      : item.movie.genres.filter(name => name !== 'IMAX')
    const shared = mode === 'keyword' ? item.shared_keywords : item.shared_genres
    const intersectionTitle = mode === 'keyword'
      ? 'Intersección de temáticas'
      : 'Intersección de géneros'
    steps.push(create(stage, intersectionTitle,
      mode === 'keyword' ? 'Temáticas compartidas' : 'Géneros compartidos', 'intersection', {
        stageLabel: intersectionTitle,
        sets: { sourceTitle: seed.title, candidateTitle: item.movie.title,
          source: sourceSet, candidate: candidateSet, shared, count: shared.length },
        facts: facts(['Candidatas evaluadas', run.result.total]),
        description: `Esta intersección de conjuntos proporciona la primera clave del ordenamiento posterior.`,
      }))
  }
  steps.push(...sortSteps(run, mode, sampleMovieIds(run, bfsStage)), ...greedySteps(run, mode))
  return steps
}

function communitySteps(run) {
  const result = run.result
  const stats = result.stats || {}
  const seed = result.movie
  const origin = ['movie', run.seed_movie_id]
  const direct = bfsSteps(run, 'direct_fans', 1, 'Fans directos')
  const sampleIds = sampleMovieIds(run, 'restricted_bfs')
  const sampleItems = lessonItems(run, 'restricted_bfs', 6)
  const selection = first(run, 'community_selection', 'select_community')?.payload || {}
  const support = first(run, 'community_selection', 'community_support')?.payload.communities || []
  const members = result.community_members || {}
  const community = item => ({ ...item, selected: item.id === selection.community_id,
    members: members[String(item.id)]?.sample || [], size: members[String(item.id)]?.size })
  const visibleSupport = [support.find(item => item.id === selection.community_id),
    ...support.filter(item => item.id !== selection.community_id)].filter(Boolean).slice(0, 5)
    .map(community)
  const filterFans = first(run, 'restricted_bfs', 'filter_candidates')?.payload || {}
  const candidateFilter = first(run, 'candidate_filter', 'filter_candidates')?.payload || {}
  if (!result.items?.length) {
    const available = [create('seed', 'Catálogo MovieLens', 'Película de origen y géneros', 'seed', {
      movie: seed, chips: seed.genres || [], description: 'Esta es la semilla real del recorrido.',
    })]
    if (inStage(run, 'direct_fans').length)
      available.push(...bfsSteps(run, 'direct_fans', 1, 'Fans directos'))
    if (selection.community_id != null) available.push(create('community_selection',
      'Comunidad dominante', 'Elegir la comunidad', 'communities', {
        communities: visibleSupport.map(item => ({ ...item, selected: item.id === selection.community_id })),
        facts: facts(['Comunidad', selection.community_id]),
        description: 'La comunidad fue seleccionada con el respaldo real de los fans.',
      }))
    if (inStage(run, 'restricted_bfs').length)
      available.push(...bfsSteps(run, 'restricted_bfs', 2, 'Fans seleccionados', filterFans.selected_fans))
    available.push(create('no_results', 'Resultado real', 'No hay candidatas', 'filter', {
      cards: [], facts: facts(['Motivo', result.note]),
      description: 'El recomendador termina sin ranking; no se muestran etapas que no se ejecutaron.',
    }))
    return available
  }
  const graph = run.graph || { nodes: [], edges: [] }
  const allowedUsers = (filterFans.selected_fans || []).slice(0, 3)
  const allowedNodes = [movieNode(run, run.seed_movie_id),
    ...allowedUsers.map(id => node(run, ['user', id], { role: 'selected' }))]
  const path = result.items?.[0]?.affinity_path || []
  const pathIds = path.map(nodeId)
  const pathCosts = run.path_costs || []
  const relevantNodes = [...new Map([...pathIds.map(id => graph.nodes?.find(item => item.id === id)).filter(Boolean),
    ...allowedNodes].map(item => [item.id, item])).values()]
    .map(item => {
      if (item.type === 'movie')
        return { ...item, label: movieName(run, Number(item.id.split(':')[1])) }
      if (item.type === 'dataset-user')
        return { ...item, label: `Usuario ${item.id.split(':')[1]}` }
      return item
    }).slice(0, 8)
  const relevantEdges = (graph.edges || []).filter(item =>
    relevantNodes.some(value => value.id === item.source) &&
    relevantNodes.some(value => value.id === item.target)).slice(0, 8)
  const base = { nodes: relevantNodes, edges: relevantEdges, showWeights: true }
  const bellman = inStage(run, 'affinity')
  const relax = bellman.filter(item => item.type === 'relaxation_success')
  const chosen = relax.filter(item => [nodeId(item.payload.from), nodeId(item.payload.to)]
    .every(id => relevantNodes.some(node => node.id === id)))
  const changed = chosen[0] || relax[0]
  const next = chosen.find(item => item !== changed) || relax.find(item => item !== changed)
  const comparison = bellman.find(item => item.type === 'relaxation_success' &&
    item.payload.old_distance != null && item.payload.old_distance !== item.payload.new_distance)
    || bellman.find(item => item.type === 'relaxation_rejected' && item.payload.old_distance != null)
  const early = bellman.find(item => item.type === 'early_stop')
  const bfGraph = (event, focus) => {
    const nodes = [...base.nodes]
    const links = [...base.edges]
    const p = event?.payload
    const distances = { [nodeId(origin)]: 0 }
    for (const operation of bellman) {
      if (operation.type !== 'relaxation_success' ||
        (event && operation.sequence > event.sequence) ||
        (focus === 'evaluate' && event && operation.sequence === event.sequence)) continue
      distances[nodeId(operation.payload.to)] = operation.payload.new_distance
    }
    if (['path', 'final'].includes(focus))
      pathIds.forEach((id, index) => { if (pathCosts[index] != null) distances[id] = pathCosts[index] })
    if (['path', 'final'].includes(focus))
      for (const [id, value] of Object.entries(run.final_distances || {}))
        distances[id] = value
    if (p?.from && p?.to) {
      for (const value of [p.from, p.to]) if (!nodes.some(item => item.id === nodeId(value)) && nodes.length < 8)
        nodes.push(node(run, value))
      if (nodes.some(item => item.id === nodeId(p.from)) && nodes.some(item => item.id === nodeId(p.to)) &&
        !links.some(item => [item.source, item.target].includes(nodeId(p.from)) &&
          [item.source, item.target].includes(nodeId(p.to))))
        links.push(edge(p.from, p.to, p.weight))
    }
    return { nodes: nodes.slice(0, 8).map(item => ({
      ...item, detail: `costo ${distances[item.id] === undefined ? '—'
        : distances[item.id] === null ? '∞' : Number(distances[item.id]).toFixed(2)}`,
    })), edges: links.slice(0, 8), showWeights: true,
      active: p ? { source: nodeId(p.from), target: nodeId(p.to), accepted: focus === 'accepted',
        rejected: focus === 'rejected' } : {}, path: focus === 'path' ? pathIds.slice(1)
        .map((id, index) => [pathIds[index], id]) : [],
      calculation: p?.weight != null && p.from_distance != null ? {
        from: p.from_distance, weight: p.weight, proposed: p.proposed ?? p.new_distance,
        before: p.old_distance, decision: focus === 'evaluate' ? 'Se compara'
          : focus === 'rejected' ? 'No mejora' : 'Mejora',
      } : null,
      pathCost: focus === 'path' ? result.items?.[0]?.affinity_cost : null }
  }
  const compareFacts = event => facts(['Origen del tramo', label(run, event?.payload.from)],
    ['Distancia inicial', event?.payload.from_distance],
    ['Peso real', event?.payload.weight], ['Costo anterior', event?.payload.old_distance ?? '∞'],
    ['Propuesta', event?.payload.proposed ?? event?.payload.new_distance])
  const voteEvents = inStage(run, 'votes', 'count_votes').filter(item => item.payload.votes > 0)
  const votes = (sampleIds?.size
    ? voteEvents.filter(item => sampleIds.has(item.payload.movie_id)) : voteEvents).slice(0, 3)
  const shownVotes = votes.length ? votes : voteEvents.slice(0, 3)
  const steps = [
    create('seed', 'Catálogo MovieLens', 'Película de origen y géneros', 'seed', {
      movie: seed, chips: seed.genres || [], facts: facts(['Película', seed.title],
        ['Géneros para el filtro', (seed.genres || []).filter(name => name !== 'IMAX').join(', ')]),
      description: 'La recomendación colaborativa parte de esta película del catálogo real.',
    }),
    ...direct,
    create('community_selection', 'Kruskal + UFDS', 'Comunidades del grafo usuario–usuario', 'communities', {
      communities: visibleSupport,
      facts: facts(['Comunidades alcanzadas', stats.communities_reached],
        ['Origen', 'Kruskal + UFDS sobre usuarios reales'],
        ['Criterio real', 'Mayor suma de ratings positivos; desempate por fans']),
      description: 'Cada comunidad proviene del grafo usuario–usuario calculado con Kruskal y UFDS; no se inventan grupos aparte.',
    }),
    create('community_selection', 'Kruskal + UFDS', 'Elegir fans y peers permitidos', 'communities', {
      communities: visibleSupport,
      people: [
        { label: 'Fans seleccionados', users: (filterFans.selected_fans || []).slice(0, 4) },
        { label: 'Peers adicionales', users: (filterFans.peers_sample || [])
          .filter(id => !filterFans.selected_fans?.includes(id)).slice(0, 4) },
        { label: 'Fans excluidos', users: (filterFans.excluded_fans || []).slice(0, 4) },
      ],
      facts: facts(['Comunidad ganadora', selection.community_id],
        ['Fans seleccionados', stats.selected_fans], ['Peers adicionales', Math.max(0, stats.community_size - stats.selected_fans)],
        ['Fans excluidos', Math.max(0, stats.seed_users - stats.selected_fans)]),
      description: 'Solo los fans de la comunidad elegida descubren candidatas; todos sus integrantes pueden aportar votos.',
    }),
    ...bfsSteps(run, 'restricted_bfs', 2, 'Fans seleccionados', filterFans.selected_fans),
    create('candidate_filter', 'Filtro colaborativo + géneros', 'Separar candidatas aceptadas y descartadas', 'filter', {
      cards: [
        ...(sampleItems.length ? sampleItems.map(item => {
          const shared = (item.movie.genres || []).filter(name => name !== 'IMAX' &&
            (seed.genres || []).includes(name))
          return { title: item.movie.title, selected: true,
            note: `${shared.length} géneros: ${shared.join(', ')}` }
        }) : (candidateFilter.accepted_details || []).slice(0, 3).map(item =>
          ({ title: movieName(run, item.movie_id), selected: true,
            note: `${item.shared.length} géneros: ${item.shared.join(', ')}` }))),
        ...(candidateFilter.rejected_details || []).slice(0, 3).map(item =>
          ({ title: movieName(run, item.movie_id), selected: false,
            note: item.in_genre_graph ? `${item.shared.length} géneros: ${item.shared.join(', ')}`
              : 'Fuera de las candidatas del grafo de géneros' }))],
      facts: facts(['Candidatas colaborativas', stats.collaborative_candidates],
        ['Candidatas finales', stats.final_candidates],
        ['Películas del recorrido', sampleItems.length],
        ['Mínimo de géneros compartidos', stats.min_shared_genres]),
      description: 'Las películas mostradas son las mismas que descubrió el BFS anterior; se cruzan con el grafo de géneros usando el mínimo real.',
    }),
    create('subgraph', 'Subgrafo permitido', 'Solo relaciones válidas para afinidad', 'bellman', {
      graph: base, facts: facts(['Vértices totales reales', stats.bellman_vertices],
        ['Aristas dirigidas reales', stats.bellman_edges],
        ['Peso usuario–película', '5,5 − rating válido']),
      description: 'Solo se conservan la semilla, integrantes de la comunidad y candidatas finales; el dibujo es una muestra conectada.',
    }),
    create('affinity', 'Bellman-Ford', '1. Subgrafo real y pesos', 'bellman', {
      graph: { ...base, active: { node: nodeId(origin) } }, facts: facts(['Nodos visibles', relevantNodes.length],
        ['Aristas visibles', relevantEdges.length]), description: 'Cada arista visible pertenece al subgrafo permitido.',
    }),
    create('affinity', 'Bellman-Ford', '2. Origen = 0, demás = infinito', 'bellman', {
      graph: { ...base, nodes: base.nodes.map(item => ({ ...item, distance: item.source ? 0 : '∞' })) },
      facts: facts(['Película de origen', '0'], ['Otros vértices', '∞']),
      description: 'Las distancias se inicializan antes de relajar ninguna arista.',
    }),
    create('affinity', 'Bellman-Ford', '3. Primera mejora real', 'bellman', {
      graph: bfGraph(changed, 'accepted'), facts: compareFacts(changed),
      description: 'Se cumple distancia[u] + peso(u,v) < distancia[v]; el destino adopta el costo propuesto.',
    }),
    create('affinity', 'Bellman-Ford', '4. Continuar por otra conexión', 'bellman', {
      graph: bfGraph(next || changed, 'accepted'), facts: compareFacts(next || changed),
      description: 'Cada mejora registrada actualiza la distancia y el predecesor del nodo correspondiente.',
    }),
    create('affinity', 'Bellman-Ford', '5. Comparar con un costo existente', 'bellman', {
      graph: bfGraph(comparison || next, 'evaluate'),
      facts: compareFacts(comparison || next),
      description: 'Se compara una ruta real con la distancia ya conocida. Solo una propuesta menor puede reemplazarla.',
    }),
    create('affinity', 'Bellman-Ford', '6. Actualizar o conservar la distancia', 'bellman', {
      graph: bfGraph(comparison || next, comparison?.type === 'relaxation_rejected' ? 'rejected' : 'accepted'),
      facts: facts(['Comparación', `${comparison?.payload.proposed ?? comparison?.payload.new_distance ?? '—'} frente a ${comparison?.payload.old_distance ?? '∞'}`],
        ['Decisión real', comparison?.type === 'relaxation_rejected' ? 'Se conserva el costo anterior' : 'Se actualiza la distancia']),
      description: comparison?.type === 'relaxation_rejected' ? 'La nueva ruta no es menor: no se cambia el predecesor.'
        : 'La nueva ruta mejora el costo anterior; se registra el nuevo predecesor.',
    }),
    create('affinity', 'Bellman-Ford', '7. Terminar las pasadas', 'bellman', {
      graph: bfGraph(null, 'final'), facts: facts(['Pasadas realizadas', early?.payload.pass ||
        bellman.findLast(item => item.type === 'end_pass')?.payload.pass],
       ['Salida anticipada', early ? 'Sí: una pasada no produjo cambios' : 'No']),
      description: 'Si una pasada completa no mejora ninguna distancia, Bellman-Ford se detiene antes del máximo.',
    }),
    create('affinity', 'Bellman-Ford', '8. Caminos mínimos y costo final', 'bellman', {
      graph: bfGraph(null, 'path'),
      facts: facts(['Película recomendada', result.items?.[0]?.movie.title],
        ['Camino real', path.map(item => label(run, item)).join(' → ')],
        ['Suma de pesos', result.items?.[0]?.affinity_cost?.toFixed(2)]),
      description: 'El camino verde une los predecesores reales de la primera recomendación; su suma coincide con el costo mostrado.',
    }),
    create('votes', 'Votos de la comunidad', 'Contar calificaciones positivas', 'filter', {
      cards: shownVotes.map(item => ({ title: movieName(run, item.payload.movie_id), selected: true,
        note: `${item.payload.votes} votos · costo ${item.payload.affinity_cost?.toFixed(2) ?? '—'} · usuarios ${item.payload.voter_sample?.join(', ')}` })),
      facts: facts(['Votos válidos', 'Rating ≥ 4 dentro de la comunidad'],
        ['Candidatas evaluadas', stats.final_candidates]),
      description: 'Los usuarios mostrados sí calificaron positivamente esas películas; la tabla de votos usa todas las calificaciones válidas.',
    }),
    ...sortSteps(run, 'community', sampleIds), ...greedySteps(run, 'community'),
  ]
  return steps
}

export function buildLabSteps(run, mode) {
  if (!run) return []
  const steps = mode === 'preparation' ? preparationSteps(run)
    : mode === 'community' ? communitySteps(run) : sharedSteps(run, mode)
  const seen = new Map()
  const layoutKey = item => item.scene === 'kruskal' ? 'preparation'
    : item.scene === 'bfs' ? item.stage
      : item.scene === 'bellman' ? 'affinity' : null
  return steps.map(item => {
    const number = (seen.get(item.stage) || 0) + 1
    seen.set(item.stage, number)
    return { ...item, number, layoutKey: layoutKey(item) }
  })
}

const isUserKey = (key, nodes) => key === 'preparation' ||
  nodes.every(item => item.type === 'dataset-user')

export function buildLayoutGraphs(steps) {
  const groups = new Map()
  for (const step of steps || []) {
    if (!step.layoutKey || !step.graph?.nodes?.length) continue
    if (!groups.has(step.layoutKey)) groups.set(step.layoutKey, {
      key: step.layoutKey, engine: step.layoutKey.startsWith('preparation') ? 'neato' : 'dot',
      rankdir: step.layoutKey.startsWith('preparation') ? null : 'LR',
      directed: step.layoutKey === 'affinity',
      detail: step.layoutKey === 'affinity' || step.scene === 'bfs',
      nodes: new Map(), edges: new Map(), weights: false,
    })
    const group = groups.get(step.layoutKey)
    group.weights = group.weights || Boolean(step.graph.showWeights)
    for (const node of step.graph.nodes) {
      if (!group.nodes.has(node.id)) {
        const parts = String(node.label || '').split('·')
        const person = parts[0].trim()
        group.nodes.set(node.id, {
          id: node.id, type: node.type, source: Boolean(node.source),
          level: typeof node.level === 'number' ? node.level : null,
          label: node.type === 'dataset-user'
            ? (parts.length > 1 ? person
              : person.startsWith('Usuario ') ? person : `Usuario ${person}`)
            : node.label,
        })
      }
    }
    for (const edge of step.graph.edges || []) {
      const key = [edge.source, edge.target].sort().join('|')
      if (!group.edges.has(key)) group.edges.set(key, {
        source: edge.source, target: edge.target, weight: edge.weight,
      })
    }
  }
  return [...groups.values()].map(group => {
    const users = isUserKey(group.key, [...group.nodes.values()])
    return {
      key: group.key, engine: group.engine, rankdir: group.rankdir,
      directed: group.directed, detail: group.detail,
      nodes: [...group.nodes.values()],
      edges: [...group.edges.values()].map(edge => ({
        source: edge.source, target: edge.target,
        label: !group.weights || edge.weight == null ? null
          : users ? `1/${Math.round(1 / edge.weight)}`
            : Number(edge.weight).toFixed(2),
      })),
    }
  })
}
