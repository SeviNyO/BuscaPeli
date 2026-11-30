<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { useRoute } from 'vue-router'
import NavigationIcon from './NavigationIcon.vue'
import MovieSearch from './MovieSearch.vue'

defineProps({ username: { type: String, default: 'Usuario' } })
const emit = defineEmits(['logout'])
const route = useRoute()
const menu = ref(false)
const container = ref(null)
function closeOutside(event) { if (!container.value?.contains(event.target)) menu.value = false }
document.addEventListener('pointerdown', closeOutside)
onBeforeUnmount(() => document.removeEventListener('pointerdown', closeOutside))
</script>

<template>
  <header class="app-header">
    <span v-if="route.path==='/app/home'" class="header-label">Inicio</span>
    <MovieSearch v-else />
    <div ref="container" class="account-wrap">
      <button class="profile-button" type="button" aria-label="Abrir menú de cuenta"
        aria-haspopup="menu" :aria-expanded="menu" @click="menu=!menu">
        <span class="avatar"><NavigationIcon name="profile" /></span>
        <span class="username">{{username}}</span>
        <NavigationIcon name="chevron-down" class="chevron" />
      </button>
      <div v-if="menu" class="account-menu" role="menu">
        <RouterLink to="/app/profile" role="menuitem" @click="menu=false"><NavigationIcon name="profile" />Mi perfil</RouterLink>
        <RouterLink to="/graphs" role="menuitem" class="mobile-graph" @click="menu=false"><NavigationIcon name="graph" />Laboratorio de algoritmos</RouterLink>
        <button role="menuitem" @click="menu=false;emit('logout')"><NavigationIcon name="logout" />Cerrar sesión</button>
      </div>
    </div>
  </header>
</template>

<style scoped>
.app-header { display: flex; align-items: center; justify-content: space-between; gap: 16px; width: 100%; min-height: 76px; padding: 0 40px; background: var(--color-bg-app); border-bottom: 1px solid var(--color-border-default); }
.header-label { font-weight: 700; font-size: 15px; }
.account-wrap { position: relative; margin-left: auto; flex: none; }
.profile-button { display: flex; align-items: center; gap: 10px; min-height: 44px; padding: 4px 10px 4px 4px; background: var(--color-bg-surface); border: 1px solid var(--color-border-default); border-radius: 25px; color: var(--color-text-primary); }
.avatar { display: grid; place-items: center; width: 34px; height: 34px; border-radius: 50%; background: var(--color-brand-primary); }
.avatar svg { width: 19px; height: 19px; }
.chevron { width: 16px; height: 16px; }
.account-menu { position: absolute; z-index: 50; right: 0; top: calc(100% + 8px); width: 190px; padding: 8px; border-radius: 12px; background: var(--color-bg-card); border: 1px solid var(--color-border-default); box-shadow: 0 18px 42px #0009; }
.account-menu a,.account-menu button { display: flex; align-items: center; gap: 12px; width: 100%; min-height: 44px; padding: 8px; border: 0; background: transparent; border-radius: 8px; color: var(--color-text-primary); text-align: left; }
.account-menu a:hover,.account-menu button:hover { background: var(--color-bg-surface); }
.account-menu svg { width: 18px; height: 18px; }
.mobile-graph { display: none !important; }
@media(max-width:800px) { .app-header { padding: 0 16px; } .username { display: none; } }
@media(max-width:600px) { .mobile-graph { display: flex !important; } }
</style>
