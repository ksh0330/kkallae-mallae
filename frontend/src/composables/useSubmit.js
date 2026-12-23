import { nextTick, ref } from 'vue'
import { parseApiError } from '@/api/errors'

// 제출 중 상태와 오류를 관리하고, 끝나기 전의 중복 제출을 막는다.
export function useSubmit(action) {
  const isPending = ref(false)
  const message = ref('')
  const fields = ref({})

  async function submit(...args) {
    if (isPending.value) return
    const form = document.activeElement?.closest('form')
    isPending.value = true
    message.value = ''
    fields.value = {}
    try {
      await action(...args)
    } catch (error) {
      const parsed = parseApiError(error)
      fields.value = parsed.fields
      const { non_field_errors: formErrors = [], ...fieldErrors } = parsed.fields
      // 항목별 오류는 각 입력 아래에 표시되므로 공통 문구를 되풀이하지 않는다.
      message.value = Object.keys(fieldErrors).length
        ? ['표시된 항목을 확인하세요.', ...formErrors].join(' ')
        : [parsed.message, ...formErrors].join(' ')
    } finally {
      isPending.value = false
    }
    // 서버가 돌려준 오류가 있으면 표시된 첫 입력으로 옮긴다.
    await nextTick()
    if (Object.keys(fields.value).length) form?.querySelector('[aria-invalid="true"]')?.focus()
  }

  return { isPending, message, fields, submit }
}
