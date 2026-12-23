import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import 'pretendard/dist/web/variable/pretendardvariable-dynamic-subset.css'
import './assets/main.css'
import './assets/base.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)
app.mount('#app')
