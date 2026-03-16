import { useState } from 'react';
import { message } from 'antd';

import api from './api/client';
import { LoginPage } from './pages/LoginPage';
import { Dashboard } from './pages/Dashboard';

interface CurrentUser {
  id: number;
  username: string;
  role: string;
}

function App() {
  const [token, setToken] = useState<string>(localStorage.getItem('token') || '');
  const [user, setUser] = useState<CurrentUser | null>(() => {
    const raw = localStorage.getItem('user');
    return raw ? (JSON.parse(raw) as CurrentUser) : null;
  });
  const [loading, setLoading] = useState(false);

  const handleLogin = async (values: { username: string; password: string }) => {
    setLoading(true);
    try {
      const { data } = await api.post('/auth/login', values);
      localStorage.setItem('token', data.access_token);
      localStorage.setItem('user', JSON.stringify(data.user));
      setToken(data.access_token);
      setUser(data.user);
      message.success('登录成功');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    setToken('');
    setUser(null);
    message.success('已退出登录');
  };

  if (!token || !user) {
    return <LoginPage loading={loading} onSubmit={handleLogin} />;
  }

  return <Dashboard user={user} onLogout={handleLogout} />;
}

export default App;
