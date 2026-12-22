import { existsSync } from 'node:fs'
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 로그인 이미지가 아직 없으면 요청하지 않는다. 파일을 넣은 뒤에는 개발 서버를 다시 켜거나 새로 빌드한다.
const hasLoginImage = ['login-720.webp', 'login-1120.webp'].every((name) =>
  existsSync(fileURLToPath(new URL(`./public/images/${name}`, import.meta.url))),
)

export default defineConfig({
  define: {
    __HAS_LOGIN_IMAGE__: JSON.stringify(hasLoginImage),
  },
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    port: 5173,
    strictPort: true,
    // 가입 규칙은 서버와 같은 파일을 읽는다. 저장소의 다른 파일은 열지 않는다.
    fs: {
      allow: ['.', '../backend/accounts/signup_rules.json'],
    },
  },
})
