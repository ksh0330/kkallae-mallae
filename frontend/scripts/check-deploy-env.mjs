// 주소를 빠뜨리면 배포한 화면이 방문자 PC의 127.0.0.1로 요청하므로 빌드를 멈춘다.
const url = process.env.VITE_API_BASE_URL ?? ''

if (!/^https:\/\/[^/]+\/api$/.test(url)) {
  console.error('VITE_API_BASE_URL을 https://백엔드주소/api 형식으로 설정하세요. 끝에 /를 붙이지 않습니다.')
  process.exit(1)
}
