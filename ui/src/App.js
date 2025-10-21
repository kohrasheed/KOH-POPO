import React, { useState, useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Layout, message } from 'antd';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import Dashboard from './pages/Dashboard';
import Runs from './pages/Runs';
import Findings from './pages/Findings';
import Upload from './pages/Upload';
import Plugins from './pages/Plugins';
import Login from './pages/Login';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import api from './services/api';

const { Content } = Layout;

function AppRoutes() {
  const { user, loading } = useAuth();

  if (loading) {
    return <div>Loading...</div>;
  }

  if (!user) {
    return <Login />;
  }

  return (
    <Layout>
      <Sidebar />
      <Layout>
        <Header />
        <Content>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/runs" element={<Runs />} />
            <Route path="/findings" element={<Findings />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/plugins" element={<Plugins />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}

export default App;