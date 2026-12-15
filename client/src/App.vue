<template>
  <div class="app-shell">
    <aside
      id="app-sidebar"
      class="sidebar"
      :class="{ 'is-collapsed': iconsOnly, 'is-mobile': isMobile, 'is-open': drawerOpen }"
      aria-label="Primary"
    >
      <div class="sidebar-brand">
        <svg
          class="brand-mark"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M12 2l9 5v10l-9 5-9-5V7l9-5zM12 12l9-5M12 12v10M12 12L3 7" />
        </svg>
        <div class="brand-text">
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-sub">{{ t('nav.subtitle') }}</span>
        </div>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          :exact-active-class="item.exact ? 'is-active' : undefined"
          :active-class="item.exact ? undefined : 'is-active'"
          class="nav-item"
          :title="iconsOnly ? navLabel(item) : undefined"
        >
          <svg
            class="nav-icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.75"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path :d="item.icon" />
          </svg>
          <span class="nav-label">{{ navLabel(item) }}</span>
        </router-link>
      </nav>

      <!-- Footer is outside the scrolling nav so the dropdowns are not clipped -->
      <div class="sidebar-footer">
        <!-- title falls through to the component root: tooltip only matters in icons-only mode -->
        <LanguageSwitcher :title="iconsOnly ? 'Language' : undefined" />
        <ProfileMenu
          :title="iconsOnly ? 'Profile' : undefined"
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
        <button
          v-if="!isMobile"
          class="collapse-toggle"
          type="button"
          :aria-expanded="!iconsOnly"
          aria-controls="app-sidebar"
          :title="iconsOnly ? 'Expand sidebar' : 'Collapse sidebar'"
          @click="toggleCollapsed"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="1.75"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path :d="iconsOnly ? 'M13 5l7 7-7 7M5 5l7 7-7 7' : 'M11 19l-7-7 7-7M19 19l-7-7 7-7'" />
          </svg>
          <span class="nav-label">{{ iconsOnly ? 'Expand' : 'Collapse' }}</span>
        </button>
      </div>
    </aside>

    <div v-if="isMobile && drawerOpen" class="sidebar-backdrop" @click="closeDrawer"></div>

    <div class="content">
      <div v-if="isMobile" class="mobile-bar">
        <button
          class="menu-btn"
          type="button"
          aria-label="Open navigation"
          aria-controls="app-sidebar"
          :aria-expanded="drawerOpen"
          @click="drawerOpen = true"
        >
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            aria-hidden="true"
          >
            <path d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>
        <span class="mobile-title">{{ t('nav.companyName') }}</span>
      </div>
      <FilterBar />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal :is-open="showProfileDetails" @close="showProfileDetails = false" />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher,
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    const route = useRoute()

    // Nav is data-driven: adding a page is one line. Labels reuse existing i18n keys
    // ('Reports' has no key in the locale files, so labelKey is null and `label` is used).
    const navItems = [
      {
        to: '/',
        labelKey: 'nav.overview',
        exact: true,
        icon: 'M3 3h7v9H3zM14 3h7v5h-7zM14 12h7v9h-7zM3 16h7v5H3z',
      },
      {
        to: '/inventory',
        labelKey: 'nav.inventory',
        icon: 'M21 8l-9-5-9 5v8l9 5 9-5V8zM3 8l9 5 9-5M12 13v8',
      },
      {
        to: '/orders',
        labelKey: 'nav.orders',
        icon: 'M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 012-2h2a2 2 0 012 2v0a2 2 0 01-2 2h-2a2 2 0 01-2-2zM9 12h6M9 16h6',
      },
      {
        to: '/spending',
        labelKey: 'nav.finance',
        icon: 'M12 2v20M17 6H9.5a3.5 3.5 0 000 7h5a3.5 3.5 0 010 7H6',
      },
      { to: '/demand', labelKey: 'nav.demandForecast', icon: 'M3 17l6-6 4 4 8-8M15 7h6v6' },
      {
        to: '/reports',
        labelKey: null,
        label: 'Reports',
        icon: 'M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8l-5-5zM14 3v5h5M9 13h6M9 17h6',
      },
    ]
    const navLabel = (item) => (item.labelKey ? t(item.labelKey) : item.label)

    // Sidebar state. `collapsed` is the user's persisted choice; `isNarrow` (<900px)
    // forces icons-only without overwriting that choice; `isMobile` (<640px) uses a drawer.
    const STORAGE_KEY = 'sidebarCollapsed'
    const collapsed = ref(localStorage.getItem(STORAGE_KEY) === 'true')
    const isNarrow = ref(false)
    const isMobile = ref(false)
    const drawerOpen = ref(false)
    const iconsOnly = computed(() => !isMobile.value && (collapsed.value || isNarrow.value))

    const toggleCollapsed = () => {
      collapsed.value = !collapsed.value
      localStorage.setItem(STORAGE_KEY, String(collapsed.value))
    }
    const closeDrawer = () => {
      drawerOpen.value = false
    }
    const onKeydown = (e) => {
      if (e.key === 'Escape') closeDrawer()
    }

    const narrowMq = window.matchMedia('(max-width: 899px)')
    const mobileMq = window.matchMedia('(max-width: 639px)')
    const syncMq = () => {
      isNarrow.value = narrowMq.matches
      isMobile.value = mobileMq.matches
      if (!isMobile.value) drawerOpen.value = false
    }
    syncMq()
    narrowMq.addEventListener('change', syncMq)
    mobileMq.addEventListener('change', syncMq)
    window.addEventListener('keydown', onKeydown)
    onBeforeUnmount(() => {
      narrowMq.removeEventListener('change', syncMq)
      mobileMq.removeEventListener('change', syncMq)
      window.removeEventListener('keydown', onKeydown)
    })
    // Close the drawer after navigating
    watch(() => route.path, closeDrawer)

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some((t) => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex((t) => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter((t) => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find((t) => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex((t) => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    onMounted(loadTasks)

    return {
      t,
      navItems,
      navLabel,
      iconsOnly,
      isMobile,
      drawerOpen,
      toggleCollapsed,
      closeDrawer,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask,
    }
  },
}
</script>

<style>
/* ===== Design tokens ===== */
:root {
  /* spacing: 4px base scale */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 48px;

  /* color (existing slate palette) */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-muted: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-body: #334155;
  --color-text-muted: #64748b;
  --color-sidebar-bg: #0f172a;
  --color-sidebar-text: #cbd5e1;
  --color-sidebar-text-active: #ffffff;
  --color-sidebar-border: rgba(255, 255, 255, 0.08);
  --color-sidebar-hover-bg: rgba(255, 255, 255, 0.06);
  --color-sidebar-active-bg: rgba(255, 255, 255, 0.1);
  --color-accent: #2563eb;
  --color-accent-soft: #eff6ff;
  --color-success: #059669;
  --color-warning: #ea580c;
  --color-danger: #dc2626;
  --color-danger-soft: #fef2f2;
  --focus-ring: 0 0 0 3px rgba(37, 99, 235, 0.25);

  /* shape and depth */
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);
  --shadow-lg: 0 10px 25px rgba(15, 23, 42, 0.15);

  /* type */
  --font-sans:
    'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell,
    sans-serif;
  --text-xs: 12px;
  --text-sm: 14px;
  --text-base: 15px;
  --text-lg: 18px;
  --text-xl: 24px;

  /* layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 72px;
  --mobile-bar-height: 56px;
  /* Height of anything sticky above the filter bar (only the mobile bar) */
  --header-offset: 0px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  background: var(--color-bg);
  color: var(--color-text-body);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

/* ===== Shell ===== */
.app-shell {
  display: grid;
  grid-template-columns: auto 1fr;
  min-height: 100vh;
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  width: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  background: var(--color-sidebar-bg);
  color: var(--color-sidebar-text);
  /* Above sticky filter bar; below modals (z-index 1000+) */
  z-index: 200;
  transition: width 0.2s ease;
}

.sidebar.is-collapsed {
  width: var(--sidebar-width-collapsed);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 64px;
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-sidebar-border);
  flex-shrink: 0;
}

.brand-mark {
  width: 32px;
  height: 32px;
  padding: 6px;
  flex-shrink: 0;
  color: #fff;
  background: var(--color-accent);
  border-radius: var(--radius-md);
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name {
  color: #fff;
  font-size: var(--text-sm);
  font-weight: 700;
  letter-spacing: -0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-sub {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Only the nav scrolls; the sidebar itself must stay overflow:visible so footer dropdowns can escape */
.sidebar-nav {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-4) var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item,
.collapse-toggle {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-sidebar-text);
  text-decoration: none;
  font-size: var(--text-sm);
  font-weight: 500;
  white-space: nowrap;
  transition:
    background-color 0.15s ease,
    color 0.15s ease;
}

.nav-item:hover,
.collapse-toggle:hover {
  background: var(--color-sidebar-hover-bg);
  color: var(--color-sidebar-text-active);
}

.nav-item:focus-visible,
.collapse-toggle:focus-visible,
.menu-btn:focus-visible {
  outline: 2px solid #60a5fa;
  outline-offset: 2px;
}

.nav-item.is-active {
  background: var(--color-sidebar-active-bg);
  color: var(--color-sidebar-text-active);
}

/* 3px accent bar on the left edge for the active item */
.nav-item.is-active::before {
  content: '';
  position: absolute;
  left: calc(-1 * var(--space-3));
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: #60a5fa;
}

.nav-icon,
.collapse-toggle svg {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-sidebar-border);
  flex-shrink: 0;
}

.collapse-toggle {
  width: 100%;
  background: none;
  border: none;
  cursor: pointer;
  font-family: inherit;
}

/* Dark restyle of the footer widgets. Selectors are deliberately more specific than
   the child components' scoped rules (.x[data-v]) so these win regardless of order. */
.sidebar .sidebar-footer .language-button,
.sidebar .sidebar-footer .profile-button {
  width: 100%;
  height: 40px;
  padding: 0 var(--space-3);
  background: transparent;
  border-color: var(--color-sidebar-border);
  color: var(--color-sidebar-text);
}

.sidebar .sidebar-footer .language-button:hover,
.sidebar .sidebar-footer .profile-button:hover {
  background: var(--color-sidebar-hover-bg);
  border-color: var(--color-sidebar-border);
}

.sidebar .sidebar-footer .profile-name,
.sidebar .sidebar-footer .language-label {
  color: var(--color-sidebar-text);
  flex: 1;
  text-align: left;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar .sidebar-footer .globe-icon,
.sidebar .sidebar-footer .chevron {
  color: var(--color-sidebar-text);
}

/* Dropdowns open upward (footer sits at the bottom of the viewport) and are anchored left */
.sidebar .sidebar-footer .dropdown-menu {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: auto;
  max-width: calc(100vw - var(--space-5));
}

/* Icons-only mode */
.sidebar.is-collapsed .brand-text,
.sidebar.is-collapsed .nav-label,
.sidebar.is-collapsed .sidebar-footer .profile-name,
.sidebar.is-collapsed .sidebar-footer .language-label,
.sidebar.is-collapsed .sidebar-footer .chevron {
  display: none;
}

.sidebar.is-collapsed .sidebar-brand {
  justify-content: center;
  padding: 0;
}

.sidebar.is-collapsed .nav-item,
.sidebar.is-collapsed .collapse-toggle,
.sidebar.is-collapsed .sidebar-footer .language-button,
.sidebar.is-collapsed .sidebar-footer .profile-button {
  justify-content: center;
  padding: 0;
}

.sidebar.is-collapsed .nav-item.is-active::before {
  left: calc(-1 * var(--space-3));
}

.sidebar-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  z-index: 150;
}

/* min-width: 0 stops wide tables/charts from stretching the 1fr grid track */
.content {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.mobile-bar {
  position: sticky;
  top: 0;
  z-index: 95;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--mobile-bar-height);
  padding: 0 var(--space-4);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.menu-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  background: none;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  color: var(--color-text);
  cursor: pointer;
}

.menu-btn svg {
  width: 20px;
  height: 20px;
}

.mobile-title {
  font-weight: 700;
  color: var(--color-text);
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
  padding: var(--space-5) var(--space-6);
}

/* Narrow screens: icons-only is applied by JS (.is-collapsed). Mobile: off-canvas drawer. */
@media (max-width: 639px) {
  :root {
    --header-offset: var(--mobile-bar-height);
  }

  .sidebar.is-mobile {
    position: fixed;
    top: 0;
    left: 0;
    width: min(var(--sidebar-width), 85vw);
    transform: translateX(-100%);
    transition: transform 0.2s ease;
    z-index: 200;
  }

  .sidebar.is-mobile.is-open {
    transform: translateX(0);
  }

  /* Sidebar is out of flow on mobile, so the grid is a single column */
  .app-shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .main-content {
    padding: var(--space-4);
    /* Safety net: any remaining wide chart scrolls inside the content area, not the whole page */
    overflow-x: auto;
  }

  .card {
    min-width: 0;
    overflow-x: auto;
  }
}

/* ===== Shared page building blocks (used by all views) ===== */
.page-header {
  margin-bottom: var(--space-5);
}

.page-header h2 {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  margin-bottom: var(--space-1);
  letter-spacing: -0.025em;
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-5);
}

.stat-card,
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  padding: var(--space-5);
}

.stat-card {
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}

.stat-card:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-md);
}

.stat-label {
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-xl);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: var(--color-warning);
}
.stat-card.success .stat-value {
  color: var(--color-success);
}
.stat-card.danger .stat-value {
  color: var(--color-danger);
}
.stat-card.info .stat-value {
  color: var(--color-accent);
}

.card {
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-bg);
  border-top: 1px solid var(--color-border);
  border-bottom: 1px solid var(--color-border);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-weight: 600;
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-surface-muted);
  color: var(--color-text-body);
  font-size: var(--text-sm);
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: var(--color-bg);
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-2);
  border-radius: 999px;
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success,
.badge.increasing {
  background: #d1fae5;
  color: #065f46;
}
.badge.warning,
.badge.medium {
  background: #fed7aa;
  color: #92400e;
}
.badge.danger,
.badge.decreasing,
.badge.high {
  background: #fecaca;
  color: #991b1b;
}
.badge.info,
.badge.low {
  background: #dbeafe;
  color: #1e40af;
}
.badge.stable {
  background: #e0e7ff;
  color: #3730a3;
}

.loading {
  text-align: center;
  padding: var(--space-7);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}

/* Shared focus ring for form controls */
select:focus-visible,
input:focus-visible,
textarea:focus-visible {
  outline: none;
  border-color: var(--color-accent);
  box-shadow: var(--focus-ring);
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .nav-item {
    transition: none;
  }
}
</style>
