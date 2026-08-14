/**
 * API 基础配置
 * 创建 axios 实例，配置请求拦截器（自动添加 token）和响应拦截器（处理 401 错误）
 * 所有 API 请求都通过此实例发送
 */
import axios from 'axios'
import { useAuthStore } from '../stores/authStore'

const BASE_URL = '/api'

const instance = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截器 - 自动添加 token
instance.interceptors.request.use(
  (config) => {
    const token = sessionStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// 响应拦截器 - 处理 401
instance.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token 失效，清除状态并跳转登录页
      useAuthStore.getState().logout()
      window.location.href = '/login'
    }
    // 其他错误不全局提示，由调用方自行处理
    return Promise.reject(error)
  }
)

export default instance