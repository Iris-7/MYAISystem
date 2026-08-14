/**
 * 首页
 * 应用主页，展示功能介绍和统计数据，引导用户进入聊天页面
 */
import React from 'react'
import { Layout, Typography, Card, Button, Row, Col, Statistic } from 'antd'
import {
  MessageOutlined,
  ClockCircleOutlined,
  ThunderboltOutlined,
  ArrowRightOutlined,
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../stores/authStore'

const { Header, Content } = Layout
const { Title, Paragraph, Text } = Typography

const HomePage: React.FC = () => {
  const navigate = useNavigate()
  const user = useAuthStore((state) => state.user)

  const features = [
    {
      icon: <MessageOutlined style={{ fontSize: 24, color: '#1890ff' }} />,
      title: '智能对话',
      desc: '与 AI 进行自然流畅的多轮对话，获得精准的回答',
    },
    {
      icon: <ThunderboltOutlined style={{ fontSize: 24, color: '#faad14' }} />,
      title: '流式响应',
      desc: '实时接收 AI 回复，逐字显示，体验极致流畅的交互',
    },
    {
      icon: <ClockCircleOutlined style={{ fontSize: 24, color: '#52c41a' }} />,
      title: '会话管理',
      desc: '自动保存历史对话，轻松切换和管理多个会话',
    },
  ]

  return (
    <Layout style={{ minHeight: '100vh', background: '#f0f2f5' }}>
      {/* 顶栏 */}
      <Header
        style={{
          background: '#fff',
          boxShadow: '0 2px 8px rgba(0,0,0,0.06)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 48px',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ fontSize: 24 }}>🤖</span>
          <Title level={4} style={{ margin: 0, color: '#1a1a2e' }}>
            MYAI Assistant
          </Title>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
          <Text>{user?.username || '用户'}</Text>
          <Button
            type="primary"
            onClick={() => navigate('/chat')}
            icon={<ArrowRightOutlined />}
          >
            开始聊天
          </Button>
        </div>
      </Header>

      {/* 主内容 */}
      <Content style={{ padding: '48px 48px' }}>
        <div style={{ maxWidth: 1000, margin: '0 auto' }}>
          {/* Hero Section */}
          <div
            style={{
              textAlign: 'center',
              marginBottom: 64,
              padding: '48px 0',
            }}
          >
            <Title level={1} style={{ marginBottom: 16, fontSize: 40 }}>
              欢迎使用 MYAI Assistant
            </Title>
            <Paragraph
              style={{
                fontSize: 18,
                color: '#666',
                maxWidth: 600,
                margin: '0 auto 32px',
              }}
            >
              一个基于大语言模型的智能对话助手，为您提供高效、准确的信息服务
            </Paragraph>
            <Button
              type="primary"
              size="large"
              icon={<MessageOutlined />}
              onClick={() => navigate('/chat')}
              style={{ height: 48, fontSize: 16, borderRadius: 8 }}
            >
              立即开始对话
            </Button>
          </div>

          {/* Stats */}
          <Row gutter={[24, 24]} style={{ marginBottom: 64 }}>
            <Col xs={24} sm={8}>
              <Card hoverable style={{ textAlign: 'center' }}>
                <Statistic
                  title="智能对话"
                  value="7×24"
                  suffix=""
                  prefix={<MessageOutlined />}
                  valueStyle={{ color: '#1890ff' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card hoverable style={{ textAlign: 'center' }}>
                <Statistic
                  title="流式响应"
                  value="实时"
                  suffix=""
                  prefix={<ThunderboltOutlined />}
                  valueStyle={{ color: '#faad14' }}
                />
              </Card>
            </Col>
            <Col xs={24} sm={8}>
              <Card hoverable style={{ textAlign: 'center' }}>
                <Statistic
                  title="会话管理"
                  value="无限"
                  suffix=""
                  prefix={<ClockCircleOutlined />}
                  valueStyle={{ color: '#52c41a' }}
                />
              </Card>
            </Col>
          </Row>

          {/* Features */}
          <Title level={3} style={{ marginBottom: 32, textAlign: 'center' }}>
            核心功能
          </Title>
          <Row gutter={[24, 24]}>
            {features.map((feature, index) => (
              <Col xs={24} sm={8} key={index}>
                <Card
                  hoverable
                  style={{
                    textAlign: 'center',
                    padding: '24px 16px',
                    borderRadius: 12,
                  }}
                >
                  <div style={{ marginBottom: 16 }}>{feature.icon}</div>
                  <Title level={5} style={{ marginBottom: 8 }}>
                    {feature.title}
                  </Title>
                  <Text type="secondary">{feature.desc}</Text>
                </Card>
              </Col>
            ))}
          </Row>
        </div>
      </Content>
    </Layout>
  )
}

export default HomePage