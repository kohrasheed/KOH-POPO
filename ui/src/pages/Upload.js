import React, { useState, useRef } from 'react';
import { 
  Card, 
  Upload, 
  Button, 
  Form, 
  Input, 
  Select, 
  message, 
  Typography,
  Row,
  Col,
  Space,
  Alert
} from 'antd';
import { 
  InboxOutlined, 
  UploadOutlined, 
  PlayCircleOutlined,
  FileTextOutlined 
} from '@ant-design/icons';
import { captures, scans } from '../services/api';

const { Title, Paragraph } = Typography;
const { Dragger } = Upload;
const { Option } = Select;

const Upload = () => {
  const [uploadLoading, setUploadLoading] = useState(false);
  const [scanLoading, setScanLoading] = useState(false);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [form] = Form.useForm();
  const fileInputRef = useRef();

  const uploadProps = {
    name: 'file',
    multiple: false,
    accept: '.koh',
    beforeUpload: (file) => {
      // Check file extension
      if (!file.name.endsWith('.koh')) {
        message.error('Only .koh files are allowed');
        return false;
      }
      
      // Check file size (50MB limit)
      const isLt50M = file.size / 1024 / 1024 < 50;
      if (!isLt50M) {
        message.error('File must be smaller than 50MB');
        return false;
      }

      return false; // Prevent auto upload
    },
    onChange: (info) => {
      const { fileList } = info;
      // Keep only the last file
      if (fileList.length > 0) {
        setUploadedFile(fileList[fileList.length - 1]);
      }
    },
  };

  const handleUpload = async (values) => {
    if (!uploadedFile) {
      message.error('Please select a .koh file to upload');
      return;
    }

    setUploadLoading(true);
    
    try {
      const response = await captures.upload(
        uploadedFile.originFileObj,
        values.project
      );

      message.success('File uploaded successfully!');
      
      // If auto-scan is enabled, start scan immediately
      if (values.autoScan) {
        setTimeout(() => {
          handleStartScan(response.data.capture_id, values.plugins);
        }, 1000);
      } else {
        message.info(`Capture ID: ${response.data.capture_id}`);
      }

      // Reset form
      setUploadedFile(null);
      form.resetFields();
      
    } catch (error) {
      message.error('Upload failed: ' + (error.response?.data?.detail || error.message));
    }
    
    setUploadLoading(false);
  };

  const handleStartScan = async (captureId, plugins) => {
    setScanLoading(true);
    
    try {
      const response = await scans.start({
        capture_id: captureId,
        plugins: plugins || ['sqlmap']
      });

      message.success(`Scan started! Run ID: ${response.data.run_id}`);
      
    } catch (error) {
      message.error('Failed to start scan: ' + (error.response?.data?.detail || error.message));
    }
    
    setScanLoading(false);
  };

  return (
    <div style={{ padding: 24 }}>
      <Title level={2} style={{ marginBottom: 24 }}>Upload Files</Title>

      <Row gutter={[24, 24]}>
        <Col xs={24} lg={16}>
          <Card title="Upload .koh File">
            <Form
              form={form}
              layout="vertical"
              onFinish={handleUpload}
              initialValues={{
                project: 'default',
                plugins: ['sqlmap'],
                autoScan: true
              }}
            >
              <Form.Item>
                <Dragger {...uploadProps} style={{ marginBottom: 16 }}>
                  <p className="ant-upload-drag-icon">
                    <InboxOutlined />
                  </p>
                  <p className="ant-upload-text">
                    Click or drag .koh file to this area to upload
                  </p>
                  <p className="ant-upload-hint">
                    Support for single file upload. Only .koh files are accepted.
                  </p>
                </Dragger>
                
                {uploadedFile && (
                  <Alert
                    message={`Selected: ${uploadedFile.name}`}
                    type="info"
                    showIcon
                    style={{ marginTop: 8 }}
                  />
                )}
              </Form.Item>

              <Form.Item
                name="project"
                label="Project"
                rules={[{ required: true, message: 'Please enter project name' }]}
              >
                <Input placeholder="Enter project name (e.g., webapp-testing)" />
              </Form.Item>

              <Form.Item
                name="plugins"
                label="Auto-scan Plugins"
                help="Select plugins to run automatically after upload"
              >
                <Select
                  mode="multiple"
                  placeholder="Select plugins for auto-scan"
                  allowClear
                >
                  <Option value="sqlmap">SQLMap</Option>
                  <Option value="nikto">Nikto</Option>
                  <Option value="xss">XSS Scanner</Option>
                </Select>
              </Form.Item>

              <Form.Item name="autoScan" valuePropName="checked">
                <input type="checkbox" id="autoScan" />
                <label htmlFor="autoScan" style={{ marginLeft: 8 }}>
                  Start security scan automatically after upload
                </label>
              </Form.Item>

              <Form.Item>
                <Space>
                  <Button
                    type="primary"
                    htmlType="submit"
                    icon={<UploadOutlined />}
                    loading={uploadLoading || scanLoading}
                    disabled={!uploadedFile}
                  >
                    {uploadLoading ? 'Uploading...' : scanLoading ? 'Starting Scan...' : 'Upload File'}
                  </Button>
                  
                  <Button onClick={() => {
                    setUploadedFile(null);
                    form.resetFields();
                  }}>
                    Reset
                  </Button>
                </Space>
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col xs={24} lg={8}>
          <Card title="File Format Guide">
            <Paragraph>
              <strong>.koh files</strong> contain captured HTTP traffic in JSON format:
            </Paragraph>
            
            <div style={{
              background: '#f5f5f5',
              padding: 12,
              borderRadius: 4,
              fontSize: 12,
              fontFamily: 'monospace',
              marginBottom: 16
            }}>
{`{
  "capture_id": "uuid-v4",
  "timestamp": "2025-10-14T14:25:01Z",
  "domain": "api.test.com",
  "request": {
    "method": "GET",
    "path": "/api/users?id=5",
    "headers": {...},
    "body": null
  },
  "response": {
    "status_code": 200,
    "headers": {...},
    "body_snippet": "..."
  }
}`}
            </div>

            <Paragraph>
              <strong>Supported plugins:</strong>
            </Paragraph>
            <ul>
              <li><strong>SQLMap:</strong> SQL injection testing</li>
              <li><strong>Nikto:</strong> Web server scanning</li>
              <li><strong>XSS Scanner:</strong> Cross-site scripting detection</li>
            </ul>

            <Alert
              message="Security Notice"
              description="Only upload .koh files from authorized testing. Ensure you have permission to test the captured endpoints."
              type="warning"
              showIcon
              style={{ marginTop: 16 }}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default Upload;