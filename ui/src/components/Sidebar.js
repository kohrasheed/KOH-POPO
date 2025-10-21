import React, { useState } from 'react';
import { Layout, Menu } from 'antd';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  DashboardOutlined,
  PlayCircleOutlined,
  BugOutlined,
  UploadOutlined,
  AppstoreOutlined,
  BarChartOutlined,
} from '@ant-design/icons';

const { Sider } = Layout;

const Sidebar = () => {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    {
      key: '/',
      icon: <DashboardOutlined />,
      label: 'Dashboard',
    },
    {
      key: '/runs',
      icon: <PlayCircleOutlined />,
      label: 'Scan Runs',
    },
    {
      key: '/findings',
      icon: <BugOutlined />,
      label: 'Findings',
    },
    {
      key: '/upload',
      icon: <UploadOutlined />,
      label: 'Upload Files',
    },
    {
      key: '/plugins',
      icon: <AppstoreOutlined />,
      label: 'Plugins',
    },
  ];

  const handleMenuClick = ({ key }) => {
    navigate(key);
  };

  const getSelectedKey = () => {
    const path = location.pathname;
    if (path === '/dashboard') return '/';
    return path;
  };

  return (
    <Sider
      collapsible
      collapsed={collapsed}
      onCollapse={setCollapsed}
      style={{
        overflow: 'auto',
        height: '100vh',
        position: 'fixed',
        left: 0,
        top: 0,
        bottom: 0,
      }}
      theme="light"
    >
      <div style={{
        height: 64,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        borderBottom: '1px solid #f0f0f0',
        marginBottom: 16
      }}>
        {!collapsed ? (
          <div style={{ 
            fontSize: '18px', 
            fontWeight: 'bold',
            color: '#1890ff'
          }}>
            Koh-Popo
          </div>
        ) : (
          <div style={{ 
            fontSize: '16px', 
            fontWeight: 'bold',
            color: '#1890ff'
          }}>
            KP
          </div>
        )}
      </div>

      <Menu
        mode="inline"
        selectedKeys={[getSelectedKey()]}
        items={menuItems}
        onClick={handleMenuClick}
        style={{ border: 'none' }}
      />
    </Sider>
  );
};

export default Sidebar;