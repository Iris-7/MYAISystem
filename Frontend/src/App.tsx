/**
 * 应用主组件
 * 配置路由系统，实现登录保护（ProtectedRoute）和公开路由（PublicOnlyRoute）
 * 应用初始化时检查 token 有效性，确保用户状态正确
 */
import React, { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './stores/authStore'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import ChatPage from './pages/ChatPage'
import HomePage from './pages/HomePage'

// 需要登录的页面包装组件
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

// 已登录用户访问认证页面时重定向到首页
const PublicOnlyRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
  if (isAuthenticated) {
    return <Navigate to="/chat" replace />
  }
  return <>{children}</>
}

const App: React.FC = () => {
  // 应用初始化 - 检查 token 有效性
  const setCurrentUser = useAuthStore((state) => state.setCurrentUser)
  useEffect(() => {
    setCurrentUser()
  }, [setCurrentUser])

  return (
    <BrowserRouter>
      <Routes>
        {/* 公开路由 - 未登录时可访问 */}
        <Route
          path="/login"
          element={
            <PublicOnlyRoute>
              <LoginPage />
            </PublicOnlyRoute>
          }
        />
        <Route
          path="/register"
          element={
            <PublicOnlyRoute>
              <RegisterPage />
            </PublicOnlyRoute>
          }
        />

        {/* 受保护路由 - 需要登录 */}
        <Route
          path="/chat"
          element={
            <ProtectedRoute>
              <ChatPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <HomePage />
            </ProtectedRoute>
          }
        />

        {/* 默认重定向到聊天页 */}
        <Route path="*" element={<Navigate to="/chat" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App