import { onMounted, ref } from 'vue'
import { parseApiError } from '@/api/errors'
import { listProjects } from '@/api/projects'

export function useProjects() {
  const projects = ref([])
  const isLoading = ref(true)
  const errorMessage = ref('')

  async function load() {
    isLoading.value = true
    errorMessage.value = ''
    try {
      projects.value = (await listProjects()).data
    } catch (error) {
      errorMessage.value = parseApiError(error).message
    } finally {
      isLoading.value = false
    }
  }

  onMounted(load)
  return { projects, isLoading, errorMessage, load }
}
