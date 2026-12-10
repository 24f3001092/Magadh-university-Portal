import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const routes = [
  { path: '/', name: 'home', component: () => import('../views/HomeView.vue') },
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue') },
  { path: '/dashboard', name: 'dashboard', component: () => import('../views/DashboardView.vue'), meta: { requiresAuth: true } },
  { path: '/services', name: 'services', component: () => import('../views/ServicesView.vue') },
  { path: '/applications', name: 'applications', component: () => import('../views/ApplicationsView.vue'), meta: { requiresAuth: true } },
  { path: '/results', name: 'results', component: () => import('../views/ResultsView.vue'), meta: { requiresAuth: true } },
  { path: '/college', name: 'college', component: () => import('../views/CollegeDashboardView.vue'), meta: { requiresAuth: true, role: 'college' } },
  { path: '/grievances', name: 'grievances', component: () => import('../views/GrievanceView.vue'), meta: { requiresAuth: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.requiresAuth && !auth.user) {
    return { name: 'login' }
  }
  if (to.meta.role && auth.user && auth.user.role !== to.meta.role) {
    return { name: 'dashboard' }
  }
})

export default router
