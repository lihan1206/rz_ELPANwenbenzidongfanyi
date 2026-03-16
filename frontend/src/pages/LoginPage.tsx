import { Button, Card, Form, Input, Typography } from 'antd';

const { Title, Paragraph } = Typography;

interface LoginPageProps {
  loading: boolean;
  onSubmit: (values: { username: string; password: string }) => Promise<void>;
}

export function LoginPage({ loading, onSubmit }: LoginPageProps) {
  return (
    <main className="login-main">
      <section>
        <Card className="login-card" bordered={false}>
          <Title level={3} style={{ marginBottom: 8 }}>
            EPLAN 文本自动翻译系统
          </Title>
          <Paragraph type="secondary" style={{ marginBottom: 24 }}>
            支持 EPLAN 文本提取、自动翻译、缓存复用和历史追踪。
          </Paragraph>
          <Form layout="vertical" onFinish={onSubmit} initialValues={{ username: 'admin', password: '123456' }}>
            <Form.Item label="用户名" name="username" rules={[{ required: true, message: '请输入用户名' }]}>
              <Input placeholder="请输入用户名" size="large" />
            </Form.Item>
            <Form.Item label="密码" name="password" rules={[{ required: true, message: '请输入密码' }]}>
              <Input.Password placeholder="请输入密码" size="large" />
            </Form.Item>
            <Form.Item style={{ marginBottom: 0 }}>
              <Button type="primary" htmlType="submit" block size="large" loading={loading}>
                登录系统
              </Button>
            </Form.Item>
          </Form>
        </Card>
      </section>
    </main>
  );
}
