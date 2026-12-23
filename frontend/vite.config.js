import { existsSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 로그인 이미지가 아직 없으면 요청하지 않는다. 파일을 넣은 뒤에는 개발 서버를 다시 켜거나 새로 빌드한다.
const hasLoginImage = ['login-720.webp', 'login-1120.webp'].every((name) =>
  existsSync(fileURLToPath(new URL(`./public/images/${name}`, import.meta.url))),
)

// 공유 미리보기 이미지는 전체 주소가 있어야 보인다. Netlify가 빌드할 때 넣어 주는 사이트 주소를 쓰고, 없으면 넣지 않는다.
const shareImage = {
  name: 'share-image',
  transformIndexHtml() {
    const site = process.env.URL
    if (!site?.startsWith('https://')) return []
    return [
      { tag: 'meta', attrs: { property: 'og:image', content: `${site}/images/og.jpg` } },
      { tag: 'meta', attrs: { property: 'og:image:width', content: '1200' } },
      { tag: 'meta', attrs: { property: 'og:image:height', content: '630' } },
    ]
  },
}

export default defineConfig({
  define: {
    __HAS_LOGIN_IMAGE__: JSON.stringify(hasLoginImage),
  },
  plugins: [vue(), shareImage],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    strictPort: true,
    // 가입 규칙과 패키지의 한국어 설명은 서버와 같은 파일을 읽는다. 저장소의 다른 파일은 열지 않는다.
    fs: {
      allow: ['.', '../backend/accounts/signup_rules.json', '../backend/packages/plain_names.json'],
    },
  },
})
