import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

// 请求拦截器 - 添加 JWT Token
request.interceptors.request.use(
  (config) => {
    const token = sessionStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

// 响应拦截器 - 统一错误处理
request.interceptors.response.use(
  (response) => response,
  (error) => {
    const { response } = error
    if (response) {
      const { status, data } = response
      const message = data?.detail || '请求失败'

      switch (status) {
        case 401:
          // Token 过期，清除登录状态
          sessionStorage.removeItem('token')
          ElMessage.error('登录已过期，请重新登录')
          setTimeout(() => {
            window.location.hash = '#/login'
          }, 1000)
          break
        case 403:
          ElMessage.error(message)
          break
        case 404:
          ElMessage.error(message)
          break
        case 400:
          ElMessage.warning(message)
          break
        case 500:
          ElMessage.error('服务器内部错误')
          break
        default:
          ElMessage.error(message)
      }
    } else {
      ElMessage.error('网络异常，请检查连接')
    }
    return Promise.reject(error)
  },
)

export default request
