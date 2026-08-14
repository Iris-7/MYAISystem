/**
 * 认证状态管理
 * 使用 Zustand 管理用户登录状态、token、用户信息
 * 提供 login、register、setCurrentUser、logout 等操作
 *
 * Token 持久化与自动登录
 * 在 src/stores/authStore.ts 中：
 * Token 存储在 sessionStorage 中
 * 页面刷新后，会自动从 sessionStorage 读取 token
 * 应用初始化时（App.tsx 的 useEffect）会调用 setCurrentUser() 验证 token 是否有效
 *
 * API 层面的保护
 * 在 src/api/baseApi.ts 中配置了请求拦截器：
 * 所有请求自动带上 Authorization: Bearer {token}
 * 如果后端返回 401（未授权），会自动清除 token 并跳转到登录页
 */
import { create } from 'zustand'
import type { User } from '../types'
import { authApi } from '../api/authApi'

interface AuthState {
  user: User | null
  token: string | null
  isAuthenticated: boolean
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (username: string, email: string, password: string) => Promise<void>
  setCurrentUser: () => Promise<void>
  logout: () => void
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  token: sessionStorage.getItem('token'),
  isAuthenticated: !!sessionStorage.getItem('token'),
  isLoading: false,

  login: async (email: string, password: string) => {
    set({ isLoading: true })
    try {
      const data = await authApi.login({ email, password })
      sessionStorage.setItem('token', data.access_token)
      set({
        token: data.access_token,
        isAuthenticated: true,
        isLoading: false,
      })
      // 获取用户信息
      const user = await authApi.getCurrentUser()
      set({ user, isLoading: false })
    } catch (error) {
      set({ isLoading: false })
      throw error
    }
  },

  register: async (username: string, email: string, password: string) => {
    set({ isLoading: true })
    try {
      await authApi.register({ username, email, password })
      set({ isLoading: false })
    } catch (error) {
      set({ isLoading: false })
      throw error
    }
  },

  setCurrentUser: async () => {
    const token = get().token
    if (!token) return
    try {
      const user = await authApi.getCurrentUser()
      set({ user, isAuthenticated: true })
    } catch {
      get().logout()
    }
  },

  logout: () => {
    sessionStorage.removeItem('token')
    set({ user: null, token: null, isAuthenticated: false })
  },
}))