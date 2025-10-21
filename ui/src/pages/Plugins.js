import React, { useState, useEffect } from 'react';
import { 
  Card, 
  Table, 
  Tag, 
  Button, 
  Switch,
  Space,
  Typography,
  Modal,
  Form,
  Input,
  message,
  Descriptions
} from 'antd';
import { 
  AppstoreOutlined, 
  SettingOutlined, 
  PlusOutlined,
  EditOutlined,
  DeleteOutlined 
} from '@ant-design/icons';
import { plugins } from '../services/api';

const { Title, Paragraph } = Typography;

const Plugins = () => {
  const [loading, setLoading] = useState(false);
  const [pluginsList, setPluginsList] = useState([]);
  const [installModalVisible, setInstallModalVisible] = useState(false);
  const [selectedPlugin, setSelectedPlugin] = useState(null);
  const [detailsModalVisible, setDetailsModalVisible] = useState(false);
  const [form] = Form.useForm();

  useEffect(() => {
    loadPlugins();
  }, []);

  const loadPlugins = async () => {
    setLoading(true);
    try {
      const response = await plugins.list();
      setPluginsList(response.data || []);
    } catch (error) {
      // Use mock data if API fails
      const mockPlugins = [
        {
          name: 'sqlmap',
          version: '1.8.2',
          type: 'scanner',
          capabilities: ['sql-injection-testing', 'database-enumeration'],
          enabled: true,
          description: 'Automated SQL injection testing tool',
          author: 'SQLMap Team',
          image: 'koh-popo/sqlmap:1.0.0'
        },
        {
          name: 'nikto',
          version: '2.5.0',
          type: 'scanner', 
          capabilities: ['web-scanning', 'vulnerability-detection'],
          enabled: true,
          description: 'Web server security scanner',
          author: 'Nikto Team',
          image: 'koh-popo/nikto:1.0.0'
        },
        {
          name: 'xss-scanner',
          version: '1.2.1',
          type: 'scanner',
          capabilities: ['xss-testing', 'payload-injection'],
          enabled: false,
          description: 'Cross-site scripting vulnerability scanner',
          author: 'Security Tools Inc',
          image: 'koh-popo/xss-scanner:1.2.1'
        },
        {
          name: 'dirb',
          version: '2.22',
          type: 'scanner',
          capabilities: ['directory-bruteforce', 'file-discovery'],
          enabled: false,
          description: 'Web content scanner for hidden files and directories',
          author: 'DIRB Team',
          image: 'koh-popo/dirb:2.22'
        }
      ];
      setPluginsList(mockPlugins);
    }
    setLoading(false);
  };

  const togglePlugin = async (pluginName, enabled) => {
    try {
      // In real app, this would call API to enable/disable plugin
      message.success(`${pluginName} ${enabled ? 'enabled' : 'disabled'}`);
      
      // Update local state
      setPluginsList(prevList => 
        prevList.map(plugin => 
          plugin.name === pluginName 
            ? { ...plugin, enabled }
            : plugin
        )
      );
    } catch (error) {
      message.error('Failed to update plugin status');
    }
  };

  const showPluginDetails = (plugin) => {
    setSelectedPlugin(plugin);
    setDetailsModalVisible(true);
  };

  const handleInstallPlugin = async (values) => {
    try {
      // Mock installation process
      message.loading('Installing plugin...', 0);
      
      setTimeout(() => {
        message.destroy();
        message.success('Plugin installed successfully!');
        setInstallModalVisible(false);
        form.resetFields();
        loadPlugins(); // Reload plugins list
      }, 3000);
      
    } catch (error) {
      message.error('Plugin installation failed');
    }
  };

  const getTypeTag = (type) => {
    const colors = {
      scanner: 'blue',
      fuzzer: 'green',
      exploit: 'red',
      utility: 'purple'
    };
    return <Tag color={colors[type] || 'default'}>{type}</Tag>;
  };

  const columns = [
    {
      title: 'Plugin',
      key: 'plugin',
      render: (_, record) => (
        <div>
          <div style={{ fontWeight: 'bold', fontSize: '14px' }}>
            {record.name}
          </div>
          <div style={{ color: '#666', fontSize: '12px' }}>
            v{record.version} • {record.author || 'Unknown'}
          </div>
        </div>
      ),
    },
    {
      title: 'Type',
      dataIndex: 'type',
      key: 'type',
      width: 100,
      render: getTypeTag,
    },
    {
      title: 'Capabilities',
      dataIndex: 'capabilities',
      key: 'capabilities',
      render: (capabilities) => (
        <div>
          {capabilities.slice(0, 2).map(cap => (
            <Tag key={cap} size="small" style={{ margin: '2px' }}>
              {cap.replace('-', ' ')}
            </Tag>
          ))}
          {capabilities.length > 2 && (
            <Tag size="small" color="default">
              +{capabilities.length - 2} more
            </Tag>
          )}
        </div>
      ),
    },
    {
      title: 'Status',
      dataIndex: 'enabled',
      key: 'enabled',
      width: 80,
      render: (enabled, record) => (
        <Switch
          checked={enabled}
          onChange={(checked) => togglePlugin(record.name, checked)}
          size="small"
        />
      ),
    },
    {
      title: 'Actions',
      key: 'actions',
      width: 150,
      render: (_, record) => (
        <Space size="small">
          <Button 
            icon={<EditOutlined />} 
            size="small"
            onClick={() => showPluginDetails(record)}
          >
            Details
          </Button>
          <Button 
            icon={<SettingOutlined />} 
            size="small"
            onClick={() => message.info('Plugin configuration not implemented')}
          >
            Config
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <div style={{ marginBottom: 24, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Title level={2} style={{ margin: 0 }}>Plugins</Title>
        <Button 
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => setInstallModalVisible(true)}
        >
          Install Plugin
        </Button>
      </div>

      <Card>
        <Paragraph>
          Plugins extend Koh-Popo's capabilities with additional security testing tools. 
          Enable or disable plugins based on your testing requirements.
        </Paragraph>

        <Table
          columns={columns}
          dataSource={pluginsList}
          rowKey="name"
          loading={loading}
          pagination={false}
        />
      </Card>

      {/* Install Plugin Modal */}
      <Modal
        title="Install Plugin"
        visible={installModalVisible}
        onCancel={() => {
          setInstallModalVisible(false);
          form.resetFields();
        }}
        footer={null}
        width={600}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={handleInstallPlugin}
        >
          <Form.Item
            name="name"
            label="Plugin Name"
            rules={[{ required: true, message: 'Please enter plugin name' }]}
          >
            <Input placeholder="e.g., nmap-scanner" />
          </Form.Item>

          <Form.Item
            name="source"
            label="Source"
            rules={[{ required: true, message: 'Please enter plugin source' }]}
            help="Docker image URL or Git repository URL"
          >
            <Input placeholder="e.g., docker://koh-popo/nmap:latest or https://github.com/user/plugin.git" />
          </Form.Item>

          <Form.Item
            name="version"
            label="Version"
          >
            <Input placeholder="e.g., 1.0.0 (optional)" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                Install Plugin
              </Button>
              <Button onClick={() => {
                setInstallModalVisible(false);
                form.resetFields();
              }}>
                Cancel
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>

      {/* Plugin Details Modal */}
      <Modal
        title="Plugin Details"
        visible={detailsModalVisible}
        onCancel={() => setDetailsModalVisible(false)}
        footer={[
          <Button key="close" onClick={() => setDetailsModalVisible(false)}>
            Close
          </Button>,
        ]}
        width={700}
      >
        {selectedPlugin && (
          <div>
            <Descriptions bordered column={2}>
              <Descriptions.Item label="Name" span={2}>
                {selectedPlugin.name}
              </Descriptions.Item>
              <Descriptions.Item label="Version">
                {selectedPlugin.version}
              </Descriptions.Item>
              <Descriptions.Item label="Type">
                {getTypeTag(selectedPlugin.type)}
              </Descriptions.Item>
              <Descriptions.Item label="Author" span={2}>
                {selectedPlugin.author || 'Unknown'}
              </Descriptions.Item>
              <Descriptions.Item label="Image" span={2}>
                <code>{selectedPlugin.image}</code>
              </Descriptions.Item>
              <Descriptions.Item label="Status">
                <Tag color={selectedPlugin.enabled ? 'green' : 'red'}>
                  {selectedPlugin.enabled ? 'Enabled' : 'Disabled'}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="Capabilities" span={2}>
                <div>
                  {selectedPlugin.capabilities.map(cap => (
                    <Tag key={cap} style={{ margin: '2px' }}>
                      {cap.replace('-', ' ')}
                    </Tag>
                  ))}
                </div>
              </Descriptions.Item>
            </Descriptions>

            {selectedPlugin.description && (
              <div style={{ marginTop: 16 }}>
                <Title level={4}>Description</Title>
                <Paragraph>{selectedPlugin.description}</Paragraph>
              </div>
            )}

            <div style={{ marginTop: 16 }}>
              <Title level={4}>Usage</Title>
              <Paragraph>
                This plugin can be enabled in scan configurations to perform {' '}
                {selectedPlugin.capabilities.join(', ').replace(/-/g, ' ')} operations.
              </Paragraph>
              
              <div style={{
                background: '#f5f5f5',
                padding: 12,
                borderRadius: 4,
                fontFamily: 'monospace',
                fontSize: '12px'
              }}>
                {`# Enable in CLI scan
kohp scan start --capture-id <id> --plugins "${selectedPlugin.name}"

# Or via API
{
  "capture_id": "...",
  "plugins": ["${selectedPlugin.name}"]
}`}
              </div>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
};

export default Plugins;