import { nextTick, ref } from 'vue'

// 제출 뒤 오류가 표시된 첫 입력으로 초점을 옮긴다. 폼에 ref="formRef"를 단다.
export function useFocusInvalid(submit) {
  const formRef = ref(null)

  async function send() {
    await submit()
    await nextTick()
    formRef.value?.querySelector('[aria-invalid="true"]')?.focus()
  }

  return { formRef, send }
}
