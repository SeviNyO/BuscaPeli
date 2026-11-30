<template>
  <footer class="app-footer">
    <p>
      <strong>BuscaPeli</strong> · Proyecto académico de Complejidad Algorítmica de la Universidad Peruana
      de Ciencias Aplicadas (UPC), periodo 2026-20. Uso académico, no comercial.
    </p>
    <p>
      Datos: <a href="https://grouplens.org/datasets/movielens/" target="_blank" rel="noopener noreferrer">MovieLens Small (2018)</a>,
      © GroupLens Research, University of Minnesota
      (<a href="https://files.grouplens.org/datasets/movielens/ml-latest-small-README.html" target="_blank" rel="noopener noreferrer">licencia de uso</a>).
      Datos filtrados y adaptados; proyecto independiente no avalado por GroupLens.
      Metadatos: <a href="https://www.themoviedb.org" target="_blank" rel="noopener noreferrer">TMDB</a>.
      Este producto usa la API de TMDB pero no está avalado ni certificado por TMDB.
    </p>
  </footer>
</template>

<style scoped>
.app-footer {
  display: flex;
  flex-direction: column;
  gap: 6px;

  width: 100%;
  margin-top: 48px;
  padding: 18px 0 8px;

  border-top: 1px solid var(--color-border-default);

  color: var(--color-text-muted);
  font-size: 12px;
  line-height: 18px;
}

.app-footer p {
  margin: 0;
}

.app-footer strong {
  color: var(--color-text-secondary);
  font-weight: 600;
}

.app-footer a {
  color: var(--color-text-secondary);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.app-footer a:hover {
  color: var(--color-text-primary);
}
</style>
