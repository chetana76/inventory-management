---
name: vue-component-analyzer
description: Analyze the structure of Vue 3 components and suggest optimizations for performance and code reuse. Use when asked to audit, review, profile, refactor, or find duplication in Vue components, views, or composables. Analysis only; it reports findings and does not edit code unless asked.
---

# Vue Component Analyzer

Read the component tree, find performance problems and duplicated code, and report ranked, evidence-backed suggestions. This skill is read-only: do not edit files. If the user then asks for fixes, delegate `.vue` edits to the `vue-expert` subagent when the project's CLAUDE.md requires it.

## Scope

Default to `client/src` (or the Vue source root). If the user names a file, view, or directory, analyze only that, plus whatever it imports. State the scope at the top of the report.

## Step 1: Build the inventory

1. List every `.vue` file, composable, and util with line counts (`wc -l`). Large files are the first suspects.
2. For each component, record: `<script setup>` vs Options API, props, emits, `v-model`s, slots, imported children, composables used, and API calls made.
3. Build the parent-to-child map from imports and `<router-view>` usage. Note which components are used in more than one place.
4. Note the router file: which views are eagerly imported.

Keep this as working notes; only include it in the report as a short summary table.

## Step 2: Performance checks

For each hit, record file and line, why it matters, and a concrete fix. Only report what you can see in the code.

**Reactivity**
- Large arrays or objects in `ref`/`reactive` that are only read: suggest `shallowRef` / `markRaw`.
- `watch` with `{ deep: true }` on big structures, or watchers that could be `computed`.
- Derived values computed inside the template or in methods called from the template (re-run every render); suggest `computed`.
- `computed` that mutates state or calls APIs.
- Several watchers or `onMounted` calls that each fetch the same data.

**Rendering**
- `v-for` without a stable key, or keyed by `index`. Use an id such as `sku`.
- `v-if` and `v-for` on the same element.
- Long lists (hundreds of rows) rendered in full: suggest pagination or windowing.
- Inline object/array/function literals passed as props in a loop, which defeat child memoization.
- Expensive child components that could use `v-once` or `v-memo` because their inputs rarely change.
- Large components toggled with `v-if` that could be `defineAsyncComponent` (modals are the usual case).

**Loading and network**
- Routes eagerly imported in the router: suggest `() => import(...)`.
- Duplicate or overlapping API calls across components; sequential `await`s that could be `Promise.all`.
- Refetching on every filter keystroke without debouncing.
- Missing cleanup: listeners, timers, or observers added in `onMounted` with no `onUnmounted`.

**Leftovers**
- `console.log` in render paths or watchers.
- Unused imports, props, emits, refs, and CSS.

## Step 3: Reuse checks

- **Duplicate markup:** look for repeated blocks (stat cards, tables, badges, modal shells, filter rows). Compare structure, not exact text. Two or more near-copies is a candidate component.
- **Duplicate logic:** repeated fetch/loading/error handling, formatting helpers (currency, dates, status colors), and filter logic copied between views. Candidates for a composable or a util.
- **Duplicate styles:** the same card, badge, or table CSS repeated in several `<style>` blocks. Candidates for shared tokens or a base component.
- **Modals:** modals that repeat the same overlay, header, close button, and Escape handling should share a base modal component with slots.
- **Prop drilling:** props passed through more than two levels unchanged; suggest `provide`/`inject` or a composable.
- **Oversized components:** a component doing data fetching, state, and presentation together; suggest splitting into a container and presentational children, with logic extracted to a composable.
- **Wrong abstraction:** components with many boolean props that switch behavior (a sign they should be two components or use slots).

For each reuse candidate, list every location, the shared part, what varies (these become props or slots), and an estimate of lines saved. Do not recommend extracting something used only once.

## Step 4: Rank and report

Score each finding by impact (user-visible slowness, bundle size, or lines removed) against effort (small, medium, large). Report in this order:

1. **Summary:** scope, number of components analyzed, and the top three findings in one sentence each.
2. **Quick wins:** high impact, small effort.
3. **Performance findings:** table of file:line, issue, fix.
4. **Reuse findings:** one entry per candidate with locations, proposed component or composable name, props/slots, and lines saved.
5. **Larger refactors:** worth doing but needs planning.
6. **Not checked:** anything you could not verify (runtime behavior, real render counts, bundle size). Say so plainly.

Reference code as `path/to/File.vue:line` so findings are clickable.

## Rules

- Evidence over opinion: every finding needs a file and line. Drop anything you cannot point to.
- Do not claim a measured speedup. Without profiling, say "likely" and explain the mechanism. Suggest how to measure (Vue DevTools performance tab, `rollup-plugin-visualizer` for bundle size) when it matters.
- Respect project conventions in CLAUDE.md (for example: unique `v-for` keys, no emojis in UI, no new UI libraries). Do not suggest adding a dependency when plain Vue solves it.
- Mark which suggestions change behavior versus which are pure refactors.
- Cap the report at the 15 most valuable findings; mention that more exist if so.
