import { createRouter, createWebHistory } from 'vue-router'
import IndexPageVue from '../views/IndexPage.vue'


const routes = [
  {
    path: '/',
    name: 'Home',
    component: IndexPageVue
  },

]

const router = createRouter({
  history: createWebHistory(process.env.BASE_URL),
  routes
})

export default router