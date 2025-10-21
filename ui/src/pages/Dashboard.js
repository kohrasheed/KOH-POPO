import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Statistic, Progress, Table, Tag, Button, Typography, message } from 'antd';
import { 
  BugOutlined, 
  PlayCircleOutlined, 
  FileTextOutlined, 
  SecurityScanOutlined,
  ReloadOutlined 
} from '@ant-design/icons';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { scans, captures } from '../services/api';
import api from '../services/api';

const { Title } = Typography;

const Dashboard = () => {
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    totalRuns: 0,
    activeRuns: 0,
    totalFindings: 0,
    criticalFindings: 0
  });
  const [recentRuns, setRecentRuns] = useState([]);
  const [recentCaptures, setRecentCaptures] = useState([]);
  const [findingsChart, setFindingsChart] = useState([]);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    setLoading(true);
    try {
      // Load recent runs
      const runsResponse = await scans.list({ limit: 10 });
      const runs = runsResponse.data || [];
      setRecentRuns(runs);

      // Load recent captures
      const capturesResponse = await captures.list({ limit: 10 });
      const capturesData = capturesResponse.data?.captures || [];
      setRecentCaptures(capturesData);

      // Calculate stats
      const totalRuns = runs.length;
      const activeRuns = runs.filter(run => run.status === 'running' || run.status === 'queued').length;
      
      // Mock findings data - in real app, this would come from API
      const totalFindings = 45;
      const criticalFindings = 3;
      
      setStats({
        totalRuns,
        activeRuns, 
        totalFindings,
        criticalFindings
      });

      // Mock chart data
      setFindingsChart([
        { name: 'Critical', value: 3, color: '#ff4d4f' },
        { name: 'High', value: 8, color: '#ff7a45' },
        { name: 'Medium', value: 15, color: '#faad14' },
        { name: 'Low', value: 19, color: '#52c41a' },
      ]);

    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    }
    setLoading(false);
  };

  const getStatusTag = (status) => {
    const statusConfig = {
      completed: { color: 'success', text: 'Completed' },
      running: { color: 'processing', text: 'Running' },
      failed: { color: 'error', text: 'Failed' },
      queued: { color: 'default', text: 'Queued' }
    };
    
    const config = statusConfig[status] || { color: 'default', text: status };
    return <Tag color={config.color}>{config.text}</Tag>;
  };

  // Check if capture has parameters for scanning
  const hasParameters = (capture) => {
    if (!capture) return false;
    
    // Check URL parameters
    const url = capture.path || '';
    const hasUrlParams = url.includes('?') && url.split('?')[1].includes('=');
    
    // Check POST body parameters
    const body = capture.request_body || '';
    const hasBodyParams = body && (
      body.includes('=') || // form data
      (body.startsWith('{') && body.includes(':')) || // JSON
      body.includes('&') // URL encoded
    );
    
    return hasUrlParams || hasBodyParams;
  };

  // Start SQLMap scan on capture
  const startSQLMapScan = async (captureId) => {
    try {
      // Call the dedicated SQLMap endpoint
      const response = await api.post(`/api/v1/scan/sqlmap?capture_id=${captureId}`);
      message.success(`SQLMap scan started! Run ID: ${response.data.run_id}`);
      loadDashboardData(); // Refresh data
    } catch (error) {
      console.error('SQLMap scan error:', error);
      message.error(error.response?.data?.detail || 'Failed to start SQLMap scan');
    }
  };

  const runsColumns = [
    {
      title: 'Run ID',
      dataIndex: 'run_id',
      key: 'run_id',
      render: (text) => text.substring(0, 8) + '...',
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: getStatusTag,
    },
    {
      title: 'Plugins',
      dataIndex: 'plugins',
      key: 'plugins',
      render: (plugins) => plugins?.join(', ') || 'N/A',
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (text) => new Date(text).toLocaleDateString(),
    },
  ];

  const capturesColumns = [
    {
      title: 'Method',
      dataIndex: 'method',
      key: 'method',
      render: (method) => <Tag color="blue">{method}</Tag>,
    },
    {
      title: 'URL',
      dataIndex: 'path',
      key: 'path',
      render: (url) => {
        const shortUrl = url && url.length > 50 ? url.substring(0, 50) + '...' : url;
        return <span title={url}>{shortUrl}</span>;
      },
    },
    {
      title: 'Status',
      dataIndex: 'status_code',
      key: 'status_code',
      render: (status) => {
        const color = status >= 200 && status < 300 ? 'success' : 
                     status >= 400 ? 'error' : 'warning';
        return <Tag color={color}>{status}</Tag>;
      },
    },
    {
      title: 'Parameters',
      key: 'parameters',
      render: (_, record) => {
        const hasParams = hasParameters(record);
        return hasParams ? 
          <Tag color="orange">Has Parameters</Tag> : 
          <Tag color="default">No Parameters</Tag>;
      },
    },
    {
      title: 'Action',
      key: 'action',
      render: (_, record) => {
        const hasParams = hasParameters(record);
        return hasParams ? (
          <Button 
            type="primary" 
            size="small"
            icon={<SecurityScanOutlined />}
            onClick={() => startSQLMapScan(record.capture_id)}
          >
            Scan
          </Button>
        ) : (
          <Button size="small" disabled>
            No Parameters
          </Button>
        );
      },
    },
  ];

  const StatCard = ({ title, value, icon, color, suffix }) => (
    <Card>
      <Statistic
        title={title}
        value={value}
        prefix={React.cloneElement(icon, { style: { color } })}
        suffix={suffix}
        valueStyle={{ color }}
      />
    </Card>
  );

  return (
    <div style={{ padding: 24 }}>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={2} style={{ margin: 0 }}>Dashboard</Title>
        <Button 
          icon={<ReloadOutlined />} 
          onClick={loadDashboardData}
          loading={loading}
        >
          Refresh
        </Button>
      </div>

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Total Runs"
            value={stats.totalRuns}
            icon={<PlayCircleOutlined />}
            color="#1890ff"
          />
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Active Runs"
            value={stats.activeRuns}
            icon={<SecurityScanOutlined />}
            color="#52c41a"
          />
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Total Findings"
            value={stats.totalFindings}
            icon={<BugOutlined />}
            color="#faad14"
          />
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <StatCard
            title="Critical Findings"
            value={stats.criticalFindings}
            icon={<FileTextOutlined />}
            color="#ff4d4f"
          />
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} lg={12}>
          <Card title="Recent Scan Runs" loading={loading}>
            <Table
              columns={runsColumns}
              dataSource={recentRuns}
              rowKey="run_id"
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
        
        <Col xs={24} lg={12}>
          <Card title="Recent Captures" loading={loading}>
            <Table
              columns={capturesColumns}
              dataSource={recentCaptures}
              rowKey="id"
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24}>
          <Card title="Findings by Severity" loading={loading}>
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={findingsChart}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={100}
                  paddingAngle={5}
                  dataKey="value"
                >
                  {findingsChart.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <div style={{ textAlign: 'center', marginTop: 16 }}>
              {findingsChart.map((item) => (
                <Tag key={item.name} color={item.color} style={{ margin: '2px' }}>
                  {item.name}: {item.value}
                </Tag>
              ))}
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Dashboard;