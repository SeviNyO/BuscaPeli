// Laboratorio didáctico con datos ficticios fijos.
// Los pasos se construyen aquí; Graphviz solo calcula el dibujo con posiciones fijas.
const FILMS = {
  toy: { id: 1, title: 'Toy Story', genres: ['Animación', 'Comedia'],
    keywords: ['Juguetes vivos', 'Amistad', 'Rivalidad', 'Película'], average: 4.5 },
  ts2: { id: 3114, title: 'Toy Story 2', genres: ['Animación', 'Comedia'],
    keywords: ['Juguetes vivos', 'Amistad', 'Rivalidad'], average: 4.4 },
  small: { id: 1920, title: 'Small Soldiers', genres: ['Acción', 'Ciencia ficción'],
    keywords: ['Juguetes vivos', 'Rivalidad'], average: 4.0 },
  pinocchio: { id: 596, title: 'Pinocchio', genres: ['Animación', 'Fantasía'],
    keywords: ['Juguetes vivos'], average: 4.2 },
  jumanji: { id: 2, title: 'Jumanji', genres: ['Aventura', 'Fantasía'],
    keywords: ['Rivalidad'], average: 4.1 },
  shrek: { id: 4306, title: 'Shrek', genres: ['Animación', 'Comedia'],
    keywords: ['Ogros', 'Princesas'], average: 4.8 },
  nemo: { id: 6377, title: 'Finding Nemo', genres: ['Animación', 'Comedia'],
    keywords: ['Océano', 'Familia'], average: 4.6 },
  monsters: { id: 4886, title: 'Monsters Inc.', genres: ['Animación', 'Comedia'],
    keywords: ['Monstruos', 'Miedo'], average: 4.5 },
  cars: { id: 45517, title: 'Cars', genres: ['Animación', 'Comedia'],
    keywords: ['Carreras', 'Automóviles'], average: 4.2 },
  inc: { id: 8961, title: 'The Incredibles', genres: ['Animación', 'Comedia'],
    keywords: ['Superhéroes', 'Familia'], average: 4.3 },
  rat: { id: 50872, title: 'Ratatouille', genres: ['Animación', 'Comedia'],
    keywords: ['Cocina', 'Restaurantes'], average: 4.1 },
  matrix: { id: 2571, title: 'Matrix', genres: ['Acción', 'Ciencia ficción'],
    keywords: ['Realidad virtual'], average: 4.7 },
  jurassic: { id: 480, title: 'Jurassic Park', genres: ['Aventura', 'Ciencia ficción'],
    keywords: ['Dinosaurios'], average: 4.4 },
  batman: { id: 592, title: 'Batman', genres: ['Acción', 'Crimen'],
    keywords: ['Superhéroes'], average: 4.3 },
  interstellar: { id: 109487, title: 'Interstellar', genres: ['Ciencia ficción', 'Drama'],
    keywords: ['Espacio'], average: 4.6 },
  alien: { id: 1214, title: 'Alien', genres: ['Ciencia ficción', 'Terror'],
    keywords: ['Extraterrestres'], average: 4.5 },
}
const USERS = ['Ana', 'Bruno', 'Elena', 'Carla', 'Diego', 'Luis']
const movie = (key, extra = {}) => ({ id: `movie:${key}`, type: 'movie',
  label: FILMS[key].title, source: key === 'toy', ...extra })
const user = (name, extra = {}) => ({ id: `dataset-user:${name}`,
  type: 'dataset-user', label: name, ...extra })
const tag = (value, type = 'keyword') => ({ id: `${type}:${value}`, type, label: value })
const link = (source, target, label) => ({ source, target, label })
const poster = key => ({ movie_id: FILMS[key].id, tmdb_id: true,
  title: FILMS[key].title, average: FILMS[key].average })
const facts = (...items) => items.filter(item => item && item[1] !== undefined && item[1] !== null)
const legend = {
  kruskal: [
    { label: 'Comunidad', color: '#28618e' },
    { label: 'Arista actual', color: '#facc15', line: true },
    { label: 'Unión aceptada', color: '#4ade80', line: true },
    { label: 'Rechazo', color: '#f87171', line: true },
  ],
  bfs: [
    { label: 'Origen', color: '#a83b54' },
    { label: 'Nodo actual', color: '#facc15' },
    { label: 'Descubierto', color: '#4ade80' },
    { label: 'Pendiente', color: '#6f879c' },
  ],
  bellman: [
    { label: 'Origen', color: '#a83b54' },
    { label: 'Relajación actual', color: '#facc15', line: true },
    { label: 'Mejora', color: '#4ade80', line: true },
    { label: 'Sin mejora', color: '#f87171', line: true },
  ],
  intersection: [{ label: 'Compartido', color: '#4ade80' },
    { label: 'No compartido', color: '#6f879c' }],
  ranking: [{ label: 'Recomendada', color: '#4ade80' }],
  filter: [{ label: 'Aceptar', color: '#4ade80' },
    { label: 'Rechazar', color: '#f87171' }],
  votes: [{ label: 'Voto positivo', color: '#4ade80' }],
  merge: [{ label: 'Comparación', color: '#facc15' },
    { label: 'Elegida', color: '#4ade80' }],
}

function step(stage, stageLabel, algorithm, title, scene, extra = {}) {
  return {
    stage, stageLabel, algorithm, title, scene,
    description: extra.description || '',
    facts: extra.facts || [],
    legend: extra.legend || [],
    ...extra,
  }
}

// --- Kruskal + UFDS -------------------------------------------------------
const K_EDGES = [
  { a: 'Ana', b: 'Bruno', k: 4, w: '1/4' },
  { a: 'Ana', b: 'Elena', k: 3, w: '1/3' },
  { a: 'Bruno', b: 'Elena', k: 3, w: '1/3' },
  { a: 'Carla', b: 'Diego', k: 3, w: '1/3' },
  { a: 'Carla', b: 'Luis', k: 3, w: '1/3' },
  { a: 'Diego', b: 'Luis', k: 3, w: '1/3' },
  { a: 'Ana', b: 'Carla', k: 2, w: '1/2' },
]
const uid = name => `dataset-user:${name}`

function kruskalGraph(extra = {}) {
  return {
    nodes: USERS.map(name => user(name)),
    edges: K_EDGES.map(edge => link(uid(edge.a), uid(edge.b), edge.w)),
    ...extra,
  }
}

function groupMap(left = false, right = false) {
  const groups = {}
  if (left) ['Ana', 'Bruno', 'Elena'].forEach(name => { groups[uid(name)] = 0 })
  if (right) ['Carla', 'Diego', 'Luis'].forEach(name => { groups[uid(name)] = 1 })
  return groups
}

function preparationSteps() {
  const stage = 'preparation'
  const label = 'Grafo, Kruskal y UFDS'
  const active = (a, b, extra = {}) => ({ source: uid(a), target: uid(b), ...extra })
  const cards = K_EDGES.map(edge => ({ title: `${edge.a}–${edge.b}`,
    common: edge.k, weight: edge.w,
    tie: K_EDGES.filter(item => item.w === edge.w).length > 1 }))
  const finalAccepted = [['Ana', 'Bruno'], ['Ana', 'Elena'], ['Carla', 'Diego'], ['Carla', 'Luis']]
    .map(([a, b]) => [uid(a), uid(b)])
  const finalRejected = [['Bruno', 'Elena'], ['Diego', 'Luis'], ['Ana', 'Carla']]
    .map(([a, b]) => [uid(a), uid(b)])
  return [
    step(stage, label, 'Kruskal + UFDS', 'Grafo inicial de seis usuarios', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph(),
      facts: facts(['Usuarios', 6], ['Aristas', 7], ['Peso', '1 / películas compartidas']),
      legend: legend.kruskal,
      description: 'Cada arista une dos usuarios que comparten películas calificadas con 4 o más estrellas. El peso es 1/k.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Aristas ordenadas de menor a mayor peso', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph(),
      edgeCards: cards, sortedEdges: true,
      facts: facts(['Criterio', 'Peso creciente'], ['Desempate', 'Orden de los nombres']),
      legend: legend.kruskal,
      description: 'Kruskal procesará primero las parejas con más películas en común. Los empates se resuelven por los nombres de los extremos.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Cada usuario empieza en su propio conjunto', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph(),
      ufdsRows: USERS.map(name => ({ name, code: name, parent: name, rank: 0 })),
      facts: facts(['Componentes', 6], ['Parent', 'Cada usuario es su raíz']),
      legend: legend.kruskal,
      description: 'UFDS inicia con seis conjuntos independientes. Parent y Rank se muestran fuera del dibujo para no cargar los nodos.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Evaluar Ana–Bruno', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Ana', 'Bruno') }),
      validation: { pair: 'Ana–Bruno', cycle: 'No', common: 4,
        reason: 'Raíces distintas; 4 ≥ 3', accepted: true },
      facts: facts(['Películas compartidas', 4], ['Mínimo interno', 3]),
      legend: legend.kruskal,
      description: 'No forman ciclo y la pareja cumple la similitud mínima. La arista se acepta; la unión se aplica en el siguiente paso.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Unión Ana–Bruno', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Ana', 'Bruno', { accepted: true }),
        groups: groupMap(true) }),
      unionChange: { parent: { user: 'Bruno', before: 'Bruno', after: 'Ana' },
        rank: { root: 'Ana', before: 0, after: 1 } },
      facts: facts(['Comunidades', '6 → 5'], ['Bruno', 'Hijo de Ana']),
      legend: legend.kruskal,
      description: 'Bruno pasa a ser hijo de Ana. Como ambas raíces tenían Rank 0, el Rank de Ana aumenta a 1.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Evaluar Ana–Elena', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Ana', 'Elena'), groups: groupMap(true) }),
      validation: { pair: 'Ana–Elena', cycle: 'No', common: 3,
        reason: 'Ana–Elena y Bruno–Elena cumplen 3 ≥ 3', accepted: true },
      facts: facts(['Parejas a comprobar', 2], ['Ambas comparten', 3]),
      legend: legend.kruskal,
      description: 'Antes de unir hay que revisar todas las parejas entre las dos comunidades. Ana–Elena y Bruno–Elena comparten tres películas.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Unión Ana–Elena', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Ana', 'Elena', { accepted: true }),
        groups: groupMap(true) }),
      unionChange: { parent: { user: 'Elena', before: 'Elena', after: 'Ana' },
        rank: { root: 'Ana', before: 1, after: 1 } },
      facts: facts(['Comunidades', '5 → 4'], ['Rank de Ana', 'Permanece en 1']),
      legend: legend.kruskal,
      description: 'Elena se incorpora a la comunidad izquierda. El Rank de Ana no cambia porque Elena entra bajo una raíz con mayor Rank.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Rechazar Bruno–Elena por ciclo', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Bruno', 'Elena', { rejected: true }),
        groups: groupMap(true),
        path: [[uid('Bruno'), uid('Ana')], [uid('Ana'), uid('Elena')]] }),
      validation: { pair: 'Bruno–Elena', cycle: 'Sí', common: 3,
        reason: 'Bruno y Elena ya están conectados por Bruno–Ana–Elena', accepted: false },
      facts: facts(['Camino existente', 'Bruno → Ana → Elena'], ['UFDS', 'Sin cambios']),
      legend: legend.kruskal,
      description: 'La arista se rechaza en rojo discontinuo. El camino verde demuestra que ambos extremos ya comparten raíz.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Evaluar Carla–Diego', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Carla', 'Diego'), groups: groupMap(true) }),
      validation: { pair: 'Carla–Diego', cycle: 'No', common: 3,
        reason: 'Raíces distintas; 3 ≥ 3', accepted: true },
      facts: facts(['Películas compartidas', 3], ['Comunidad derecha', 'Aún separada']),
      legend: legend.kruskal,
      description: 'La comunidad derecha inicia su primera unión con la misma regla de similitud interna.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Unión Carla–Diego', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Carla', 'Diego', { accepted: true }),
        groups: groupMap(true, true) }),
      unionChange: { parent: { user: 'Diego', before: 'Diego', after: 'Carla' },
        rank: { root: 'Carla', before: 0, after: 1 } },
      facts: facts(['Comunidades', '4 → 3'], ['Diego', 'Hijo de Carla']),
      legend: legend.kruskal,
      description: 'Diego pasa a ser hijo de Carla y el Rank de Carla sube a 1.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Evaluar Carla–Luis', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Carla', 'Luis'), groups: groupMap(true, true) }),
      validation: { pair: 'Carla–Luis', cycle: 'No', common: 3,
        reason: 'Carla–Luis y Diego–Luis cumplen 3 ≥ 3', accepted: true },
      facts: facts(['Parejas a comprobar', 2], ['Ambas comparten', 3]),
      legend: legend.kruskal,
      description: 'Se revisan las dos parejas entre la comunidad {Carla, Diego} y Luis antes de aceptar la unión.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Unión Carla–Luis', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Carla', 'Luis', { accepted: true }),
        groups: groupMap(true, true) }),
      unionChange: { parent: { user: 'Luis', before: 'Luis', after: 'Carla' },
        rank: { root: 'Carla', before: 1, after: 1 } },
      facts: facts(['Comunidades', '3 → 2'], ['Rank de Carla', 'Permanece en 1']),
      legend: legend.kruskal,
      description: 'Luis se incorpora bajo Carla. La comunidad derecha queda completa y el Rank no cambia.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Rechazar Diego–Luis por ciclo', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Diego', 'Luis', { rejected: true }),
        groups: groupMap(true, true),
        path: [[uid('Diego'), uid('Carla')], [uid('Carla'), uid('Luis')]] }),
      validation: { pair: 'Diego–Luis', cycle: 'Sí', common: 3,
        reason: 'Diego y Luis ya están conectados por Diego–Carla–Luis', accepted: false },
      facts: facts(['Camino existente', 'Diego → Carla → Luis'], ['UFDS', 'Sin cambios']),
      legend: legend.kruskal,
      description: 'La tercera arista del triángulo derecho cerraría un ciclo, así que se rechaza.',
    }),
    step(stage, label, 'Kruskal + UFDS', 'Rechazar Ana–Carla por similitud interna', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ active: active('Ana', 'Carla', { rejected: true }),
        groups: groupMap(true, true) }),
      validation: { pair: 'Ana–Carla', cycle: 'No', common: 2,
        reason: 'La pareja Ana–Carla comparte 2 < 3', accepted: false },
      facts: facts(['Películas compartidas', 2], ['Restricción', 'Todas las parejas ≥ 3']),
      legend: legend.kruskal,
      description: 'Existe una conexión, pero no basta: todas las parejas entre las dos comunidades deben cumplir la restricción mínima.',
    }),
    step('final', 'Comunidades finales', 'Kruskal + UFDS', 'Dos comunidades bien separadas', 'kruskal', {
      layoutKey: 'preparation',
      graph: kruskalGraph({ groups: groupMap(true, true),
        acceptedEdges: finalAccepted, rejectedEdges: finalRejected }),
      summary: [6, 4, 2],
      summaryNotes: ['2 rechazos por ciclo', '1 rechazo por similitud interna'],
      facts: facts(['Uniones aceptadas', 4], ['Rechazos', 3]),
      legend: legend.kruskal,
      description: 'Kruskal procesó las siete aristas. El resultado didáctico son dos comunidades de tres usuarios cada una.',
    }),
  ]
}

// --- BFS -----------------------------------------------------------------
function bfsSteps(config) {
  const { key, stage, stageLabel, title: stageTitle, nodes, edges,
    root, maxDepth, weighted } = config
  const byId = Object.fromEntries(nodes.map(node => [node.id, node]))
  const adjacency = Object.fromEntries(nodes.map(node => [node.id, []]))
  for (const edge of edges) {
    adjacency[edge.source]?.push({ id: edge.target, weight: edge.label })
    adjacency[edge.target]?.push({ id: edge.source, weight: edge.label })
  }
  const distance = { [root]: 0 }
  const seen = new Set([root])
  const parent = {}
  const visited = [root]
  const queue = [root]
  const steps = []
  const name = id => byId[id]?.label || id
  const snapshot = (active, operation, extra = {}) => ({
    nodes: nodes.map(node => ({ ...node, pending: !seen.has(node.id),
      distance: distance[node.id] })),
    edges, showWeights: Boolean(weighted), queue: queue.map(name),
    queueTotal: queue.length, visited: visited.map(name),
    visitedTotal: visited.length,
    active, operation, ...extra,
  })
  const add = (title, description, active, operation, stepFacts) => {
    steps.push(step(stage, stageLabel, 'BFS', title, 'bfs', {
      layoutKey: key, graph: snapshot(active, operation),
      facts: stepFacts, legend: legend.bfs, description,
    }))
  }
  add('Inicializar la cola', `${name(root)} es el origen: distancia 0 y único elemento de la cola.`,
    { node: root }, `${name(root)} entra a la cola con distancia 0`,
    facts(['Origen', name(root)], ['Distancia', 0]))
  while (queue.length) {
    const current = queue.shift()
    add(`Extraer ${name(current)}`, 'El frente de la cola sale para examinar sus conexiones una por una.',
      { node: current }, `Sale ${name(current)} del frente de la cola`,
      facts(['Nodo extraído', name(current)], ['Vecinos', adjacency[current].length]))
    if ((distance[current] || 0) >= maxDepth) {
      add(`${name(current)} alcanzó la profundidad máxima`,
        'Se extrae el nodo, pero sus vecinos no se expanden porque pertenecen a un nivel superior al permitido.',
        { node: current }, `Sale ${name(current)} sin expandir sus vecinos`,
        facts(['Nivel', distance[current]], ['Acción', 'No expandir']))
      continue
    }
    for (const neighbor of adjacency[current]) {
      const target = neighbor.id
      if (parent[current] === target) continue
      if (seen.has(target)) {
        add(`Examinar ${name(current)} ↔ ${name(target)}`,
          'El vecino ya tenía distancia asignada; la cola no cambia y no se repite el trabajo.',
          { node: current, source: current, target, rejected: true },
          `${name(target)} ya estaba visitado`,
          facts(['Vecino', name(target)], ['Distancia conservada', distance[target]]))
      } else {
        seen.add(target)
        parent[target] = current
        distance[target] = (distance[current] || 0) + 1
        queue.push(target)
        visited.push(target)
        add(`Descubrir ${name(target)}`,
          'El vecino no estaba visitado: se registra su nivel y se coloca al final de la cola FIFO.',
          { node: current, source: current, target, accepted: true },
          `Se descubre ${name(target)} (nivel ${distance[target]}) y entra al final`,
          facts(['Nuevo nodo', name(target)], ['Distancia', distance[target]]))
      }
    }
  }
  add('La cola quedó vacía', 'Se extrajeron todos los elementos; el recorrido termina de forma natural.',
    {}, 'Cola vacía: recorrido terminado',
    facts(['Cola', 'Vacía'], ['Visitados', visited.length]))
  return steps
}

function keywordGraph() {
  const nodes = [movie('toy'), tag('Juguetes vivos'), tag('Amistad'), tag('Rivalidad'),
    movie('ts2'), movie('small'), movie('pinocchio'), movie('jumanji')]
  const id = value => `keyword:${value}`
  const edges = [
    link('movie:toy', id('Juguetes vivos')), link('movie:toy', id('Amistad')),
    link('movie:toy', id('Rivalidad')),
    link(id('Juguetes vivos'), 'movie:ts2'), link(id('Juguetes vivos'), 'movie:small'),
    link(id('Juguetes vivos'), 'movie:pinocchio'), link(id('Amistad'), 'movie:ts2'),
    link(id('Rivalidad'), 'movie:ts2'), link(id('Rivalidad'), 'movie:small'),
    link(id('Rivalidad'), 'movie:jumanji'),
  ]
  return { nodes, edges }
}

function genreGraph() {
  const nodes = [movie('toy'), tag('Animación', 'genre'), tag('Comedia', 'genre'),
    movie('ts2'), movie('pinocchio'), movie('shrek'), movie('nemo'),
    movie('monsters'), movie('cars'), movie('inc'), movie('rat')]
  const anim = 'genre:Animación'
  const comedy = 'genre:Comedia'
  const candidates = ['ts2', 'pinocchio', 'shrek', 'nemo', 'monsters', 'cars', 'inc', 'rat']
  const edges = [
    link('movie:toy', anim), link('movie:toy', comedy),
    ...candidates.map(key => link(anim, `movie:${key}`)),
    ...candidates.filter(key => key !== 'pinocchio').map(key => link(comedy, `movie:${key}`)),
  ]
  return { nodes, edges }
}

function fanGraph() {
  return {
    nodes: [movie('toy'), user('Ana'), user('Carla')],
    edges: [link('movie:toy', 'dataset-user:Ana', '0.5'),
      link('movie:toy', 'dataset-user:Carla', '1.5')],
  }
}

function restrictedGraph() {
  return {
    nodes: [movie('toy'), user('Ana'), movie('cars'), movie('inc'),
      movie('rat'), movie('matrix'), movie('jurassic')],
    edges: [
      link('movie:toy', 'dataset-user:Ana', '0.5'),
      link('dataset-user:Ana', 'movie:cars', '0.5'),
      link('dataset-user:Ana', 'movie:inc', '1.0'),
      link('dataset-user:Ana', 'movie:rat', '1.5'),
      link('dataset-user:Ana', 'movie:matrix', '1.5'),
      link('dataset-user:Ana', 'movie:jurassic', '1.5'),
    ],
  }
}

// --- Temáticas -----------------------------------------------------------
function keywordSteps() {
  const mk = keywordGraph()
  const steps = []
  const stage = 'seed'
  const seed = FILMS.toy
  steps.push(step('seed', 'Película de origen', 'Toy Story', 'Película de origen', 'seed', {
    movie: poster('toy'), chips: seed.keywords, facts: facts(['Película', 'Toy Story (1995)']),
    description: 'Toy Story será la semilla de los tres recomendadores. Sus temáticas narrativas son el punto de partida.',
  }))
  steps.push(step('keywords', 'Filtrado de keywords', 'Filtro didáctico',
    'Seleccionar keywords útiles', 'filter', {
      cards: seed.keywords.map(name => ({ title: name,
        selected: name !== 'Película',
        note: name === 'Película' ? 'Descartada: término genérico de la stoplist' : 'Se conserva para el BFS' })),
      facts: facts(['Seleccionadas', 3], ['Descartada', 'Película']),
      legend: legend.filter,
      description: '«Película» aparece en demasiados títulos y no distingue historias; se descarta antes de recorrer el grafo.',
    }))
  steps.push(...bfsSteps({ key: 'keyword', stage: 'bfs', stageLabel: 'BFS de temáticas',
    title: 'BFS de temáticas', nodes: mk.nodes, edges: mk.edges,
    root: 'movie:toy', maxDepth: 2, weighted: false }))
  const shared = {
    ts2: ['Juguetes vivos', 'Amistad', 'Rivalidad'],
    small: ['Juguetes vivos', 'Rivalidad'],
    pinocchio: ['Juguetes vivos'],
    jumanji: ['Rivalidad'],
  }
  for (const key of ['ts2', 'small', 'pinocchio', 'jumanji']) {
    const common = shared[key]
    steps.push(step('intersection', 'Intersección de temáticas', 'Intersección de conjuntos',
      `Toy Story ∩ ${FILMS[key].title}`, 'intersection', {
        sets: { sourceTitle: 'Toy Story', candidateTitle: FILMS[key].title,
          source: ['Juguetes vivos', 'Amistad', 'Rivalidad'], candidate: FILMS[key].keywords,
          shared: common, count: common.length },
        facts: facts(['Temáticas compartidas', common.length],
          ['Géneros compartidos', FILMS[key].genres.filter(g => seed.genres.includes(g)).length]),
        legend: legend.intersection,
        description: 'Las etiquetas verdes son la intersección. Ese número será la clave principal de Merge Sort.',
      }))
  }
  steps.push(...keywordMergeSteps())
  steps.push(step('top', 'Selección Top-3', 'Top-3 temático', 'Historias similares', 'ranking', {
    cards: [
      { title: 'Toy Story 2', movie: poster('ts2'), note: '3 temáticas compartidas' },
      { title: 'Small Soldiers', movie: poster('small'), note: '2 temáticas compartidas' },
      { title: 'Pinocchio', movie: poster('pinocchio'), note: '1 temática compartida' },
    ],
    facts: facts(['Primera', 'Toy Story 2'], ['Última', 'Pinocchio']),
    legend: legend.ranking,
    description: 'Small Soldiers se recomienda aunque no comparta géneros: este recomendador prioriza las temáticas. Jumanji queda cuarta por el desempate de géneros.',
  }))
  return steps
}

// --- Géneros -------------------------------------------------------------
function genreSteps() {
  const mk = genreGraph()
  const steps = []
  steps.push(step('seed', 'Película de origen', 'Toy Story', 'Película de origen', 'seed', {
    movie: poster('toy'), chips: ['Animación', 'Comedia'],
    facts: facts(['Géneros válidos', 'Animación, Comedia']),
    description: 'Para este recomendador solo importan los géneros de Toy Story, no sus temáticas.',
  }))
  steps.push(step('genres', 'Filtrado de géneros', 'Géneros válidos', 'Elegir los géneros del origen', 'filter', {
    cards: [{ title: 'Animación', selected: true, note: 'Género compartido por las candidatas' },
      { title: 'Comedia', selected: true, note: 'Género compartido por casi todas' }],
    facts: facts(['Géneros', 2], ['Criterio', 'Coincidencia de géneros']),
    legend: legend.filter,
    description: 'Se conservan los dos géneros de Toy Story. Las candidatas necesitan al menos uno para aparecer en el BFS.',
  }))
  steps.push(...bfsSteps({ key: 'genre', stage: 'bfs', stageLabel: 'BFS de géneros',
    title: 'BFS de géneros', nodes: mk.nodes, edges: mk.edges,
    root: 'movie:toy', maxDepth: 2, weighted: false }))
  const candidates = ['ts2', 'pinocchio', 'shrek', 'nemo', 'monsters', 'cars', 'inc', 'rat']
  for (const key of candidates) {
    const common = FILMS[key].genres.filter(name => FILMS.toy.genres.includes(name))
    steps.push(step('intersection', 'Intersección de géneros', 'Intersección de conjuntos',
      `Toy Story ∩ ${FILMS[key].title}`, 'intersection', {
        sets: { sourceTitle: 'Toy Story', candidateTitle: FILMS[key].title,
          source: ['Animación', 'Comedia'], candidate: FILMS[key].genres,
          shared: common, count: common.length },
        facts: facts(['Géneros compartidos', common.length], ['Promedio', FILMS[key].average]),
        legend: legend.intersection,
        description: 'Pinocchio solo comparte Animación; las demás comparten los dos géneros y se separarán por promedio.',
      }))
  }
  steps.push(...genreMergeSteps())
  steps.push(step('top', 'Selección Top-3', 'Top-3 por géneros', 'Clasificación similar', 'ranking', {
    cards: [
      { title: 'Shrek', movie: poster('shrek'), note: '2 géneros · promedio 4.8' },
      { title: 'Finding Nemo', movie: poster('nemo'), note: '2 géneros · promedio 4.6' },
      { title: 'Monsters Inc.', movie: poster('monsters'), note: '2 géneros · promedio 4.5' },
    ],
    facts: facts(['Primera', 'Shrek'], ['Desempate', 'Promedio']),
    legend: legend.ranking,
    description: 'Las tres comparten Animación y Comedia. El promedio decide entre las candidatas con dos coincidencias.',
  }))
  return steps
}

// --- Comunidad -----------------------------------------------------------
function communitySteps() {
  const steps = []
  const fan = fanGraph()
  const fanSteps = bfsSteps({ key: 'fans', stage: 'fans', stageLabel: 'BFS de fans',
    title: 'BFS de fans', nodes: fan.nodes, edges: fan.edges,
    root: 'movie:toy', maxDepth: 1, weighted: true })
  fanSteps[0].facts = facts(['Fans directos', 'Ana y Carla'],
    ['Peso', '5.5 − calificación'])
  fanSteps[0].description = 'Ana calificó Toy Story con 5 (peso 0.5) y Carla con 4 (peso 1.5). Ambas son fans directos y entran en la cola.'
  steps.push(...fanSteps)
  steps.push(step('community', 'Comunidad dominante', 'Kruskal + UFDS',
    'Reutilizar las comunidades de Preparación', 'communities', {
      layoutKey: 'preparation',
      graph: { nodes: USERS.map(name => user(name, {
        role: name === 'Ana' || name === 'Carla' ? 'selected' : undefined })),
      edges: K_EDGES.map(edge => link(uid(edge.a), uid(edge.b), edge.w)),
      groups: groupMap(true, true), dimGroups: [1] },
      communities: [
        { id: 1, rating_sum: 5, fans: 1, size: 3, members: ['Ana', 'Bruno', 'Elena'], selected: true },
        { id: 2, rating_sum: 4, fans: 1, size: 3, members: ['Carla', 'Diego', 'Luis'], selected: false },
      ],
      facts: facts(['Comunidad elegida', '1'], ['Criterio', 'Mayor suma de ratings']),
      legend: legend.kruskal,
      description: 'Ana y Carla son fans directos, pero solo la comunidad 1 tiene la mayor suma de calificaciones positivas de Toy Story.',
    }))
  steps.push(step('community', 'Fans y peers', 'Kruskal + UFDS',
    'Fan seleccionado y usuarios que aportan votos', 'communities', {
      layoutKey: 'preparation',
      graph: { nodes: USERS.map(name => user(name, {
        role: name === 'Ana' ? 'selected' : ['Bruno', 'Elena'].includes(name) ? 'peer' : undefined })),
      edges: K_EDGES.map(edge => link(uid(edge.a), uid(edge.b), edge.w)),
      groups: groupMap(true, true), dimGroups: [1] },
      communities: [
        { id: 1, rating_sum: 5, fans: 1, size: 3, members: ['Ana', 'Bruno', 'Elena'], selected: true },
      ],
      people: [{ label: 'Fan seleccionado', users: ['Ana'] },
        { label: 'Peers de la comunidad', users: ['Bruno', 'Elena'] }],
      facts: facts(['Fan', 'Ana'], ['Peers', 'Bruno y Elena']),
      legend: legend.kruskal,
      description: 'Ana descubre candidatas; los tres integrantes pueden aportar votos y conexiones al subgrafo de Bellman-Ford.',
    }))
  const restricted = restrictedGraph()
  steps.push(...bfsSteps({ key: 'restricted', stage: 'restricted', stageLabel: 'BFS restringido',
    title: 'BFS restringido', nodes: restricted.nodes, edges: restricted.edges,
    root: 'movie:toy', maxDepth: 2, weighted: true }))
  steps.push(step('filter', 'Filtro de géneros', 'Filtro didáctico',
    'Matrix y Jurassic Park quedan fuera', 'filter', {
      layoutKey: 'restricted',
      graph: { nodes: restricted.nodes.map(node => {
        if (node.id === 'movie:matrix' || node.id === 'movie:jurassic')
          return { ...node, role: 'rejected' }
        if (node.type === 'movie' && node.id !== 'movie:toy') return { ...node, role: 'accepted' }
        return node
      }), edges: restricted.edges, showWeights: true },
      cards: [
        { title: 'Cars', selected: true, note: '2/2 géneros · aceptar' },
        { title: 'The Incredibles', selected: true, note: '2/2 géneros · aceptar' },
        { title: 'Ratatouille', selected: true, note: '2/2 géneros · aceptar' },
        { title: 'Matrix', selected: false, note: '0/2 géneros · rechazar' },
        { title: 'Jurassic Park', selected: false, note: '0/2 géneros · rechazar' },
      ],
      facts: facts(['Aceptadas', 3], ['Rechazadas', 2]),
      legend: legend.filter,
      description: 'Matrix fue descubierta porque Ana la calificó bien, pero no comparte Animación ni Comedia. No pasa a Bellman-Ford.',
    }))
  steps.push(...bellmanSteps())
  steps.push(step('votes', 'Conteo de votos', 'Votos colaborativos',
    'Votos positivos de la comunidad', 'votes', {
      cards: [
        { title: 'Cars', selected: true, note: 'Ana 5 · Bruno 5 · Elena 4 → 3 votos' },
        { title: 'The Incredibles', selected: true, note: 'Ana 4.5 · Bruno 4.5 → 2 votos' },
        { title: 'Ratatouille', selected: true, note: 'Ana 4 → 1 voto' },
      ],
      facts: facts(['Votos', 'Uno por usuario y película'],
        ['Criterio', 'Calificación ≥ 4']),
      legend: legend.votes,
      description: 'La suma de calificaciones no es lo mismo que el número de votos: cada usuario aporta como máximo un voto por película.',
    }))
  steps.push(...communityMergeSteps())
  steps.push(step('top', 'Selección Top-3', 'Top-3 colaborativo', 'Gustos similares', 'ranking', {
    cards: [
      { title: 'Cars', movie: poster('cars'), note: 'Costo 1.0 · 3 votos' },
      { title: 'The Incredibles', movie: poster('inc'), note: 'Costo 1.5 · 2 votos' },
      { title: 'Ratatouille', movie: poster('rat'), note: 'Costo 2.0 · 1 voto' },
    ],
    facts: facts(['Menor costo', 'Cars'], ['Más votos', 'Cars']),
    legend: legend.ranking,
    description: 'Las tres superaron el filtro de géneros y recibieron votos de la comunidad dominante. Matrix y Jurassic Park quedaron antes.',
  }))
  steps.push(step('compare', 'Comparación final', 'Tres recomendadores',
    'Cada algoritmo responde una pregunta distinta', 'compare', {
      cards: [
        { title: 'Temáticas', movie: poster('ts2'), group: 'Historias similares',
          note: 'Toy Story 2 (3) · Small Soldiers (2) · Pinocchio (1)' },
        { title: 'Géneros', movie: poster('shrek'), group: 'Clasificación similar',
          note: 'Shrek (4.8) · Finding Nemo (4.6) · Monsters Inc. (4.5)' },
        { title: 'Comunidad', movie: poster('cars'), group: 'Gustos similares',
          note: 'Cars (1.0) · The Incredibles (1.5) · Ratatouille (2.0)' },
      ],
      facts: facts(['Coincidencias', 'Ninguna película en los tres rankings']),
      legend: [],
      description: 'Los tres rankings son distintos porque cada método usa otra señal: keywords, géneros o gustos de usuarios parecidos.',
    }))
  steps.push(step('compare', 'Comparación final', 'Tres recomendadores',
    '¿Por qué no recomendamos Matrix?', 'compare', {
      cards: [
        { title: 'Matrix · Temáticas', movie: poster('matrix'),
          note: 'No comparte ninguna keyword seleccionada.' },
        { title: 'Matrix · Géneros',
          note: 'No comparte Animación ni Comedia.' },
        { title: 'Matrix · Comunidad',
          note: 'Fue descubierta en el BFS, pero el filtro de géneros la descartó.' },
      ],
      facts: facts(['Temáticas', 'Sin coincidencias'], ['Géneros', 'Sin coincidencias'],
        ['Comunidad', 'Descartada antes de Bellman-Ford']),
      legend: [],
      description: 'Descubrir una película no implica recomendarla: debe superar la intersección o el filtro correspondiente.',
    }))
  return steps
}

// --- Merge Sort ----------------------------------------------------------
const merge = (phase, cards, extra = {}) => ({ phase, cards,
  labels: extra.labels || ['valor'], criterion: extra.criterion || '', ...extra })

function sortStageSteps(stage, stageLabel, cards, config) {
  const { labels, criterion, middle, comparisons, tie, ordered } = config
  const steps = []
  steps.push(step(stage, stageLabel, 'Merge Sort', '1. Arreglo inicial', 'sort', {
    cards, merge: merge('input', cards, { labels, criterion }),
    facts: facts(['Elementos', cards.length]), legend: legend.merge,
    description: 'Este es el arreglo de entrada del ordenamiento, en el orden en que llegó.',
  }))
  steps.push(step(stage, stageLabel, 'Merge Sort', '2. Dividir en dos mitades', 'sort', {
    cards: cards.map((card, index) => ({ ...card, group: index < middle ? 'Izquierda' : 'Derecha' })),
    merge: merge('split', cards, { labels, criterion, middle }),
    facts: facts(['Mitad izquierda', middle], ['Mitad derecha', cards.length - middle]),
    legend: legend.merge,
    description: 'Merge Sort divide el arreglo hasta llegar a sublistas de un elemento.',
  }))
  steps.push(step(stage, stageLabel, 'Merge Sort', '3. Sublistas de un elemento', 'sort', {
    cards: cards.map(card => ({ ...card, group: '1 elemento' })),
    merge: merge('single', cards, { labels, criterion }),
    facts: facts(['Caso base', 'Una película por sublista']), legend: legend.merge,
    description: 'Una sublista de un elemento ya está ordenada y puede combinarse con otra.',
  }))
  comparisons.forEach((item, index) => {
    steps.push(step(stage, stageLabel, 'Merge Sort', `${4 + index}. Comparar`, 'sort', {
      cards: item.cards.map(card => ({ ...card, emphasis: true })),
      merge: merge('compare', item.cards, { labels, criterion,
        comparison: item.text, winner: item.winner }),
      facts: facts(['Ganadora', item.cards[item.winner].title]), legend: legend.merge,
      description: 'Se aplica el criterio en orden: solo se pasa al siguiente cuando hay empate.',
    }))
  })
  if (tie) {
    steps.push(step(stage, stageLabel, 'Merge Sort', 'Desempate real', 'sort', {
      cards: tie.cards.map(card => ({ ...card, emphasis: true })),
      merge: merge('compare', tie.cards, { labels, criterion,
        comparison: tie.text, winner: tie.winner }),
      facts: facts(['Criterio decisivo', tie.criterion]), legend: legend.merge,
      description: 'El primer criterio empata; el siguiente valor rompe el empate sin inventar datos.',
    }))
  }
  steps.push(step(stage, stageLabel, 'Merge Sort', 'Combinar las sublistas', 'sort', {
    cards: ordered.map(card => ({ ...card, group: 'Combinada' })),
    merge: merge('combine', ordered, { labels, criterion }),
    facts: facts(['Películas combinadas', ordered.length]), legend: legend.merge,
    description: 'Las dos sublistas se recorren y se elige la clave prioritaria de cada una.',
  }))
  steps.push(step(stage, stageLabel, 'Merge Sort', 'Arreglo ordenado', 'sort', {
    cards: ordered.map(card => ({ ...card, selected: true })),
    merge: merge('result', ordered, { labels, criterion }),
    facts: facts(['Orden final', ordered.map(card => card.title).join(' → ')]),
    legend: legend.merge,
    description: 'El resultado coincide con la regla de ordenamiento explicada arriba.',
  }))
  return steps
}

function keywordMergeSteps() {
  const card = (key, keywords, genres, average) => ({ id: key, title: FILMS[key].title,
    values: [keywords, genres, average] })
  const cards = [card('jumanji', 1, 0, 4.1), card('small', 2, 0, 4.0),
    card('pinocchio', 1, 1, 4.2), card('ts2', 3, 2, 4.4)]
  const ordered = [cards[3], cards[1], cards[2], cards[0]]
  return sortStageSteps('merge', 'Merge Sort de temáticas', cards, {
    labels: ['temáticas', 'géneros', 'promedio'], middle: 2,
    criterion: 'Más temáticas → más géneros → mayor promedio → título',
    comparisons: [
      { cards: [cards[1], cards[0]], winner: 0, text: '2 temáticas > 1 temática' },
      { cards: [cards[3], cards[0]], winner: 0, text: '3 temáticas > 1 temática' },
      { cards: [cards[3], cards[1]], winner: 0, text: '3 temáticas > 2 temáticas' },
    ],
    tie: { cards: [cards[2], cards[0]], winner: 0, criterion: 'Géneros compartidos',
      text: 'Empate a 1 temática: Pinocchio 1 género > Jumanji 0 géneros' },
    ordered,
  })
}

function genreMergeSteps() {
  const inputOrder = ['ts2', 'pinocchio', 'shrek', 'nemo', 'monsters', 'cars', 'inc', 'rat']
  const cards = inputOrder.map(key => ({ id: key, title: FILMS[key].title,
    values: [FILMS[key].genres.filter(name => FILMS.toy.genres.includes(name)).length,
      FILMS[key].average] }))
  const byKey = Object.fromEntries(cards.map(card => [card.id, card]))
  const ordered = ['shrek', 'nemo', 'monsters', 'ts2', 'inc', 'cars', 'rat', 'pinocchio']
    .map(key => byKey[key])
  return sortStageSteps('merge', 'Merge Sort de géneros', cards, {
    labels: ['géneros', 'promedio'], middle: 4,
    criterion: 'Más géneros → mayor promedio → título',
    comparisons: [
      { cards: [byKey.shrek, byKey.pinocchio], winner: 0, text: '2 géneros > 1 género' },
      { cards: [byKey.shrek, byKey.nemo], winner: 0, text: 'Empate a 2 géneros: promedio 4.8 > 4.6' },
    ],
    ordered,
  })
}

function communityMergeSteps() {
  const card = (key, cost, votes) => ({ id: key, title: FILMS[key].title,
    values: [cost, votes] })
  const cards = [card('rat', 2.0, 1), card('cars', 1.0, 3), card('inc', 1.5, 2)]
  const ordered = [cards[1], cards[2], cards[0]]
  return sortStageSteps('merge', 'Merge Sort colaborativo', cards, {
    labels: ['costo', 'votos'], middle: 2,
    criterion: 'Menor costo → más votos → título',
    comparisons: [
      { cards: [cards[1], cards[0]], winner: 0, text: '1.0 < 2.0' },
      { cards: [cards[2], cards[0]], winner: 0, text: '1.5 < 2.0' },
      { cards: [cards[1], cards[2]], winner: 0, text: '1.0 < 1.5' },
    ],
    ordered,
  })
}

// --- Bellman-Ford --------------------------------------------------------
const BF_NODES = ['toy', 'ana', 'inc', 'cars', 'rat', 'bruno', 'elena']
const BF_EDGES = [
  ['toy', 'ana', 0.5], ['ana', 'toy', 0.5],
  ['ana', 'inc', 1.0], ['inc', 'ana', 1.0],
  ['inc', 'bruno', 1.0], ['bruno', 'inc', 1.0],
  ['bruno', 'cars', 0.5], ['cars', 'bruno', 0.5],
  ['ana', 'cars', 0.5], ['cars', 'ana', 0.5],
  ['ana', 'rat', 1.5], ['rat', 'ana', 1.5],
  ['cars', 'elena', 1.5], ['elena', 'cars', 1.5],
]
const BF_ORDER = ['toy-ana', 'ana-inc', 'inc-bruno', 'bruno-cars', 'ana-cars',
  'ana-rat', 'cars-elena', 'cars-bruno', 'bruno-inc', 'inc-ana', 'cars-ana',
  'rat-ana', 'ana-toy', 'elena-cars']
const bfId = key => key.startsWith('dataset-user:') || key.startsWith('movie:') ? key
  : ['ana', 'bruno', 'elena'].includes(key)
    ? `dataset-user:${key[0].toUpperCase()}${key.slice(1)}` : `movie:${key}`
const bfName = key => key.startsWith('dataset-user:') ? key.split(':')[1]
  : FILMS[key.split(':')[1]]?.title || key

function bellmanGraph(distance, active, extra = {}) {
  const kind = key => ['toy', 'inc', 'cars', 'rat'].includes(key) ? 'movie' : 'dataset-user'
  return {
    nodes: BF_NODES.map(key => ({
      id: bfId(key), type: kind(key),
      label: key === 'toy' ? FILMS.toy.title : ['inc', 'cars', 'rat'].includes(key)
        ? FILMS[key].title : key[0].toUpperCase() + key.slice(1),
      source: key === 'toy',
      detail: `costo ${distance[key] == null ? '∞' : Number(distance[key]).toFixed(2)}`,
    })),
    edges: [['toy', 'ana', '0.5'], ['ana', 'inc', '1.0'], ['ana', 'cars', '0.5'],
      ['ana', 'rat', '1.5'], ['bruno', 'cars', '0.5'], ['bruno', 'inc', '1.0'],
      ['elena', 'cars', '1.5']].map(([a, b, label]) =>
      link(bfId(a), bfId(b), label)),
    showWeights: true, active, ...extra,
  }
}

function bellmanSteps() {
  const stage = 'bellman'
  const stageLabel = 'Bellman-Ford'
  const distance = { toy: 0 }
  const steps = []
  const title = key => key === 'toy' ? FILMS.toy.title
    : ['inc', 'cars', 'rat'].includes(key) ? FILMS[key].title
      : key[0].toUpperCase() + key.slice(1)
  steps.push(step(stage, stageLabel, 'Bellman-Ford', 'Inicializar distancias', 'bellman', {
    layoutKey: 'bellman', graph: bellmanGraph(distance, {}),
    facts: facts(['Toy Story', 0], ['Los demás', '∞']), legend: legend.bellman,
    description: 'Solo el origen tiene distancia 0. Las demás distancias son infinito antes de relajar aristas.',
  }))
  const pathTo = key => {
    const parent = { ana: 'toy', inc: 'ana', bruno: 'inc', cars: 'ana', rat: 'ana', elena: 'cars' }
    const chain = [key]
    while (parent[chain[0]] && chain.length < 6) chain.unshift(parent[chain[0]])
    return chain
  }
  const relax = (from, to, weight, pass = 1) => {
    const before = distance[to] ?? null
    const fromDistance = distance[from] ?? null
    const proposed = fromDistance == null ? Infinity : fromDistance + weight
    const improves = fromDistance != null && (before == null || proposed < before - 1e-9)
    if (improves) distance[to] = proposed
    const extra = {}
    if (improves && from === 'bruno' && to === 'cars')
      extra.path = [['toy', 'ana'], ['ana', 'inc'], ['inc', 'bruno'], ['bruno', 'cars']]
        .map(([a, b]) => [bfId(a), bfId(b)])
    if (improves && from === 'ana' && to === 'cars')
      extra.path = [['toy', 'ana'], ['ana', 'cars']].map(([a, b]) => [bfId(a), bfId(b)])
    const calculation = { from: fromDistance, weight, proposed,
      before, decision: improves ? 'Mejora' : 'No mejora' }
    steps.push(step(stage, stageLabel, 'Bellman-Ford',
      `Relajar ${title(from)} → ${title(to)}`, 'bellman', {
        layoutKey: 'bellman',
        graph: bellmanGraph(distance, { source: bfId(from), target: bfId(to),
          accepted: improves, rejected: !improves }, { ...extra, calculation }),
        calculation,
        facts: facts(['Pasada', pass], ['Distancia anterior', before == null ? '∞' : before],
          ['Propuesta', fromDistance == null ? '∞' : proposed],
          ['Decisión', improves ? 'Actualizar' : 'Conservar']),
        legend: legend.bellman,
        description: improves
          ? (to === 'cars' && from === 'ana'
            ? 'La ruta directa Ana → Cars cuesta 1.0 y mejora el 3.0 anterior. El predecesor de Cars cambia de Bruno a Ana.'
            : 'El costo propuesto es menor que la distancia guardada; se actualiza la distancia y el predecesor.')
          : 'La propuesta no mejora la distancia existente; se conserva el valor anterior y no cambia el predecesor.',
      }))
  }
  for (const id of BF_ORDER) {
    const [from, to] = id.split('-')
    const weight = BF_EDGES.find(([a, b]) => a === from && b === to)[2]
    relax(from, to, weight, 1)
  }
  steps.push(step(stage, stageLabel, 'Bellman-Ford', 'Segunda pasada sin mejoras', 'bellman', {
    layoutKey: 'bellman', graph: bellmanGraph(distance, {}),
    facts: facts(['Pasada', 2], ['Mejoras', 0]), legend: legend.bellman,
    description: 'Se recorre otra vez el conjunto de aristas y ninguna distancia disminuye. Bellman-Ford puede detenerse.',
  }))
  const paths = [
    { key: 'cars', chain: ['toy', 'ana', 'cars'], cost: 1.0 },
    { key: 'inc', chain: ['toy', 'ana', 'inc'], cost: 1.5 },
    { key: 'rat', chain: ['toy', 'ana', 'rat'], cost: 2.0 },
  ]
  for (const item of paths) {
    steps.push(step(stage, stageLabel, 'Bellman-Ford',
      `Camino mínimo hacia ${FILMS[item.key].title}`, 'bellman', {
        layoutKey: 'bellman',
        graph: bellmanGraph(distance, {}, { path: item.chain.slice(1)
          .map((key, index) => [bfId(item.chain[index]), bfId(key)]),
        pathCost: item.cost }),
        pathCost: item.cost,
        facts: facts(['Camino', item.chain.map(key => title(key)).join(' → ')],
          ['Costo', item.cost]), legend: legend.bellman,
        description: 'El camino verde une los predecesores reales. Su suma coincide con la distancia mínima mostrada.',
      }))
  }
  return steps
}

// --- Layout --------------------------------------------------------------
const POSITIONS = {
  preparation: { height: 400, points: {
    'dataset-user:Ana': [200, 90], 'dataset-user:Bruno': [90, 310],
    'dataset-user:Elena': [310, 310], 'dataset-user:Carla': [600, 90],
    'dataset-user:Diego': [490, 310], 'dataset-user:Luis': [710, 310] } },
  keyword: { height: 420, points: {
    'movie:toy': [110, 210], 'keyword:Juguetes vivos': [390, 80],
    'keyword:Amistad': [390, 210], 'keyword:Rivalidad': [390, 340],
    'movie:ts2': [690, 65], 'movie:small': [690, 150],
    'movie:pinocchio': [690, 255], 'movie:jumanji': [690, 350] } },
  genre: { height: 600, points: {
    'movie:toy': [110, 280], 'genre:Animación': [370, 160],
    'genre:Comedia': [370, 400], 'movie:ts2': [690, 60],
    'movie:pinocchio': [690, 135], 'movie:shrek': [690, 210],
    'movie:nemo': [690, 285], 'movie:monsters': [690, 360],
    'movie:cars': [690, 435], 'movie:inc': [690, 510],
    'movie:rat': [690, 585] } },
  fans: { height: 400, points: {
    'movie:toy': [150, 200], 'dataset-user:Ana': [560, 110],
    'dataset-user:Carla': [560, 290] } },
  restricted: { height: 460, points: {
    'movie:toy': [110, 230], 'dataset-user:Ana': [390, 230],
    'movie:cars': [770, 80], 'movie:inc': [770, 160],
    'movie:rat': [770, 240], 'movie:matrix': [770, 320],
    'movie:jurassic': [770, 400] } },
  bellman: { height: 450, points: {
    'movie:toy': [80, 225], 'dataset-user:Ana': [250, 225],
    'movie:inc': [480, 70], 'movie:cars': [480, 225],
    'movie:rat': [480, 380], 'dataset-user:Bruno': [720, 70],
    'dataset-user:Elena': [720, 300] } },
}

export function demoLayoutGraphs(steps) {
  const groups = new Map()
  for (const item of steps || []) {
    if (!item.layoutKey || !item.graph?.nodes?.length) continue
    if (!groups.has(item.layoutKey)) {
      const key = item.layoutKey
      groups.set(key, {
        key, engine: 'neato', directed: false,
        detail: ['keyword', 'genre', 'fans', 'restricted', 'bellman'].includes(key),
        detail_label: key === 'bellman' ? 'costo' : 'distancia',
        height: POSITIONS[key]?.height || 400,
        nodes: new Map(), edges: new Map(),
      })
    }
    const group = groups.get(item.layoutKey)
    for (const node of item.graph.nodes) {
      if (!group.nodes.has(node.id)) group.nodes.set(node.id, {
        id: node.id, type: node.type, source: Boolean(node.source),
        label: node.label })
    }
    for (const edge of item.graph.edges || []) {
      const pair = [edge.source, edge.target].sort().join('|')
      if (!group.edges.has(pair)) group.edges.set(pair, {
        source: edge.source, target: edge.target,
        label: edge.label ?? null })
    }
  }
  return [...groups.values()].map(group => ({
    ...group,
    nodes: [...group.nodes.values()].map(node => {
      const point = POSITIONS[group.key]?.points?.[node.id]
      return point ? { ...node, x: point[0], y: point[1] } : node
    }),
    edges: [...group.edges.values()],
  }))
}

export function buildDemoSteps(tab) {
  if (tab === 'preparation') return preparationSteps()
  if (tab === 'keyword') return keywordSteps()
  if (tab === 'genre') return genreSteps()
  return communitySteps()
}
