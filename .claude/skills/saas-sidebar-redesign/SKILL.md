---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface with a vertical left sidebar instead of a top nav bar, consistent spacing, and a polished professional look. Use when asked to modernize, restyle, or move navigation to a sidebar in a Vue 3 app.
---

# SaaS Sidebar Redesign (Vue 3)

Restructure an app shell from a top nav bar into a left vertical sidebar layout, and apply a consistent design system across the views. Work incrementally and keep the app running at every step.

## Ground rules

- Preserve behavior. This is a visual and layout change: do not alter routes, API calls, filter logic, or data flow.
- Respect the project's CLAUDE.md design rules (for this repo: slate/gray palette, status colors green/blue/yellow/red, custom SVG charts, CSS Grid, no emojis in UI).
- Do not add UI libraries or icon packages. Use inline SVG icons and plain scoped CSS.
- In this repo, any new or significantly modified `.vue` file must be delegated to the `vue-expert` subagent.
- Add a short comment wherever the reason for a layout or CSS choice is not obvious (e.g. why a container uses `min-width: 0`).

## Step 1: Audit

1. Read the app shell (`App.vue`) and `main.js`/router to list every route and its label (and i18n keys if labels come from a locale file).
2. Find everything living in the top bar besides links: logo, filters, language switcher, profile menu, notifications. Each needs a new home (sidebar footer, or a slim top header inside the content area).
3. Grep existing CSS for hard-coded colors, font sizes, paddings, and radii to see how inconsistent they are.
4. Note any view that assumes full viewport width or a fixed header height (`calc(100vh - ...)`, `position: sticky; top: ...`, modals with z-index).

## Step 2: Define design tokens

Create CSS custom properties once, at `:root` in the global stylesheet (this repo: `App.vue`; otherwise `src/styles/tokens.css` imported in `main.js`).

```css
:root {
  /* spacing: 4px base scale, use only these */
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px;
  --space-4: 16px; --space-5: 24px; --space-6: 32px; --space-7: 48px;

  /* color */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-border: #e2e8f0;
  --color-text: #0f172a;
  --color-text-muted: #64748b;
  --color-sidebar-bg: #0f172a;
  --color-sidebar-text: #cbd5e1;
  --color-sidebar-active-bg: rgba(255, 255, 255, 0.08);
  --color-accent: #2563eb;
  --color-success: #16a34a;
  --color-warning: #ca8a04;
  --color-danger: #dc2626;

  /* shape and depth */
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.06);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* type */
  --font-sans: -apple-system, 'Segoe UI', Roboto, sans-serif;
  --text-xs: 12px; --text-sm: 14px; --text-base: 15px; --text-lg: 18px; --text-xl: 24px;

  /* layout */
  --sidebar-width: 240px;
  --sidebar-width-collapsed: 72px;
}
```

Adapt token values to the project's existing palette rather than inventing a new one.

## Step 3: Build the shell layout

Replace the top-nav markup with a two-column shell:

```vue
<div class="app-shell">
  <aside class="sidebar" :class="{ collapsed }" aria-label="Primary">
    <div class="sidebar-brand">...</div>
    <nav class="sidebar-nav">
      <router-link v-for="item in navItems" :key="item.to" :to="item.to" class="nav-item">
        <svg class="nav-icon" aria-hidden="true">...</svg>
        <span class="nav-label">{{ item.label }}</span>
      </router-link>
    </nav>
    <div class="sidebar-footer"><!-- language switcher, profile menu --></div>
  </aside>
  <div class="content">
    <header class="content-header"><!-- page title, global filters --></header>
    <main class="content-body"><router-view /></main>
  </div>
</div>
```

Guidelines:

- Drive links from a `navItems` array (path, i18n label key, icon) so adding a page is one line. Key `v-for` by `to`.
- Use `router-link`'s built-in `router-link-active` / `router-link-exact-active` classes for the active state. Do not hand-compare `$route.path`. Use `exact` matching for `/` so the dashboard is not always active.
- Shell CSS: `.app-shell { display: grid; grid-template-columns: var(--sidebar-width) 1fr; min-height: 100vh; }`. The sidebar is `position: sticky; top: 0; height: 100vh; overflow-y: auto`. The content column needs `min-width: 0` so wide tables and charts do not blow out the grid.
- Active item: tinted background, a 3px accent bar on the left edge, brighter text. Hover: subtle background change. Visible `:focus-visible` outline on every nav item.
- Move the profile menu and language switcher to the sidebar footer. Move page-level filter bars into the content header or the top of the content body, not the sidebar.
- Responsive: below ~900px collapse to icon-only (`--sidebar-width-collapsed`), and below ~640px make the sidebar an off-canvas drawer opened by a menu button, with a backdrop that closes it. Persist the collapsed state in `localStorage`.

## Step 4: Apply the system to views and components

For each view, in order of traffic (dashboard first):

1. Page header: one `h1` (`--text-xl`), optional muted description, consistent bottom margin (`--space-5`).
2. Cards: `background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius-lg); box-shadow: var(--shadow-sm); padding: var(--space-5)`.
3. Grids: `display: grid; gap: var(--space-4)` or `--space-5`, with `repeat(auto-fit, minmax(240px, 1fr))` for card rows.
4. Tables: sticky muted header row, `--space-3` / `--space-4` cell padding, row hover tint, right-aligned numeric columns.
5. Buttons and inputs: shared height (36-40px), radius `--radius-md`, focus ring using the accent color. Primary, secondary, and danger variants only.
6. Status badges: small pill with a tinted background and darker text from the status colors.
7. Modals: reuse the same card styling, `--shadow-md`, and a backdrop; keep existing z-index ordering above the sidebar.
8. Replace hard-coded px/hex values with tokens. Do not leave one-off spacing values.

Keep changes scoped. If a view needs a bigger rewrite than restyling, stop and flag it instead of expanding scope.

## Step 5: Verify

1. Start the dev servers and load every route (for this repo, use the Playwright MCP tools against `http://localhost:3000`).
2. Check at three widths: ~1440px, ~1024px, ~390px. Confirm no horizontal page scroll, the sidebar collapses or becomes a drawer, and content does not sit under the sidebar.
3. Click through every nav item: the active state follows the route, and the browser back button updates it.
4. Open at least one modal and the profile menu: confirm they layer above the sidebar and are not clipped.
5. Check the console for errors and confirm data still loads and filters still work.
6. Keyboard check: Tab reaches every nav item with a visible focus ring; the drawer closes on Escape.
7. Run any existing tests (`/test` in this repo).
8. Take before/after screenshots for the summary.

## Step 6: Report

Summarize: what moved where, the tokens introduced, files changed, any views that were only partially restyled, and any behavior you noticed that looked broken before the redesign (report it, do not fix it silently).

## Common pitfalls

- Content column overflowing because it lacks `min-width: 0`.
- `100vh` heights on old views now double-counting the removed header.
- Sticky filter bars that were offset by the old nav height.
- Active state stuck on `/` because of non-exact matching.
- Modals rendered inside the content column and clipped by `overflow`; teleport them to `body` or raise their stacking context.
- Mixing old and new spacing in one view; finish a view fully before moving on.
