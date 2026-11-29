import { api } from './client'

export const graphOverview = type => api(`/graphs/overview?type=${encodeURIComponent(type)}`)
export const graphAccounts = (search = '', page = 1) =>
  api(`/graphs/accounts?${new URLSearchParams({ search, page })}`)
export const accountNetwork = (id, minRating = 4, limit = 50) =>
  api(`/graphs/accounts/${encodeURIComponent(id)}/network?${new URLSearchParams({ minRating, limit })}`)
export const accountRecommendationPaths = (id, limit = 8) =>
  api(`/graphs/accounts/${encodeURIComponent(id)}/recommendation-paths?${new URLSearchParams({ limit })}`)
export const accountGenres = (id, genre = '', limit = 20) =>
  api(`/graphs/accounts/${encodeURIComponent(id)}/genres?${new URLSearchParams({ genre, limit })}`)
export const movieNetwork = (id, type, limit = 12) =>
  api(`/graphs/movies/${encodeURIComponent(id)}/network?${new URLSearchParams({ type, limit })}`)
