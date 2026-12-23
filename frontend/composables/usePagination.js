import { ref } from 'vue'

export function usePagination() {
  const page = ref(1)
  const pageSize = 20
  const hasNext = ref(false)
  const total = ref(0)

  function updatePage(result) {
    page.value = result.page || page.value
    hasNext.value = result.has_next || false
    total.value = result.total || 0
  }

  return { page, pageSize, hasNext, total, updatePage }
}
