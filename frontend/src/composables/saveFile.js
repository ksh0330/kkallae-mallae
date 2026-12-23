import { showToast } from './useToast'

// 서버에서 받은 내용을 사용자의 컴퓨터에 파일로 저장한다.
export function saveFile(content, filename, type = 'text/plain') {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url))
  // 더 알릴 것이 있는 화면은 바로 뒤에 자기 문구를 띄운다.
  showToast('파일을 받았습니다.')
}
