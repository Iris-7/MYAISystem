/**
 * 聊天页面
 * 主聊天界面，包含侧边栏（会话列表）和主内容区（消息列表+输入框）
 * 支持流式响应显示，工具调用前需人工确认
 */
import React, { useState, useRef, useEffect, useCallback } from 'react'
import { Layout, Input, Button, Avatar, message, Spin, Space, Modal } from 'antd'
import {
  PlusOutlined,
  SendOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  UserOutlined,
  ToolOutlined,
} from '@ant-design/icons'
import { useChatStore } from '../stores/chatStore'
import { useAuthStore } from '../stores/authStore'
import type { Conversation, Message } from '../types'
import { chatApi } from '../api/chatApi'

const { Sider, Content } = Layout
const { TextArea } = Input

const TOOL_NAME_MAP: Record<string, string> = {
  web_search: '联网搜索',
}

const ChatPage: React.FC = () => {
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [inputValue, setInputValue] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const user = useAuthStore((state) => state.user)
  const conversations = useChatStore((state) => state.conversations)
  const currentConversation = useChatStore((state) => state.currentConversation)
  const messages = useChatStore((state) => state.messages)
  const isStreaming = useChatStore((state) => state.isStreaming)
  const streamContent = useChatStore((state) => state.streamContent)
  const pendingToolCall = useChatStore((state) => state.pendingToolCall)
  const selectConversation = useChatStore((state) => state.selectConversation)
  const createConversation = useChatStore((state) => state.createConversation)
  const addMessage = useChatStore((state) => state.addMessage)
  const setStreamContent = useChatStore((state) => state.setStreamContent)
  const setIsStreaming = useChatStore((state) => state.setIsStreaming)
  const setPendingToolCall = useChatStore((state) => state.setPendingToolCall)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamContent])

  /**
   * 解析 SSE 数据行，区分普通文本和工具确认事件
   */
  const parseSSELine = useCallback(
    (data: string): { isToolConfirm: boolean; text?: string; tools?: unknown } => {
      try {
        const parsed = JSON.parse(data)
        if (typeof parsed === 'object' && parsed !== null && parsed.type === 'tool_confirm') {
          return { isToolConfirm: true, tools: parsed.tools }
        }
        if (typeof parsed === 'string') {
          return { isToolConfirm: false, text: parsed }
        }
        if (typeof parsed === 'object' && parsed !== null) {
          return { isToolConfirm: false, text: parsed.content || parsed.delta || '' }
        }
        return { isToolConfirm: false }
      } catch {
        return { isToolConfirm: false, text: data }
      }
    },
    []
  )

  /**
   * 发起流式请求并处理 SSE 事件
   */
  const doStreamRequest = useCallback(
    async (allMessages: Message[], conversationId: number, toolApproved?: boolean | null) => {
      const userId = user?.id
      if (!userId) return

      const response = await chatApi.sendMessageStream({
        messages: allMessages,
        user_id: userId,
        conversation_id: conversationId,
        tool_approved: toolApproved ?? null,
      })

      if (!response.ok) {
        throw new Error(`请求失败: ${response.status}`)
      }

      const reader = response.body?.getReader()
      if (!reader) throw new Error('无法读取响应流')

      const decoder = new TextDecoder()
      let assistantContent = ''
      let buffer = ''
      let toolConfirmDetected = false

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          const trimmed = line.trim()
          if (!trimmed || !trimmed.startsWith('data: ')) continue

          const data = trimmed.slice(6)
          const result = parseSSELine(data)

          if (result.isToolConfirm) {
            toolConfirmDetected = true
            setPendingToolCall({
              tools: result.tools as { name: string; arguments: Record<string, string> }[],
              messages: allMessages,
              conversationId,
            })
            setIsStreaming(false)
            setStreamContent('')
            return
          }

          if (result.text) {
            assistantContent += result.text
            setStreamContent(assistantContent)
          }
        }
      }

      if (assistantContent && !toolConfirmDetected) {
        addMessage({ role: 'assistant', content: assistantContent })
      }
      setIsStreaming(false)
      setStreamContent('')
    },
    [user, parseSSELine, addMessage, setStreamContent, setIsStreaming, setPendingToolCall]
  )

  /**
   * 发送消息（首次请求，不含 tool_approved）
   */
  const handleSend = useCallback(async () => {
    if (!inputValue.trim() || isStreaming) return

    const userMessage = inputValue.trim()
    setInputValue('')

    const userId = user?.id
    if (!userId) {
      message.error('用户信息不存在，请重新登录')
      return
    }

    try {
      let conversationId = currentConversation?.id
      if (!conversationId) {
        const newConv = await createConversation(userId)
        conversationId = newConv.id
      }

      addMessage({ role: 'user', content: userMessage })
      setIsStreaming(true)
      setStreamContent('')

      const allMessages = [
        ...messages,
        { role: 'user' as const, content: userMessage },
      ]

      await doStreamRequest(allMessages, conversationId)
    } catch (error) {
      console.error('Send error:', error)
      message.error('发送消息失败，请重试')
      setIsStreaming(false)
      setStreamContent('')
    }
  }, [
    inputValue, isStreaming, user, currentConversation, messages,
    createConversation, addMessage, setStreamContent, setIsStreaming, doStreamRequest,
  ])

  /**
   * 用户确认使用工具
   */
  const handleToolApprove = useCallback(async () => {
    if (!pendingToolCall) return
    const { messages: savedMessages, conversationId } = pendingToolCall
    setPendingToolCall(null)
    setIsStreaming(true)
    setStreamContent('')

    try {
      await doStreamRequest(savedMessages, conversationId, true)
    } catch (error) {
      console.error('Tool approve error:', error)
      message.error('工具执行失败，请重试')
      setIsStreaming(false)
      setStreamContent('')
    }
  }, [pendingToolCall, setPendingToolCall, setIsStreaming, setStreamContent, doStreamRequest])

  /**
   * 用户拒绝使用工具
   */
  const handleToolReject = useCallback(async () => {
    if (!pendingToolCall) return
    const { messages: savedMessages, conversationId } = pendingToolCall
    setPendingToolCall(null)
    setIsStreaming(true)
    setStreamContent('')

    try {
      await doStreamRequest(savedMessages, conversationId, false)
    } catch (error) {
      console.error('Tool reject error:', error)
      message.error('请求失败，请重试')
      setIsStreaming(false)
      setStreamContent('')
    }
  }, [pendingToolCall, setPendingToolCall, setIsStreaming, setStreamContent, doStreamRequest])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <Layout style={{ height: '100vh' }}>
      {/* 工具确认弹窗 */}
      <Modal
        title={
          <Space>
            <ToolOutlined />
            <span>工具调用确认</span>
          </Space>
        }
        open={!!pendingToolCall}
        onOk={handleToolApprove}
        onCancel={handleToolReject}
        okText="允许使用"
        cancelText="不使用"
        centered
      >
        <p style={{ marginBottom: 12 }}>AI 希望使用以下工具来回答你的问题：</p>
        {pendingToolCall?.tools.map((tool, index) => (
          <div
            key={index}
            style={{
              padding: '8px 12px',
              background: '#f6f6f6',
              borderRadius: 8,
              marginBottom: 8,
            }}
          >
            <div style={{ fontWeight: 500, marginBottom: 4 }}>
              {TOOL_NAME_MAP[tool.name] || tool.name}
            </div>
            {Object.entries(tool.arguments).map(([key, value]) => (
              <div key={key} style={{ fontSize: 13, color: '#666' }}>
                {key}: {value}
              </div>
            ))}
          </div>
        ))}
        <p style={{ marginTop: 8, color: '#999', fontSize: 13 }}>
          点击"允许使用"将联网获取信息，点击"不使用"将基于 AI 已有知识回答。
        </p>
      </Modal>

      {/* 侧边栏 - 会话列表 */}
      <Sider
        collapsible
        collapsed={sidebarCollapsed}
        onCollapse={setSidebarCollapsed}
        width={260}
        style={{
          background: '#fff',
          borderRight: '1px solid #f0f0f0',
          overflow: 'auto',
        }}
      >
        <div style={{ padding: 16 }}>
          <Button
            type="primary"
            block
            icon={<PlusOutlined />}
            onClick={() => {
              if (user?.id) {
                createConversation(user.id)
              }
            }}
            style={{ marginBottom: 16 }}
          >
            {!sidebarCollapsed && '新建会话'}
          </Button>

          {conversations.map((conv: Conversation) => (
            <div
              key={conv.id}
              onClick={() => selectConversation(conv)}
              style={{
                padding: '12px 16px',
                borderRadius: 8,
                marginBottom: 4,
                cursor: 'pointer',
                background:
                  currentConversation?.id === conv.id ? '#e6f7ff' : 'transparent',
                border:
                  currentConversation?.id === conv.id
                    ? '1px solid #91d5ff'
                    : '1px solid transparent',
                transition: 'all 0.2s',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              <span
                style={{
                  fontSize: 14,
                  color:
                    currentConversation?.id === conv.id ? '#1890ff' : '#333',
                }}
              >
                {conv.title || '未命名会话'}
              </span>
            </div>
          ))}

          {conversations.length === 0 && (
            <div style={{ textAlign: 'center', color: '#999', marginTop: 40 }}>
              暂无会话，点击上方按钮创建
            </div>
          )}
        </div>
      </Sider>

      {/* 主内容区 - 聊天 */}
      <Content style={{ display: 'flex', flexDirection: 'column', background: '#f5f5f5' }}>
        {/* 顶栏 */}
        <div
          style={{
            height: 56,
            background: '#fff',
            borderBottom: '1px solid #f0f0f0',
            display: 'flex',
            alignItems: 'center',
            padding: '0 24px',
            justifyContent: 'space-between',
          }}
        >
          <Space>
            {sidebarCollapsed ? (
              <MenuUnfoldOutlined
                onClick={() => setSidebarCollapsed(false)}
                style={{ fontSize: 18, cursor: 'pointer' }}
              />
            ) : (
              <MenuFoldOutlined
                onClick={() => setSidebarCollapsed(true)}
                style={{ fontSize: 18, cursor: 'pointer' }}
              />
            )}
            <span style={{ fontWeight: 500 }}>
              {currentConversation?.title || 'MYAI Chat'}
            </span>
          </Space>
          <Space>
            <Avatar size="small" icon={<UserOutlined />} />
            <span>{user?.username || '用户'}</span>
          </Space>
        </div>

        {/* 消息列表 */}
        <div style={{ flex: 1, overflow: 'auto', padding: 24 }}>
          {messages.length === 0 && !streamContent && (
            <div
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                height: '100%',
                color: '#999',
                fontSize: 16,
              }}
            >
              <div style={{ textAlign: 'center' }}>
                <div style={{ fontSize: 48, marginBottom: 16 }}>💬</div>
                <p>开始一个新的对话吧</p>
              </div>
            </div>
          )}

          {[
            ...messages,
            ...(streamContent
              ? [{ role: 'assistant' as const, content: streamContent }]
              : []),
          ].map((msg: Message, index: number) => (
            <div
              key={index}
              style={{
                display: 'flex',
                marginBottom: 20,
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
              }}
            >
              <div
                style={{
                  display: 'flex',
                  maxWidth: '75%',
                  alignItems: 'flex-start',
                }}
              >
                {msg.role === 'assistant' && (
                  <Avatar
                    size="small"
                    style={{
                      background: '#722ed1',
                      marginRight: 12,
                      flexShrink: 0,
                    }}
                  >
                    AI
                  </Avatar>
                )}
                <div
                  style={{
                    padding: '12px 16px',
                    borderRadius: 12,
                    background: msg.role === 'user' ? '#1890ff' : '#fff',
                    color: msg.role === 'user' ? '#fff' : '#333',
                    lineHeight: 1.6,
                    wordBreak: 'break-word',
                    boxShadow: '0 1px 4px rgba(0,0,0,0.08)',
                  }}
                >
                  {msg.content || <Spin size="small" style={{ marginLeft: 4 }} />}
                </div>
                {msg.role === 'user' && (
                  <Avatar
                    size="small"
                    style={{
                      background: '#52c41a',
                      marginLeft: 12,
                      flexShrink: 0,
                    }}
                  >
                    我
                  </Avatar>
                )}
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        {/* 输入区域 */}
        <div
          style={{
            padding: '16px 24px',
            background: '#fff',
            borderTop: '1px solid #f0f0f0',
          }}
        >
          <div style={{ display: 'flex', gap: 12, maxWidth: 900, margin: '0 auto' }}>
            <TextArea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="输入消息... (Shift+Enter 换行)"
              autoSize={{ minRows: 1, maxRows: 4 }}
              disabled={isStreaming || !!pendingToolCall}
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={handleSend}
              loading={isStreaming}
              disabled={!inputValue.trim() || isStreaming || !!pendingToolCall}
              style={{ alignSelf: 'flex-end', height: 40 }}
            >
              发送
            </Button>
          </div>
        </div>
      </Content>
    </Layout>
  )
}

export default ChatPage
