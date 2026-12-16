<script setup>
import { computed, reactive, watch } from 'vue'

const props = defineProps({ offerId: { type: String, required: true }, api: { type: Function, required: true } })
// Keep drafts and pending requests tied to their offer when the selection changes.
const states = reactive({})
function stateFor(id) {
  return states[id] ||= { items: [], draft: '', editing: null, editBody: '', deleting: null, loading: false, saving: false, error: '', loaded: false }
}
const state = computed(() => stateFor(props.offerId))
watch(() => props.offerId, () => load(), { immediate: true })

async function load() {
  const id = props.offerId
  const current = stateFor(id)
  if (current.saving || current.loading) return
  current.loading = true
  current.error = ''
  try {
    current.items = await props.api(`/api/offers/${id}/comments`)
    current.loaded = true
  } catch (exc) { current.error = exc.message }
  finally { current.loading = false }
}

async function save(commentId = null) {
  const id = props.offerId
  const current = stateFor(id)
  if (current.saving) return
  const body = (commentId === null ? current.draft : current.editBody).trim()
  if (!body) return
  current.saving = true
  current.error = ''
  try {
    const comment = await props.api(`/api/offers/${id}/comments${commentId === null ? '' : `/${commentId}`}`, {
      method: commentId === null ? 'POST' : 'PATCH', body: JSON.stringify({ body }),
    })
    if (commentId === null) {
      current.items.unshift(comment)
      current.draft = ''
    } else {
      current.items = current.items.map((item) => item.id === commentId ? comment : item)
      current.editing = null
    }
  } catch (exc) { current.error = exc.message }
  finally { current.saving = false }
}

async function remove(commentId) {
  const id = props.offerId
  const current = stateFor(id)
  if (current.saving) return
  current.saving = true
  current.error = ''
  try {
    await props.api(`/api/offers/${id}/comments/${commentId}`, { method: 'DELETE' })
    current.items = current.items.filter((item) => item.id !== commentId)
    current.deleting = null
  } catch (exc) { current.error = exc.message }
  finally { current.saving = false }
}
</script>

<template>
  <section class="offer-comments" aria-label="Komentarze do oferty">
    <h3>Komentarze <small v-if="state.loaded">({{ state.items.length }})</small></h3>
    <p v-if="state.error" class="comment-error" role="alert">{{ state.error }} <button type="button" class="text-button" :disabled="state.loading || state.saving" @click="load">Odśwież komentarze</button></p>
    <p v-if="state.loading" role="status">Wczytuję komentarze…</p>
    <form @submit.prevent="save()">
      <label for="new-offer-comment">Nowy komentarz</label>
      <textarea id="new-offer-comment" v-model="state.draft" maxlength="10000" rows="4" placeholder="Zapisz ustalenia z rozmowy, informację z maila lub własną notatkę…" :disabled="state.saving" />
      <div class="comment-actions"><small>{{ state.draft.length }}/10 000</small><button class="primary-button" :disabled="state.loading || state.saving || !state.loaded || !state.draft.trim()">{{ state.saving ? 'Zapisuję…' : 'Dodaj komentarz' }}</button></div>
    </form>
    <p v-if="state.loaded && !state.loading && !state.items.length" class="comments-empty">Brak komentarzy. Dodaj pierwszą notatkę do tej oferty.</p>
    <article v-for="comment in state.items" :key="comment.id" class="offer-comment">
      <header><time :datetime="comment.created_at">{{ new Date(comment.created_at).toLocaleString('pl-PL') }}</time><small v-if="comment.updated_at !== comment.created_at" :title="new Date(comment.updated_at).toLocaleString('pl-PL')"> · edytowano</small></header>
      <form v-if="state.editing === comment.id" @submit.prevent="save(comment.id)">
        <label :for="`edit-comment-${comment.id}`">Edytuj komentarz</label>
        <textarea :id="`edit-comment-${comment.id}`" v-model="state.editBody" maxlength="10000" rows="4" :disabled="state.saving" />
        <div class="comment-actions"><button type="button" class="outline-button" :disabled="state.saving" @click="state.editing = null">Anuluj</button><button class="primary-button" :disabled="state.loading || state.saving || !state.editBody.trim()">Zapisz zmiany</button></div>
      </form>
      <template v-else>
        <p class="comment-body">{{ comment.body }}</p>
        <div v-if="state.deleting === comment.id" class="comment-actions"><span>Usunąć ten komentarz?</span><button type="button" class="outline-button" :disabled="state.saving" @click="state.deleting = null">Anuluj</button><button type="button" class="soft-button danger" :disabled="state.loading || state.saving" @click="remove(comment.id)">Usuń komentarz</button></div>
        <div v-else class="comment-actions"><button type="button" class="text-button" :disabled="state.loading || state.saving || state.editing !== null" @click="state.editing = comment.id; state.editBody = comment.body; state.deleting = null">Edytuj</button><button type="button" class="text-button" :disabled="state.loading || state.saving || state.editing !== null" @click="state.deleting = comment.id">Usuń</button></div>
      </template>
    </article>
  </section>
</template>

<style scoped>
.offer-comments { padding-top: 18px; }
h3 { margin: 0 0 18px; }
label { display: block; font-size: 13px; margin-bottom: 8px; }
textarea { display: block; width: 100%; resize: vertical; padding: 12px; border: 1px solid #cbd5e1; border-radius: 8px; line-height: 1.5; color: inherit; background: #fff; }
textarea:focus { outline: 2px solid #3181df; outline-offset: 2px; }
.comment-actions { display: flex; flex-wrap: wrap; justify-content: flex-end; align-items: center; gap: 12px; margin-top: 10px; }
.comment-actions > small { margin-right: auto; }
.offer-comment { border-top: 1px solid #e2e8f0; padding: 18px 0; }
.offer-comment:first-of-type { margin-top: 24px; }
header, small, .comments-empty { color: #64748b; font-size: 12px; }
.comment-body { white-space: pre-wrap; overflow-wrap: anywhere; font-size: 14px; line-height: 1.6; }
.comment-error { color: #b34b55; }
.comments-empty { padding: 20px 0; }
</style>
