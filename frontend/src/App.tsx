import { Routes, Route } from 'react-router-dom'
import { Layout, Menu } from 'antd'
import {
  UploadOutlined,
  HistoryOutlined,
  BarChartOutlined,
  FileSearchOutlined,
} from '@ant-design/icons'
import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import UploadPage from './pages/UploadPage'
import HistoryPage from './pages/HistoryPage'
import StatisticsPage from './pages/StatisticsPage'
import './App.css'

const { Header, Sider, Content } = Layout

const menuItems = [
  {
    key: '/',
    icon: <UploadOutlined />,
    label: <Link to="/">发票识别</Link>,
  },
  {
    key: '/history',
    icon: <HistoryOutlined />,
    label: <Link to="/history">识别历史</Link>,
  },
  {
    key: '/statistics',
    icon: <BarChartOutlined />,
    label: <Link to="/statistics">统计看板</Link>,
  },
]

function App() {
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)

  return (
    <Layout className="app-layout">
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        className="app-sider"
        width={200}
        collapsedWidth={80}
        trigger={null}
      >
        <div className="logo">
          <FileSearchOutlined className="logo-icon" />
          {!collapsed && <span className="logo-text">发票识别系统</span>}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
        />
        <div className="sider-trigger" onClick={() => setCollapsed(!collapsed)}>
          {collapsed ? <span style={{ color: 'rgba(255,255,255,0.65)', fontSize: 18 }}>»</span> : <span style={{ color: 'rgba(255,255,255,0.65)', fontSize: 18 }}>«</span>}
        </div>
      </Sider>
      <Layout style={{ marginLeft: collapsed ? 80 : 200, transition: 'margin-left 0.2s' }}>
        <Header className="app-header" style={{ marginLeft: 0 }}>
          <h1>发票智能识别管理系统</h1>
        </Header>
        <Content className="app-content" style={{ marginLeft: 0 }}>
          <Routes>
            <Route path="/" element={<UploadPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/statistics" element={<StatisticsPage />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}

export default App
