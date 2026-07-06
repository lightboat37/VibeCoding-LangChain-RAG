import { createRouter, createWebHashHistory, RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { noAuth: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/RegisterView.vue'),
    meta: { noAuth: true },
  },
  {
    path: '/',
    redirect: '/chat',
  },
  {
    path: '/chat',
    name: 'Chat',
    component: () => import('@/views/ChatView.vue'),
  },
  {
    path: '/chat/:id',
    name: 'ChatDetail',
    component: () => import('@/views/ChatView.vue'),
  },
  {
    path: '/kb',
    name: 'KBManage',
    component: () => import('@/views/KBManageView.vue'),
    meta: { adminOnly: true },
  },
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('@/views/ProfileView.vue'),
  },
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
})

// 路由守卫 - 登录验证 + 管理员权限 + 自动恢复用户信息
router.beforeEach(async (to, _from, next) => {
  const authStore = useAuthStore()

  // 如果已登录但 userInfo 为空，尝试从后端恢复用户信息
  if (authStore.isLoggedIn && !authStore.userInfo) {
    try {
      await authStore.init()
    } catch {
      // init 失败不阻塞导航
    }
  }

  // 无需认证的页面
  if (to.meta.noAuth) {
    if (authStore.isLoggedIn && (to.name === 'Login' || to.name === 'Register')) {
      next('/chat')
    } else {
      next()
    }
    return
  }

  // 需要登录
  if (!authStore.isLoggedIn) {
    next('/login')
    return
  }

  // 管理员页面
  if (to.meta.adminOnly && !authStore.isAdmin) {
    next('/chat')
    return
  }

  next()
})

export default router
