<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" role="dialog" aria-modal="true" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{ mode === 'view' ? 'Purchase Order' : 'Create Purchase Order' }}
            </h3>
            <button class="close-button" aria-label="Close" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path
                  d="M15 5L5 15M5 5L15 15"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                />
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <!-- Read-only backlog item context -->
            <div class="info-grid context">
              <div class="info-item">
                <div class="info-label">Item</div>
                <div class="info-value">{{ translateProductName(backlogItem.item_name) }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">Item SKU</div>
                <div class="info-value mono">{{ backlogItem.item_sku }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">Order ID</div>
                <div class="info-value mono">{{ backlogItem.order_id }}</div>
              </div>
            </div>

            <!-- View mode -->
            <template v-if="mode === 'view'">
              <div v-if="loading" class="state-message">Loading purchase order...</div>
              <div v-else-if="error" class="error-message" role="alert">{{ error }}</div>
              <div v-else-if="po" class="info-grid">
                <div class="info-item">
                  <div class="info-label">PO Number</div>
                  <div class="info-value mono">{{ po.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Status</div>
                  <div class="info-value">
                    <span class="badge">{{ po.status }}</span>
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Supplier</div>
                  <div class="info-value">{{ po.supplier_name }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Quantity</div>
                  <div class="info-value">{{ po.quantity }} units</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Unit Cost</div>
                  <div class="info-value">
                    {{ formatCurrencyWithDecimals(po.unit_cost, currentCurrency, 2) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Total Cost</div>
                  <div class="info-value">
                    {{ formatCurrencyWithDecimals(po.quantity * po.unit_cost, currentCurrency, 2) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">Expected Delivery</div>
                  <div class="info-value">{{ formatDate(po.expected_delivery_date) }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">Created</div>
                  <div class="info-value">{{ formatDate(po.created_date) }}</div>
                </div>
                <div v-if="po.notes" class="info-item full">
                  <div class="info-label">Notes</div>
                  <div class="info-value">{{ po.notes }}</div>
                </div>
              </div>
            </template>

            <!-- Create mode -->
            <form v-else id="po-form" class="po-form" novalidate @submit.prevent="submit">
              <div class="form-field">
                <label for="po-supplier">Supplier name</label>
                <input
                  id="po-supplier"
                  v-model="form.supplier_name"
                  type="text"
                  maxlength="120"
                  :disabled="saving"
                />
                <div v-if="fieldErrors.supplier_name" class="field-error">
                  {{ fieldErrors.supplier_name }}
                </div>
              </div>

              <div class="form-row">
                <div class="form-field">
                  <label for="po-quantity">Quantity</label>
                  <input
                    id="po-quantity"
                    v-model="form.quantity"
                    type="number"
                    min="1"
                    step="1"
                    :disabled="saving"
                  />
                  <div v-if="fieldErrors.quantity" class="field-error">
                    {{ fieldErrors.quantity }}
                  </div>
                </div>
                <div class="form-field">
                  <label for="po-cost">Unit cost (USD)</label>
                  <input
                    id="po-cost"
                    v-model="form.unit_cost"
                    type="number"
                    min="0"
                    step="0.01"
                    :disabled="saving"
                  />
                  <div v-if="fieldErrors.unit_cost" class="field-error">
                    {{ fieldErrors.unit_cost }}
                  </div>
                </div>
              </div>

              <div class="form-field">
                <label for="po-date">Expected delivery date</label>
                <input
                  id="po-date"
                  v-model="form.expected_delivery_date"
                  type="date"
                  :disabled="saving"
                />
                <div v-if="fieldErrors.expected_delivery_date" class="field-error">
                  {{ fieldErrors.expected_delivery_date }}
                </div>
              </div>

              <div class="form-field">
                <label for="po-notes">Notes (optional)</label>
                <textarea
                  id="po-notes"
                  v-model="form.notes"
                  rows="3"
                  maxlength="500"
                  :disabled="saving"
                ></textarea>
              </div>

              <div class="total-line">
                Total: <strong>{{ totalCostLabel }}</strong>
              </div>

              <div v-if="error" class="error-message" role="alert">{{ error }}</div>
            </form>
          </div>

          <div class="modal-footer">
            <button type="button" class="btn-secondary" @click="close">
              {{ mode === 'view' ? 'Close' : 'Cancel' }}
            </button>
            <button
              v-if="mode === 'create'"
              type="submit"
              form="po-form"
              class="btn-primary"
              :disabled="saving"
            >
              {{ saving ? 'Saving...' : 'Create PO' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const { translateProductName, currentCurrency } = useI18n()

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  mode: {
    type: String,
    default: 'create',
    validator: (value) => ['create', 'view'].includes(value),
  },
})

const emit = defineEmits(['close', 'po-created'])

const form = reactive({
  supplier_name: '',
  quantity: 1,
  unit_cost: '',
  expected_delivery_date: '',
  notes: '',
})
const fieldErrors = reactive({})
const po = ref(null)
const loading = ref(false)
const saving = ref(false)
const error = ref(null)

// Guards against stale responses when the modal is reopened mid-request
let requestToken = 0

const close = () => emit('close')

const formatDate = (dateString) => {
  if (!dateString) return 'N/A'
  // Parse YYYY-MM-DD as local date to avoid timezone day shifts
  const parts = String(dateString).slice(0, 10).split('-').map(Number)
  const date =
    parts.length === 3 && parts.every(Number.isFinite)
      ? new Date(parts[0], parts[1] - 1, parts[2])
      : new Date(dateString)
  if (isNaN(date.getTime())) return 'N/A'
  return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })
}

const totalCostLabel = computed(() => {
  const qty = Number(form.quantity)
  const cost = Number(form.unit_cost)
  if (!(qty > 0) || form.unit_cost === '' || !(cost >= 0)) return '-'
  return formatCurrencyWithDecimals(qty * cost, currentCurrency.value, 2)
})

const resetState = () => {
  requestToken++
  const item = props.backlogItem
  const shortage = item ? item.quantity_needed - item.quantity_available : 1
  form.supplier_name = ''
  form.quantity = Math.max(1, shortage || 1)
  form.unit_cost = ''
  form.expected_delivery_date = ''
  form.notes = ''
  Object.keys(fieldErrors).forEach((key) => delete fieldErrors[key])
  po.value = null
  error.value = null
  loading.value = false
  saving.value = false
}

const loadPO = async () => {
  const token = requestToken
  loading.value = true
  try {
    const result = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
    if (token !== requestToken) return
    po.value = result
  } catch (err) {
    if (token !== requestToken) return
    error.value = err.response?.data?.detail || 'Failed to load purchase order.'
  } finally {
    if (token === requestToken) loading.value = false
  }
}

const validate = () => {
  Object.keys(fieldErrors).forEach((key) => delete fieldErrors[key])
  if (!form.supplier_name.trim()) fieldErrors.supplier_name = 'Supplier name is required.'
  const qty = Number(form.quantity)
  if (!Number.isInteger(qty) || qty < 1)
    fieldErrors.quantity = 'Quantity must be a whole number of at least 1.'
  const cost = Number(form.unit_cost)
  if (form.unit_cost === '' || form.unit_cost === null || !Number.isFinite(cost) || cost < 0) {
    fieldErrors.unit_cost = 'Unit cost must be 0 or more.'
  }
  if (!form.expected_delivery_date)
    fieldErrors.expected_delivery_date = 'Expected delivery date is required.'
  return Object.keys(fieldErrors).length === 0
}

const submit = async () => {
  if (saving.value) return
  error.value = null
  if (!validate()) return
  const token = requestToken
  saving.value = true
  try {
    const created = await api.createPurchaseOrder({
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.supplier_name.trim(),
      quantity: Number(form.quantity),
      unit_cost: Number(form.unit_cost),
      expected_delivery_date: form.expected_delivery_date,
      notes: form.notes.trim() || null,
    })
    if (token !== requestToken) return
    emit('po-created', created)
    emit('close')
  } catch (err) {
    if (token !== requestToken) return
    const detail = err.response?.data?.detail
    // FastAPI validation errors return detail as an array of objects
    error.value = typeof detail === 'string' ? detail : 'Failed to create purchase order.'
  } finally {
    if (token === requestToken) saving.value = false
  }
}

const onKeydown = (event) => {
  if (event.key === 'Escape') close()
}

// Reset on every open; only listen for Escape while open
watch(
  () => props.isOpen,
  (open) => {
    if (open) {
      resetState()
      document.addEventListener('keydown', onKeydown)
      if (props.mode === 'view' && props.backlogItem) loadPO()
    } else {
      document.removeEventListener('keydown', onKeydown)
    }
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.modal-container {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 1.5rem;
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: 2rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 1.25rem;
}

.info-grid.context {
  padding-bottom: 1.5rem;
  margin-bottom: 1.5rem;
  border-bottom: 1px solid var(--color-border);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.info-item.full {
  grid-column: 1 / -1;
}

.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.info-value {
  font-size: 0.938rem;
  color: var(--color-text);
  font-weight: 500;
}

.info-value.mono {
  font-family: 'Monaco', 'Courier New', monospace;
  color: var(--color-accent);
}

.badge {
  display: inline-block;
  padding: 0.25rem 0.75rem;
  border-radius: var(--radius-sm);
  background: var(--color-accent-soft);
  color: var(--color-accent);
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: capitalize;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1rem;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
}

.form-field label {
  font-size: 0.813rem;
  font-weight: 600;
  color: var(--color-text-body);
}

.form-field input,
.form-field textarea {
  padding: 0.625rem 0.75rem;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 0.875rem;
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
}

.form-field textarea {
  resize: vertical;
}

.form-field input:focus,
.form-field textarea:focus {
  outline: none;
  border-color: var(--color-accent);
  box-shadow: 0 0 0 3px var(--color-accent-soft);
}

.field-error {
  font-size: 0.75rem;
  color: var(--color-danger);
}

.total-line {
  font-size: 0.875rem;
  color: var(--color-text-body);
}

.error-message {
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  background: var(--color-danger-soft);
  border: 1px solid #fecaca;
  border-radius: var(--radius-md);
  color: var(--color-danger);
  font-size: 0.875rem;
}

.po-form .error-message {
  margin-top: 0;
}

.state-message {
  color: var(--color-text-muted);
  font-size: 0.875rem;
}

.modal-footer {
  padding: 1.5rem;
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
}

.btn-secondary,
.btn-primary {
  padding: 0.625rem 1.25rem;
  border-radius: var(--radius-md);
  font-weight: 500;
  font-size: 0.875rem;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary {
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  color: var(--color-text-body);
}

.btn-secondary:hover {
  background: var(--color-border);
  border-color: var(--color-border-strong);
}

.btn-primary {
  background: var(--color-accent);
  border: 1px solid var(--color-accent);
  color: white;
}

.btn-primary:hover:not(:disabled) {
  filter: brightness(0.92);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}
</style>
