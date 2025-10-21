import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Table, 
  Tag, 
  Button, 
  Input, 
  Select, 
  Space,
  Modal,
  Descriptions,
  Typography,
  Row,
  Col,
  Statistic,
  message,
  Tooltip
} from 'antd';
import { 
  BugOutlined, 
  EyeOutlined, 
  DownloadOutlined,
  SearchOutlined,
  FileTextOutlined,
  AlertOutlined 
} from '@ant-design/icons';
import { scans } from '../services/api';
import fileDownload from 'js-file-download';

const { Title, Paragraph, Text } = Typography;
const { Search } = Input;
const { Option } = Select;

const Findings = () => {
  const [loading, setLoading] = useState(false);
  const [findings, setFindings] = useState([]);
  const [filteredFindings, setFilteredFindings] = useState([]);
  const [selectedFinding, setSelectedFinding] = useState(null);
  const [detailsVisible, setDetailsVisible] = useState(false);
  const [filters, setFilters] = useState({
    severity: '',
    tool: '',
    status: '',
    search: ''
  });
  const [stats, setStats] = useState({
    total: 0,
    critical: 0,
    high: 0,
    medium: 0,
    low: 0
  });

  useEffect(() => {
    loadFindings();
  }, []);

  useEffect(() => {
    applyFilters();
    calculateStats();
  }, [findings, filters]);

  const loadFindings = async () => {
    setLoading(true);
    try {
      // Mock data - in real app, this would come from API
      const mockFindings = [
        {
          finding_id: 'f1',
          run_id: 'r1',
          title: 'SQL Injection in /api/users',
          description: 'SQL injection vulnerability detected in the id parameter',
          severity: 'HIGH',
          cvss_score: 8.5,
          tool: 'sqlmap',
          status: 'open',
          created_at: new Date().toISOString(),
          evidence: [
            {
              type: 'request',
              content: "GET /api/users?id=1' OR '1'='1 HTTP/1.1"
            }
          ],
          reproduction_steps: [
            "Navigate to /api/users?id=1",
            "Modify id parameter to include SQL injection payload",
            "Observe successful data extraction"
          ],
          remediation: [
            "Use parameterized queries",
            "Validate input parameters",
            "Apply principle of least privilege"
          ]
        },
        {
          finding_id: 'f2',
          run_id: 'r1', 
          title: 'XSS Vulnerability in Search',
          description: 'Reflected XSS vulnerability in search parameter',
          severity: 'MEDIUM',
          cvss_score: 6.1,
          tool: 'xss-scanner',
          status: 'open',
          created_at: new Date().toISOString(),
        },
        {
          finding_id: 'f3',
          run_id: 'r2',
          title: 'Information Disclosure',
          description: 'Server exposes sensitive information in error messages',
          severity: 'LOW',
          cvss_score: 3.7,
          tool: 'nikto',
          status: 'confirmed',
          created_at: new Date().toISOString(),
        }
      ];
      
      setFindings(mockFindings);
    } catch (error) {
      message.error('Failed to load findings');
    }
    setLoading(false);
  };

  const applyFilters = () => {
    let filtered = [...findings];

    if (filters.severity) {
      filtered = filtered.filter(f => f.severity === filters.severity);
    }

    if (filters.tool) {
      filtered = filtered.filter(f => f.tool === filters.tool);
    }

    if (filters.status) {
      filtered = filtered.filter(f => f.status === filters.status);
    }

    if (filters.search) {
      const search = filters.search.toLowerCase();
      filtered = filtered.filter(f => 
        f.title.toLowerCase().includes(search) ||
        f.description.toLowerCase().includes(search) ||
        f.finding_id.toLowerCase().includes(search)
      );
    }

    setFilteredFindings(filtered);
  };

  const calculateStats = () => {
    const stats = {
      total: findings.length,
      critical: findings.filter(f => f.severity === 'CRITICAL').length,
      high: findings.filter(f => f.severity === 'HIGH').length,
      medium: findings.filter(f => f.severity === 'MEDIUM').length,
      low: findings.filter(f => f.severity === 'LOW').length,
    };
    setStats(stats);
  };

  const getSeverityTag = (severity) => {
    const colors = {
      CRITICAL: 'red',
      HIGH: 'orange', 
      MEDIUM: 'gold',
      LOW: 'green'
    };
    return <Tag color={colors[severity]}>{severity}</Tag>;
  };

  const getStatusTag = (status) => {
    const colors = {
      open: 'blue',
      confirmed: 'orange',
      false_positive: 'gray',
      fixed: 'green'
    };
    return <Tag color={colors[status]}>{status.replace('_', ' ')}</Tag>;
  };

  const showFindingDetails = (finding) => {
    setSelectedFinding(finding);
    setDetailsVisible(true);
  };

  const exportFindings = (format) => {
    try {
      if (format === 'json') {
        const data = JSON.stringify(filteredFindings, null, 2);
        fileDownload(data, 'findings.json', 'application/json');
      } else if (format === 'csv') {
        const headers = ['Finding ID', 'Title', 'Severity', 'CVSS', 'Tool', 'Status'];
        const rows = filteredFindings.map(f => [
          f.finding_id,
          f.title,
          f.severity,
          f.cvss_score || '',
          f.tool,
          f.status
        ]);
        
        const csv = [headers, ...rows].map(row => 
          row.map(field => `"${field}"`).join(',')
        ).join('\n');
        
        fileDownload(csv, 'findings.csv', 'text/csv');
      }
      
      message.success(`Findings exported as ${format.toUpperCase()}`);
    } catch (error) {
      message.error('Export failed');
    }
  };

  const columns = [
    {
      title: 'Finding ID',
      dataIndex: 'finding_id',
      key: 'finding_id',
      width: 120,
      render: (text) => (
        <Tooltip title={text}>
          <Text code>{text.substring(0, 8)}...</Text>
        </Tooltip>
      ),
    },
    {
      title: 'Title',
      dataIndex: 'title',
      key: 'title',
      render: (text, record) => (
        <Button type="link" onClick={() => showFindingDetails(record)}>
          {text}
        </Button>
      ),
    },
    {
      title: 'Severity',
      dataIndex: 'severity',
      key: 'severity',
      width: 100,
      render: getSeverityTag,
      sorter: (a, b) => {
        const order = { CRITICAL: 4, HIGH: 3, MEDIUM: 2, LOW: 1 };
        return order[b.severity] - order[a.severity];
      },
    },
    {
      title: 'CVSS',
      dataIndex: 'cvss_score',
      key: 'cvss_score',
      width: 80,
      render: (score) => score ? score.toFixed(1) : 'N/A',
      sorter: (a, b) => (a.cvss_score || 0) - (b.cvss_score || 0),
    },
    {
      title: 'Tool',
      dataIndex: 'tool',
      key: 'tool',
      width: 100,
      render: (tool) => <Tag>{tool}</Tag>,
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: getStatusTag,
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 120,
      render: (text) => new Date(text).toLocaleDateString(),
      sorter: (a, b) => new Date(a.created_at) - new Date(b.created_at),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 100,
      render: (_, record) => (
        <Button 
          icon={<EyeOutlined />} 
          size="small"
          onClick={() => showFindingDetails(record)}
        >
          Details
        </Button>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={2} style={{ margin: 0 }}>Security Findings</Title>
        <Space>
          <Button 
            icon={<DownloadOutlined />} 
            onClick={() => exportFindings('json')}
          >
            Export JSON
          </Button>
          <Button 
            icon={<DownloadOutlined />} 
            onClick={() => exportFindings('csv')}
          >
            Export CSV
          </Button>
        </Space>
      </div>

      {/* Statistics Cards */}
      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="Total Findings"
              value={stats.total}
              prefix={<BugOutlined />}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="Critical"
              value={stats.critical}
              prefix={<AlertOutlined />}
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="High"
              value={stats.high}
              valueStyle={{ color: '#ff7a45' }}
            />
          </Card>
        </Col>
        <Col xs={12} sm={6}>
          <Card>
            <Statistic
              title="Medium + Low"
              value={stats.medium + stats.low}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
      </Row>

      <Card>
        {/* Filters */}
        <div style={{ marginBottom: 16, display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          <Search
            placeholder="Search findings..."
            allowClear
            style={{ width: 300 }}
            onChange={(e) => setFilters({ ...filters, search: e.target.value })}
          />
          <Select
            placeholder="Filter by Severity"
            allowClear
            style={{ width: 150 }}
            onChange={(value) => setFilters({ ...filters, severity: value })}
          >
            <Option value="CRITICAL">Critical</Option>
            <Option value="HIGH">High</Option>
            <Option value="MEDIUM">Medium</Option>
            <Option value="LOW">Low</Option>
          </Select>
          <Select
            placeholder="Filter by Tool"
            allowClear
            style={{ width: 150 }}
            onChange={(value) => setFilters({ ...filters, tool: value })}
          >
            <Option value="sqlmap">SQLMap</Option>
            <Option value="nikto">Nikto</Option>
            <Option value="xss-scanner">XSS Scanner</Option>
          </Select>
          <Select
            placeholder="Filter by Status"
            allowClear
            style={{ width: 150 }}
            onChange={(value) => setFilters({ ...filters, status: value })}
          >
            <Option value="open">Open</Option>
            <Option value="confirmed">Confirmed</Option>
            <Option value="false_positive">False Positive</Option>
            <Option value="fixed">Fixed</Option>
          </Select>
        </div>

        <Table
          columns={columns}
          dataSource={filteredFindings}
          rowKey="finding_id"
          loading={loading}
          pagination={{
            total: filteredFindings.length,
            pageSize: 20,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total, range) => `${range[0]}-${range[1]} of ${total} findings`,
          }}
        />
      </Card>

      {/* Finding Details Modal */}
      <Modal
        title="Finding Details"
        visible={detailsVisible}
        onCancel={() => setDetailsVisible(false)}
        footer={[
          <Button key="close" onClick={() => setDetailsVisible(false)}>
            Close
          </Button>,
        ]}
        width={900}
      >
        {selectedFinding && (
          <div>
            <Descriptions bordered column={2} style={{ marginBottom: 16 }}>
              <Descriptions.Item label="Finding ID" span={2}>
                {selectedFinding.finding_id}
              </Descriptions.Item>
              <Descriptions.Item label="Title" span={2}>
                {selectedFinding.title}
              </Descriptions.Item>
              <Descriptions.Item label="Severity">
                {getSeverityTag(selectedFinding.severity)}
              </Descriptions.Item>
              <Descriptions.Item label="CVSS Score">
                {selectedFinding.cvss_score || 'N/A'}
              </Descriptions.Item>
              <Descriptions.Item label="Tool">
                <Tag>{selectedFinding.tool}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="Status">
                {getStatusTag(selectedFinding.status)}
              </Descriptions.Item>
              <Descriptions.Item label="Description" span={2}>
                {selectedFinding.description}
              </Descriptions.Item>
            </Descriptions>

            {selectedFinding.evidence && selectedFinding.evidence.length > 0 && (
              <div style={{ marginBottom: 16 }}>
                <Title level={4}>Evidence</Title>
                {selectedFinding.evidence.map((evidence, index) => (
                  <Card key={index} size="small" style={{ marginBottom: 8 }}>
                    <Text strong>Type: </Text>{evidence.type}
                    <div style={{ 
                      marginTop: 8,
                      padding: 8,
                      backgroundColor: '#f5f5f5',
                      borderRadius: 4,
                      fontFamily: 'monospace',
                      fontSize: '12px',
                      whiteSpace: 'pre-wrap'
                    }}>
                      {evidence.content}
                    </div>
                  </Card>
                ))}
              </div>
            )}

            {selectedFinding.reproduction_steps && (
              <div style={{ marginBottom: 16 }}>
                <Title level={4}>Reproduction Steps</Title>
                <ol>
                  {selectedFinding.reproduction_steps.map((step, index) => (
                    <li key={index}>{step}</li>
                  ))}
                </ol>
              </div>
            )}

            {selectedFinding.remediation && (
              <div>
                <Title level={4}>Remediation</Title>
                <ul>
                  {selectedFinding.remediation.map((item, index) => (
                    <li key={index}>{item}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
};

export default Findings;