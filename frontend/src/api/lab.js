import { api } from './client'

export const labConfiguration = () => api('/lab/configuration')
export const labStatistics = () => api('/lab/statistics')
export const labExamples = () => api('/lab/examples')
export const labGraph = (kind, mode, movieId) =>
  api(`/lab/graph?${new URLSearchParams({
    kind, mode, ...(movieId ? { movie_id: movieId } : {}),
  })}`)
export const labRun = payload =>
  api('/lab/run', { method: 'POST', body: JSON.stringify(payload) })
export const labLayout = payload =>
  api('/lab/layout', { method: 'POST', body: JSON.stringify(payload) })
