
<script setup>
import { useRoute, useRouter } from 'vue-router'
import AppLogo from './AppLogo.vue'
import NavigationIcon from './NavigationIcon.vue'

const route = useRoute()
const router = useRouter()

const emit = defineEmits(['navigate'])

const navigation = [
  {
    label: 'Inicio',
    path: '/app/home',
    icon: 'home'
  },
  {
    label: 'Descubrir',
    path: '/app/discover',
    icon: 'discover'
  },
  {
    label: 'Para ti',
    path: '/app/recommended',
    icon: 'sparkles'
  },
  {
    label: 'Mis listas',
    path: '/app/lists',
    icon: 'lists'
  }
]

function isActive(path) {
  return route.path === path ||
    route.path.startsWith(path + '/')
}

function navigate(item) {
  router.push(item.path)
  emit('navigate')
}
</script>

<template>
  <aside class="sidebar">
    <div class="logo-wrapper">
      <AppLogo />
    </div>

    <nav class="navigation">
      <button
        v-for="item in navigation"
        :key="item.path"
        type="button"
        class="nav-item"
        :class="{ active: isActive(item.path) }"
        :aria-current="isActive(item.path) ? 'page' : undefined"
        @click="navigate(item)"
      >
        <NavigationIcon :name="item.icon" class="nav-icon" />

        <span>{{ item.label }}</span>
      </button>
    </nav>

    <div class="spacer"></div>

    <nav class="navigation secondary-nav" aria-label="Navegación secundaria">
      <button type="button" class="nav-item" :class="{active:route.path==='/graphs'}" @click="navigate({path:'/graphs'})">
        <NavigationIcon name="graph" class="nav-icon" /><span>Laboratorio de algoritmos</span>
      </button>
    </nav>
  </aside>
</template>

<style scoped>
.sidebar {
  width: 248px;
  height: 100vh;
  position: sticky;
  top: 0;
  flex-shrink: 0;

  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 6px;

  padding: 28px 16px 24px;

  background: var(--color-bg-sidebar);
  border-right: 1px solid var(--color-border-default);

  overflow-y: auto;
}

.logo-wrapper {
  padding-left: 8px;
  padding-bottom: 28px;
}

.navigation {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;

  padding: 13px 16px;

  background: transparent;
  border: none;
  text-align: left;
  border-radius: 12px;

  color: var(--color-text-secondary);

  font-family: 'Inter', sans-serif;
  font-size: 14px;
  font-weight: 600;
  line-height: 22px;
  white-space: nowrap;

  transition: background 0.2s;
}

.nav-item:hover {
  background: var(--color-bg-surface);
}

.nav-item.active {
  background: #42171d;
  border-left: 3px solid var(--color-brand-primary);
  color: var(--color-text-primary);
}

.nav-icon {
  display: block;
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.spacer {
  flex: 1;
}

.secondary-nav { border-top: 1px solid var(--color-border-default); padding-top: 16px; }
</style>
