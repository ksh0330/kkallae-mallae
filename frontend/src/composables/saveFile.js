// 서버에서 받은 내용을 사용자의 컴퓨터에 파일로 저장한다.
export function saveFile(content, filename, type = 'text/plain') {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url))
}
