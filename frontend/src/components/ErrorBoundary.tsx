import { Component, ReactNode } from 'react';
import { Alert, Button, Result } from 'antd';

interface ErrorBoundaryProps {
  children: ReactNode;
}

interface ErrorBoundaryState {
  hasError: boolean;
  message: string;
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, message: error.message };
  }

  componentDidCatch(error: Error): void {
    this.setState({ message: error.message });
  }

  handleReload = () => {
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <Result
          status="error"
          title="页面发生错误"
          subTitle="系统已拦截异常，避免页面白屏。"
          extra={
            <>
              <Alert
                type="error"
                message="错误详情"
                description={this.state.message}
                style={{ marginBottom: 16, textAlign: 'left' }}
              />
              <Button type="primary" onClick={this.handleReload}>
                重新加载页面
              </Button>
            </>
          }
        />
      );
    }

    return this.props.children;
  }
}
