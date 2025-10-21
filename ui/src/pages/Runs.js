import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Table, 
  Button, 
  Tag, 
  Space, 
  Input, 
  Select, 
  Progress,
  Modal,
  Descriptions,
  Typography,
  message
} from 'antd';
import { 
  PlayCircleOutlined, 
  EyeOutlined, 
  ReloadOutlined, 
  SearchOutlined,
  StopOutlined 
} from '@ant-design/icons';
import { scans } from '../services/api';

const { Title } = Typography;
const { Search } = Input;
const { Option } = Select;

const Runs = () => {
  const [loading, setLoading] = useState(false);
  const [runs, setRuns] = useState([]);
  const [filteredRuns, setFilteredRuns] = useState([]);
  const [selectedRun, setSelectedRun] = useState(null);
  const [detailsVisible, setDetailsVisible] = useState(false);
  const [filters, setFilters] = useState({
    status: '',
    search: ''
  });

  useEffect(() => {
    loadRuns();
  }, []);

  useEffect(() => {
    applyFilters();
  }, [runs, filters]);

  const loadRuns = async () => {
    setLoading(true);
    try {
      const response = await scans.list({ limit: 100 });
      setRuns(response.data || []);
    } catch (error) {
      message.error('Failed to load runs');
    }
    setLoading(false);
  };

  const applyFilters = () => {
    let filtered = [...runs];

    if (filters.status) {
      filtered = filtered.filter(run => run.status === filters.status);
    }

    if (filters.search) {
      const search = filters.search.toLowerCase();
      filtered = filtered.filter(run => 
        run.run_id.toLowerCase().includes(search) ||
        (run.capture_id && run.capture_id.toLowerCase().includes(search)) ||
        (run.target_url && run.target_url.toLowerCase().includes(search))
      );
    }

    setFilteredRuns(filtered);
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

  const showRunDetails = async (run) => {
    setSelectedRun(run);
    setDetailsVisible(true);
    
    // Load additional details if needed
    try {
      const statusResponse = await scans.getStatus(run.run_id);
      setSelectedRun({ ...run, ...statusResponse.data });
    } catch (error) {
      console.error('Failed to load run details:', error);
    }
  };

  const columns = [
    {
      title: 'Run ID',
      dataIndex: 'run_id',
      key: 'run_id',
      render: (text) => (
        <Button type="link" onClick={() => showRunDetails({ run_id: text })}>
          {text.substring(0, 8)}...
        </Button>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'status',
      key: 'status',
      render: getStatusTag,
      filters: [
        { text: 'Completed', value: 'completed' },
        { text: 'Running', value: 'running' },
        { text: 'Failed', value: 'failed' },
        { text: 'Queued', value: 'queued' },
      ],
      onFilter: (value, record) => record.status === value,
    },
    {
      title: 'Progress',
      dataIndex: 'progress',
      key: 'progress',
      render: (progress, record) => {
        if (record.status === 'completed') return <Progress percent={100} size="small" />;
        if (record.status === 'failed') return <Progress percent={100} status="exception" size="small" />;
        if (record.status === 'running') return <Progress percent={progress || 0} size="small" />;
        return <Progress percent={0} size="small" />;
      },
    },
    {
      title: 'Target',
      key: 'target',
      render: (_, record) => {
        if (record.target_url) {
          return <span title={record.target_url}>{record.target_url.substring(0, 50)}...</span>;
        }
        if (record.capture_id) {
          return <span>Capture: {record.capture_id.substring(0, 8)}...</span>;
        }
        return 'N/A';
      },
    },
    {
      title: 'Plugins',
      dataIndex: 'plugins',
      key: 'plugins',
      render: (plugins) => (
        <div>
          {(plugins || []).map(plugin => (
            <Tag key={plugin} size="small">{plugin}</Tag>
          ))}
        </div>
      ),
    },
    {
      title: 'Created',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (text) => new Date(text).toLocaleString(),
      sorter: (a, b) => new Date(a.created_at) - new Date(b.created_at),
    },
    {
      title: 'Actions',
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Button 
            icon={<EyeOutlined />} 
            size="small"
            onClick={() => showRunDetails(record)}
          >
            Details
          </Button>
          {record.status === 'running' && (
            <Button 
              icon={<StopOutlined />} 
              size="small" 
              danger
              onClick={() => message.info('Cancel functionality not implemented')}
            >
              Cancel
            </Button>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={2} style={{ margin: 0 }}>Scan Runs</Title>
        <Button 
          icon={<ReloadOutlined />} 
          onClick={loadRuns}
          loading={loading}
        >
          Refresh
        </Button>
      </div>

      <Card>
        <div style={{ marginBottom: 16, display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          <Search
            placeholder="Search by Run ID, Capture ID, or URL"
            allowClear
            style={{ width: 300 }}
            onChange={(e) => setFilters({ ...filters, search: e.target.value })}
          />
          <Select
            placeholder="Filter by Status"
            allowClear
            style={{ width: 150 }}
            onChange={(value) => setFilters({ ...filters, status: value })}
          >
            <Option value="completed">Completed</Option>
            <Option value="running">Running</Option>
            <Option value="failed">Failed</Option>
            <Option value="queued">Queued</Option>
          </Select>
        </div>

        <Table
          columns={columns}
          dataSource={filteredRuns}
          rowKey="run_id"
          loading={loading}
          pagination={{
            total: filteredRuns.length,
            pageSize: 20,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total, range) => `${range[0]}-${range[1]} of ${total} runs`,
          }}
        />
      </Card>

      <Modal
        title="Run Details"
        visible={detailsVisible}
        onCancel={() => setDetailsVisible(false)}
        footer={[
          <Button key="close" onClick={() => setDetailsVisible(false)}>
            Close
          </Button>,
          <Button 
            key="findings" 
            type="primary"
            onClick={() => {
              // Navigate to findings page
              window.location.href = `/findings?run_id=${selectedRun?.run_id}`;
            }}
          >
            View Findings
          </Button>,
        ]}
        width={800}
      >
        {selectedRun && (
          <Descriptions bordered column={2}>
            <Descriptions.Item label="Run ID" span={2}>
              {selectedRun.run_id}
            </Descriptions.Item>
            <Descriptions.Item label="Status">
              {getStatusTag(selectedRun.status)}
            </Descriptions.Item>
            <Descriptions.Item label="Progress">
              <Progress 
                percent={selectedRun.progress || 0} 
                size="small" 
                status={selectedRun.status === 'failed' ? 'exception' : 'normal'}
              />
            </Descriptions.Item>
            {selectedRun.capture_id && (
              <Descriptions.Item label="Capture ID" span={2}>
                {selectedRun.capture_id}
              </Descriptions.Item>
            )}
            {selectedRun.target_url && (
              <Descriptions.Item label="Target URL" span={2}>
                {selectedRun.target_url}
              </Descriptions.Item>
            )}
            <Descriptions.Item label="Policy">
              {selectedRun.policy_id || 'default'}
            </Descriptions.Item>
            <Descriptions.Item label="Plugins">
              {(selectedRun.plugins || []).join(', ')}
            </Descriptions.Item>
            <Descriptions.Item label="Created">
              {new Date(selectedRun.created_at).toLocaleString()}
            </Descriptions.Item>
            {selectedRun.started_at && (
              <Descriptions.Item label="Started">
                {new Date(selectedRun.started_at).toLocaleString()}
              </Descriptions.Item>
            )}
            {selectedRun.completed_at && (
              <Descriptions.Item label="Completed">
                {new Date(selectedRun.completed_at).toLocaleString()}
              </Descriptions.Item>
            )}
            {selectedRun.error_message && (
              <Descriptions.Item label="Error" span={2}>
                <div style={{ color: '#ff4d4f', fontFamily: 'monospace' }}>
                  {selectedRun.error_message}
                </div>
              </Descriptions.Item>
            )}
          </Descriptions>
        )}
      </Modal>
    </div>
  );
};

export default Runs;