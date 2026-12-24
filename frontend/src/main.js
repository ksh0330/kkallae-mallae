import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import './api/client'
import { waitForServer } from './api/wake'
import 'pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css'
import './assets/main.css'
import './assets/base.css'

// 첫 화면을 읽는 동안 쉬던 서버를 미리 깨운다.
waitForServer()

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.mount('#app')
