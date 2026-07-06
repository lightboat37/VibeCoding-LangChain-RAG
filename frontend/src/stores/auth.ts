import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authAPI } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string>(sessionStorage.getItem('token') || '')
  const userInfo = ref<any>(null)

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => userInfo.value?.is_admin ?? false)
  const username = computed(() => userInfo.value?.username ?? '')

  // 初始化：自动获取用户信息
  async function init() {
    if (token.value) {
      try {
        const res = await authAPI.getMe()
        userInfo.value = res.data
      } catch {
        logout()
      }
    }
  }

  async function login(username: string, password: string) {
    const res = await authAPI.login({ username, password })
    setToken(res.data.access_token)
    // 获取用户信息
    const meRes = await authAPI.getMe()
    userInfo.value = meRes.data
  }

  async function register(username: string, password: string, email?: string) {
    await authAPI.register({ username, password, email })
  }

  function setToken(t: string) {
    token.value = t
    sessionStorage.setItem('token', t)
  }

  function logout() {
    token.value = ''
    userInfo.value = null
    sessionStorage.removeItem('token')
  }

  return {
    token,
    userInfo,
    isLoggedIn,
    isAdmin,
    username,
    init,
    login,
    register,
    logout,
  }
})
