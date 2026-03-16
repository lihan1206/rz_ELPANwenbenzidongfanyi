import { useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Badge,
  Button,
  Card,
  Col,
  Divider,
  Form,
  Input,
  InputNumber,
  Layout,
  List,
  Modal,
  Row,
  Select,
  Skeleton,
  Space,
  Statistic,
  Switch,
  Table,
  Tabs,
  Tag,
  Typography,
  Upload,
  message,
} from 'antd';
import {
  DeleteOutlined,
  EditOutlined,
  ExclamationCircleFilled,
  ExportOutlined,
  LogoutOutlined,
  PlusOutlined,
  UploadOutlined,
} from '@ant-design/icons';
import { z } from 'zod';

import api from '../api/client';

const { Header, Content, Footer } = Layout;
const { Title, Text } = Typography;
const { TextArea } = Input;

interface UserInfo {
  id: number;
  username: string;
  role: string;
}

interface DashboardProps {
  user: UserInfo;
  onLogout: () => void;
}

interface Language {
  id: number;
  code: string;
  name: string;
}

interface Engine {
  id: number;
  name: string;
  api_url: string | null;
  status: 'active' | 'inactive';
  engine_type: 'offline' | 'http';
}

interface ProjectSettings {
  id: number;
  project_name: string;
  source_language_id: number;
  target_language_id: number;
  translation_engine_id: number;
  auto_translate: boolean;
  auto_sync: boolean;
  timeout_seconds: number;
}

interface CacheRecord {
  id: number;
  source_text: string;
  translated_text: string;
  source_lang: string;
  target_lang: string;
  engine_name: string;
  is_manual: boolean;
  updated_at: string;
}

interface HistoryRecord {
  id: number;
  source_text: string;
  target_text: string;
  source_lang: string;
  target_lang: string;
  engine_name: string;
  status: 'success' | 'failed';
  message: string | null;
  timestamp: string;
}

const translateSchema = z.object({
  source_text: z.string().trim().min(1, '原文不能为空'),
  source_lang_code: z.string().min(2, '请选择源语言'),
  target_lang_code: z.string().min(2, '请选择目标语言'),
  engine_id: z.number().int().positive('请选择翻译引擎'),
});

const engineSchema = z.object({
  name: z.string().trim().min(2, '引擎名称至少2个字符'),
  api_url: z.string().trim().max(255, '地址过长').optional(),
  api_key: z.string().trim().max(255, '密钥过长').optional(),
  status: z.enum(['active', 'inactive']),
  engine_type: z.enum(['offline', 'http']),
});

export function Dashboard({ user, onLogout }: DashboardProps) {
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  const [languages, setLanguages] = useState<Language[]>([]);
  const [engines, setEngines] = useState<Engine[]>([]);
  const [settings, setSettings] = useState<ProjectSettings | null>(null);
  const [summary, setSummary] = useState<Record<string, number>>({});

  const [singleResult, setSingleResult] = useState<{ source: string; translated: string; fromCache: boolean } | null>(null);
  const [batchResult, setBatchResult] = useState<Array<{ source_text: string; translated_text: string; status: string; message?: string }>>([]);

  const [cacheList, setCacheList] = useState<CacheRecord[]>([]);
  const [cacheKeyword, setCacheKeyword] = useState('');
  const [historyList, setHistoryList] = useState<HistoryRecord[]>([]);
  const [historyKeyword, setHistoryKeyword] = useState('');
  const [historyStatus, setHistoryStatus] = useState<string | undefined>(undefined);

  const [extractItems, setExtractItems] = useState<string[]>([]);

  const [translateForm] = Form.useForm();
  const [batchForm] = Form.useForm();
  const [settingForm] = Form.useForm();
  const [engineForm] = Form.useForm();
  const [cacheEditForm] = Form.useForm();

  const [engineModalOpen, setEngineModalOpen] = useState(false);
  const [editingEngine, setEditingEngine] = useState<Engine | null>(null);

  const [cacheModalOpen, setCacheModalOpen] = useState(false);
  const [editingCache, setEditingCache] = useState<CacheRecord | null>(null);

  const languageOptions = useMemo(
    () => languages.map((lang) => ({ label: `${lang.name}（${lang.code}）`, value: lang.code })),
    [languages]
  );

  const engineOptions = useMemo(
    () => engines.filter((engine) => engine.status === 'active').map((engine) => ({ label: engine.name, value: engine.id })),
    [engines]
  );

  const languageIdOptions = useMemo(
    () => languages.map((lang) => ({ label: `${lang.name}（${lang.code}）`, value: lang.id })),
    [languages]
  );

  useEffect(() => {
    void bootstrap();
  }, []);

  const bootstrap = async () => {
    setLoading(true);
    try {
      const loadedLanguages = await loadLanguages();
      await Promise.all([loadEngines(), loadSettings(loadedLanguages), loadSummary(), loadCache(), loadHistory()]);
    } finally {
      setLoading(false);
    }
  };

  const loadLanguages = async () => {
    const { data } = await api.get<Language[]>('/languages');
    setLanguages(data);
    return data;
  };

  const loadEngines = async () => {
    const { data } = await api.get<Engine[]>('/engines');
    setEngines(data);
  };

  const loadSettings = async (languageSource: Language[] = languages) => {
    const { data } = await api.get<ProjectSettings>('/settings/current');
    setSettings(data);
    settingForm.setFieldsValue(data);

    const sourceLang = languageSource.find((item) => item.id === data.source_language_id)?.code || 'en';
    const targetLang = languageSource.find((item) => item.id === data.target_language_id)?.code || 'zh';

    translateForm.setFieldsValue({
      source_lang_code: sourceLang,
      target_lang_code: targetLang,
      engine_id: data.translation_engine_id,
    });

    batchForm.setFieldsValue({
      source_lang_code: sourceLang,
      target_lang_code: targetLang,
      engine_id: data.translation_engine_id,
    });
  };

  const loadSummary = async () => {
    const { data } = await api.get<Record<string, number>>('/dashboard/summary');
    setSummary(data);
  };

  const loadCache = async (keyword?: string) => {
    const { data } = await api.get<CacheRecord[]>('/cache', { params: { keyword: keyword || undefined } });
    setCacheList(data);
  };

  const loadHistory = async (keyword?: string, status?: string) => {
    const { data } = await api.get<HistoryRecord[]>('/history', {
      params: {
        keyword: keyword || undefined,
        status: status || undefined,
      },
    });
    setHistoryList(data);
  };

  const runSingleTranslate = async () => {
    const values = await translateForm.validateFields();
    const parsed = translateSchema.safeParse(values);
    if (!parsed.success) {
      message.error(parsed.error.issues[0].message);
      return;
    }

    setSubmitting(true);
    try {
      const { data } = await api.post('/translate', parsed.data);
      setSingleResult({
        source: data.source_text,
        translated: data.translated_text,
        fromCache: data.from_cache,
      });
      message.success(data.from_cache ? '翻译完成（命中缓存）' : '翻译完成并写入缓存');
      await Promise.all([loadSummary(), loadCache(cacheKeyword), loadHistory(historyKeyword, historyStatus)]);
    } finally {
      setSubmitting(false);
    }
  };

  const runBatchTranslate = async (lines?: string[]) => {
    const values = await batchForm.validateFields();
    const sourceTexts = lines || String(values.source_texts || '').split('\n').map((item: string) => item.trim()).filter(Boolean);
    if (sourceTexts.length === 0) {
      message.error('请先输入需要批量翻译的文本');
      return;
    }

    const parsedConfig = translateSchema.safeParse({
      source_text: sourceTexts[0],
      source_lang_code: values.source_lang_code,
      target_lang_code: values.target_lang_code,
      engine_id: values.engine_id,
    });
    if (!parsedConfig.success) {
      message.error(parsedConfig.error.issues[0].message);
      return;
    }

    setSubmitting(true);
    try {
      const { data } = await api.post('/translate/batch', {
        source_texts: sourceTexts,
        source_lang_code: values.source_lang_code,
        target_lang_code: values.target_lang_code,
        engine_id: values.engine_id,
      });
      setBatchResult(data.items || []);
      message.success('批量翻译任务已完成');
      await Promise.all([loadSummary(), loadCache(cacheKeyword), loadHistory(historyKeyword, historyStatus)]);
    } finally {
      setSubmitting(false);
    }
  };

  const handleExtract = async (file: File) => {
    const formData = new FormData();
    formData.append('file', file);

    setSubmitting(true);
    try {
      const { data } = await api.post<{ items: string[] }>('/eplan/extract', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setExtractItems(data.items || []);
      message.success(`提取完成，共 ${data.items?.length || 0} 条文本`);
    } finally {
      setSubmitting(false);
    }
    return false;
  };

  const openCreateEngine = () => {
    setEditingEngine(null);
    engineForm.resetFields();
    engineForm.setFieldsValue({ status: 'active', engine_type: 'offline' });
    setEngineModalOpen(true);
  };

  const openEditEngine = (record: Engine) => {
    setEditingEngine(record);
    engineForm.setFieldsValue({
      name: record.name,
      api_url: record.api_url,
      api_key: '',
      status: record.status,
      engine_type: record.engine_type,
    });
    setEngineModalOpen(true);
  };

  const saveEngine = async () => {
    const values = await engineForm.validateFields();
    const parsed = engineSchema.safeParse(values);
    if (!parsed.success) {
      message.error(parsed.error.issues[0].message);
      return;
    }

    setSubmitting(true);
    try {
      if (editingEngine) {
        await api.put(`/engines/${editingEngine.id}`, parsed.data);
        message.success('引擎已更新');
      } else {
        await api.post('/engines', parsed.data);
        message.success('引擎已创建');
      }
      setEngineModalOpen(false);
      await Promise.all([loadEngines(), loadSummary()]);
    } finally {
      setSubmitting(false);
    }
  };

  const removeEngine = (record: Engine) => {
    Modal.confirm({
      title: '确认删除翻译引擎？',
      icon: <ExclamationCircleFilled style={{ color: '#fa8c16' }} />,
      content: (
        <div className="delete-confirm-panel">
          <Text strong>{record.name}</Text>
          <br />
          <Text type="secondary">删除后将无法继续使用该引擎，请先确认未被项目配置引用。</Text>
        </div>
      ),
      okText: '确认删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        await api.delete(`/engines/${record.id}`);
        message.success('引擎删除成功');
        await Promise.all([loadEngines(), loadSummary()]);
      },
    });
  };

  const saveSettings = async () => {
    const values = await settingForm.validateFields();
    const payload = {
      ...values,
      timeout_seconds: Number(values.timeout_seconds),
    };
    setSubmitting(true);
    try {
      await api.put('/settings/current', payload);
      message.success('项目设置已保存');
      await loadSettings();
    } finally {
      setSubmitting(false);
    }
  };

  const openCacheEditor = (record: CacheRecord) => {
    setEditingCache(record);
    cacheEditForm.setFieldsValue({ translated_text: record.translated_text });
    setCacheModalOpen(true);
  };

  const saveCacheEdit = async () => {
    if (!editingCache) {
      return;
    }
    const values = await cacheEditForm.validateFields();
    await api.put(`/cache/${editingCache.id}`, values);
    message.success('译文已手动更新');
    setCacheModalOpen(false);
    await Promise.all([loadCache(cacheKeyword), loadHistory(historyKeyword, historyStatus)]);
  };

  const removeCache = (record: CacheRecord) => {
    Modal.confirm({
      title: '确认删除这条缓存记录？',
      icon: <ExclamationCircleFilled style={{ color: '#ff4d4f' }} />,
      content: (
        <div className="delete-confirm-panel">
          <Text strong>原文：</Text>
          <Text>{record.source_text}</Text>
          <Divider style={{ margin: '10px 0' }} />
          <Alert
            type="warning"
            showIcon
            message="删除后无法恢复"
            description="这会影响后续缓存命中效率，请确认是否继续。"
          />
        </div>
      ),
      okText: '确认删除',
      okType: 'danger',
      cancelText: '取消',
      onOk: async () => {
        await api.delete(`/cache/${record.id}`);
        message.success('缓存记录已删除');
        await Promise.all([loadCache(cacheKeyword), loadSummary()]);
      },
    });
  };

  const exportCache = async () => {
    const response = await api.get('/export/cache.csv', { responseType: 'blob' });
    const blob = new Blob([response.data], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'translation_cache.csv');
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    message.success('缓存导出成功');
  };

  const cacheColumns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: '原文', dataIndex: 'source_text', ellipsis: true },
    { title: '译文', dataIndex: 'translated_text', ellipsis: true },
    { title: '语言方向', render: (_: unknown, record: CacheRecord) => `${record.source_lang} -> ${record.target_lang}` },
    { title: '引擎', dataIndex: 'engine_name', width: 140 },
    {
      title: '来源',
      dataIndex: 'is_manual',
      width: 110,
      render: (value: boolean) => (value ? <Tag color="orange">手动修订</Tag> : <Tag color="blue">自动翻译</Tag>),
    },
    {
      title: '操作',
      width: 130,
      render: (_: unknown, record: CacheRecord) => (
        <Space>
          <Button icon={<EditOutlined />} size="small" onClick={() => openCacheEditor(record)}>
            编辑
          </Button>
          <Button danger icon={<DeleteOutlined />} size="small" onClick={() => removeCache(record)}>
            删除
          </Button>
        </Space>
      ),
    },
  ];

  const historyColumns = [
    { title: '时间', dataIndex: 'timestamp', width: 170 },
    { title: '原文', dataIndex: 'source_text', ellipsis: true },
    { title: '译文', dataIndex: 'target_text', ellipsis: true },
    { title: '引擎', dataIndex: 'engine_name', width: 130 },
    {
      title: '状态',
      dataIndex: 'status',
      width: 100,
      render: (value: string) => (value === 'success' ? <Badge status="success" text="成功" /> : <Badge status="error" text="失败" />),
    },
    { title: '说明', dataIndex: 'message', width: 180, ellipsis: true },
  ];

  const engineColumns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: '名称', dataIndex: 'name' },
    {
      title: '类型',
      dataIndex: 'engine_type',
      width: 120,
      render: (value: string) => (value === 'offline' ? '离线词典' : 'HTTP接口'),
    },
    {
      title: '状态',
      dataIndex: 'status',
      width: 100,
      render: (value: string) => (value === 'active' ? <Tag color="green">可用</Tag> : <Tag>停用</Tag>),
    },
    {
      title: '操作',
      width: 160,
      render: (_: unknown, record: Engine) => (
        <Space>
          <Button size="small" icon={<EditOutlined />} onClick={() => openEditEngine(record)}>
            编辑
          </Button>
          <Button size="small" danger icon={<DeleteOutlined />} onClick={() => removeEngine(record)}>
            删除
          </Button>
        </Space>
      ),
    },
  ];

  if (loading) {
    return (
      <main className="dashboard-main">
        <section className="container">
          <Card>
            <Skeleton active paragraph={{ rows: 8 }} />
          </Card>
        </section>
      </main>
    );
  }

  return (
    <Layout className="dashboard-layout">
      <header>
        <Header className="dashboard-header">
          <div>
            <Title level={4} style={{ color: '#fff', margin: 0 }}>
              EPLAN 文本自动翻译系统
            </Title>
            <Text style={{ color: 'rgba(255,255,255,0.8)' }}>当前用户：{user.username}</Text>
          </div>
          <Button icon={<LogoutOutlined />} onClick={onLogout}>
            退出登录
          </Button>
        </Header>
      </header>

      <Content className="dashboard-content">
        <main className="container">
          <section>
            <Row gutter={[16, 16]}>
              <Col xs={24} md={6}>
                <Card>
                  <Statistic title="缓存总量" value={summary['缓存总量'] || 0} />
                </Card>
              </Col>
              <Col xs={24} md={6}>
                <Card>
                  <Statistic title="历史总量" value={summary['历史总量'] || 0} />
                </Card>
              </Col>
              <Col xs={24} md={6}>
                <Card>
                  <Statistic title="翻译成功率" value={summary['成功率'] || 0} suffix="%" precision={2} />
                </Card>
              </Col>
              <Col xs={24} md={6}>
                <Card>
                  <Statistic title="可用引擎" value={summary['可用引擎'] || 0} />
                </Card>
              </Col>
            </Row>
          </section>

          <section style={{ marginTop: 16 }}>
            <Card className="panel-card" bordered={false}>
              <Tabs
                items={[
                  {
                    key: 'translate',
                    label: '翻译中心',
                    children: (
                      <Row gutter={[16, 16]}>
                        <Col xs={24} lg={12}>
                          <Card title="单条翻译" size="small">
                            <Form form={translateForm} layout="vertical">
                              <Form.Item name="source_text" label="原文" rules={[{ required: true, message: '请输入原文' }]}>
                                <TextArea rows={4} placeholder="例如：Motor" />
                              </Form.Item>
                              <Row gutter={12}>
                                <Col span={8}>
                                  <Form.Item name="source_lang_code" label="源语言" rules={[{ required: true, message: '请选择源语言' }]}>
                                    <Select options={languageOptions} />
                                  </Form.Item>
                                </Col>
                                <Col span={8}>
                                  <Form.Item name="target_lang_code" label="目标语言" rules={[{ required: true, message: '请选择目标语言' }]}>
                                    <Select options={languageOptions} />
                                  </Form.Item>
                                </Col>
                                <Col span={8}>
                                  <Form.Item name="engine_id" label="翻译引擎" rules={[{ required: true, message: '请选择翻译引擎' }]}>
                                    <Select options={engineOptions} />
                                  </Form.Item>
                                </Col>
                              </Row>
                              <Button type="primary" loading={submitting} onClick={runSingleTranslate}>
                                执行翻译
                              </Button>
                            </Form>

                            {singleResult && (
                              <Alert
                                style={{ marginTop: 16 }}
                                type={singleResult.fromCache ? 'info' : 'success'}
                                showIcon
                                message={singleResult.fromCache ? '命中缓存' : '翻译完成'}
                                description={
                                  <>
                                    <div>原文：{singleResult.source}</div>
                                    <div>译文：{singleResult.translated}</div>
                                  </>
                                }
                              />
                            )}
                          </Card>
                        </Col>

                        <Col xs={24} lg={12}>
                          <Card title="批量翻译" size="small">
                            <Form form={batchForm} layout="vertical">
                              <Form.Item
                                name="source_texts"
                                label="原文列表（每行一条）"
                                rules={[{ required: true, message: '请至少输入一条文本' }]}
                              >
                                <TextArea rows={8} placeholder={'Motor\nSwitch\nTerminal'} />
                              </Form.Item>
                              <Row gutter={12}>
                                <Col span={8}>
                                  <Form.Item name="source_lang_code" label="源语言" rules={[{ required: true, message: '请选择源语言' }]}>
                                    <Select options={languageOptions} />
                                  </Form.Item>
                                </Col>
                                <Col span={8}>
                                  <Form.Item name="target_lang_code" label="目标语言" rules={[{ required: true, message: '请选择目标语言' }]}>
                                    <Select options={languageOptions} />
                                  </Form.Item>
                                </Col>
                                <Col span={8}>
                                  <Form.Item name="engine_id" label="翻译引擎" rules={[{ required: true, message: '请选择翻译引擎' }]}>
                                    <Select options={engineOptions} />
                                  </Form.Item>
                                </Col>
                              </Row>
                              <Button type="primary" loading={submitting} onClick={() => runBatchTranslate()}>
                                批量翻译
                              </Button>
                            </Form>
                          </Card>
                        </Col>

                        <Col span={24}>
                          <Card title="批量翻译结果" size="small">
                            <Table
                              size="small"
                              rowKey="source_text"
                              dataSource={batchResult}
                              pagination={{ pageSize: 6 }}
                              columns={[
                                { title: '原文', dataIndex: 'source_text' },
                                { title: '译文', dataIndex: 'translated_text' },
                                {
                                  title: '状态',
                                  dataIndex: 'status',
                                  width: 100,
                                  render: (value: string) =>
                                    value === 'success' ? <Tag color="green">成功</Tag> : <Tag color="red">失败</Tag>,
                                },
                                { title: '说明', dataIndex: 'message', width: 220 },
                              ]}
                            />
                          </Card>
                        </Col>
                      </Row>
                    ),
                  },
                  {
                    key: 'extract',
                    label: 'EPLAN提取',
                    children: (
                      <Row gutter={[16, 16]}>
                        <Col xs={24} lg={12}>
                          <Card title="提取 EPLAN 文本" size="small">
                            <Upload beforeUpload={handleExtract} showUploadList={false} accept=".epl,.txt">
                              <Button icon={<UploadOutlined />} loading={submitting}>
                                上传文件并提取文本
                              </Button>
                            </Upload>
                            <Divider />
                            <List
                              size="small"
                              bordered
                              dataSource={extractItems}
                              locale={{ emptyText: '暂无提取结果' }}
                              renderItem={(item) => <List.Item>{item}</List.Item>}
                              style={{ maxHeight: 300, overflowY: 'auto' }}
                            />
                          </Card>
                        </Col>
                        <Col xs={24} lg={12}>
                          <Card title="提取结果批量翻译" size="small">
                            <Alert
                              type="info"
                              showIcon
                              message="你可以将左侧提取结果直接提交到批量翻译"
                              style={{ marginBottom: 12 }}
                            />
                            <Button
                              type="primary"
                              loading={submitting}
                              disabled={extractItems.length === 0}
                              onClick={() => runBatchTranslate(extractItems)}
                            >
                              翻译提取结果
                            </Button>
                          </Card>
                        </Col>
                      </Row>
                    ),
                  },
                  {
                    key: 'cache',
                    label: '翻译缓存',
                    children: (
                      <Card size="small" title="缓存管理">
                        <Space style={{ marginBottom: 12 }}>
                          <Input
                            placeholder="输入关键词检索缓存"
                            value={cacheKeyword}
                            onChange={(event) => setCacheKeyword(event.target.value)}
                            style={{ width: 260 }}
                          />
                          <Button onClick={() => loadCache(cacheKeyword)}>查询</Button>
                          <Button icon={<ExportOutlined />} onClick={exportCache}>
                            导出CSV
                          </Button>
                        </Space>
                        <Table rowKey="id" dataSource={cacheList} columns={cacheColumns} scroll={{ x: 1100 }} />
                      </Card>
                    ),
                  },
                  {
                    key: 'history',
                    label: '翻译历史',
                    children: (
                      <Card size="small" title="历史记录">
                        <Space style={{ marginBottom: 12 }}>
                          <Input
                            placeholder="关键词"
                            value={historyKeyword}
                            onChange={(event) => setHistoryKeyword(event.target.value)}
                            style={{ width: 220 }}
                          />
                          <Select
                            allowClear
                            placeholder="状态筛选"
                            value={historyStatus}
                            style={{ width: 140 }}
                            options={[
                              { label: '成功', value: 'success' },
                              { label: '失败', value: 'failed' },
                            ]}
                            onChange={(value) => setHistoryStatus(value)}
                          />
                          <Button onClick={() => loadHistory(historyKeyword, historyStatus)}>查询</Button>
                        </Space>
                        <Table rowKey="id" dataSource={historyList} columns={historyColumns} scroll={{ x: 1100 }} />
                      </Card>
                    ),
                  },
                  {
                    key: 'settings',
                    label: '引擎与项目设置',
                    children: (
                      <Row gutter={[16, 16]}>
                        <Col xs={24} xl={14}>
                          <Card
                            size="small"
                            title="翻译引擎管理"
                            extra={
                              <Button type="primary" icon={<PlusOutlined />} onClick={openCreateEngine}>
                                新建引擎
                              </Button>
                            }
                          >
                            <Table rowKey="id" dataSource={engines} columns={engineColumns} pagination={false} />
                          </Card>
                        </Col>
                        <Col xs={24} xl={10}>
                          <Card size="small" title="项目配置">
                            <Form form={settingForm} layout="vertical" onFinish={saveSettings}>
                              <Form.Item name="project_name" label="项目名称" rules={[{ required: true, message: '请输入项目名称' }]}>
                                <Input placeholder="请输入项目名称" />
                              </Form.Item>
                              <Form.Item name="source_language_id" label="默认源语言" rules={[{ required: true, message: '请选择默认源语言' }]}>
                                <Select options={languageIdOptions} />
                              </Form.Item>
                              <Form.Item name="target_language_id" label="默认目标语言" rules={[{ required: true, message: '请选择默认目标语言' }]}>
                                <Select options={languageIdOptions} />
                              </Form.Item>
                              <Form.Item name="translation_engine_id" label="默认翻译引擎" rules={[{ required: true, message: '请选择默认翻译引擎' }]}>
                                <Select options={engines.map((item) => ({ label: item.name, value: item.id }))} />
                              </Form.Item>
                              <Form.Item name="timeout_seconds" label="接口超时（秒）" rules={[{ required: true, message: '请输入超时秒数' }]}>
                                <InputNumber min={3} max={120} style={{ width: '100%' }} />
                              </Form.Item>
                              <Form.Item name="auto_translate" label="自动翻译" valuePropName="checked">
                                <Switch checkedChildren="开启" unCheckedChildren="关闭" />
                              </Form.Item>
                              <Form.Item name="auto_sync" label="自动同步" valuePropName="checked">
                                <Switch checkedChildren="开启" unCheckedChildren="关闭" />
                              </Form.Item>
                              <Button type="primary" htmlType="submit" loading={submitting}>
                                保存配置
                              </Button>
                            </Form>
                          </Card>
                        </Col>
                      </Row>
                    ),
                  },
                ]}
              />
            </Card>
          </section>
        </main>
      </Content>

      <footer>
        <Footer style={{ textAlign: 'center' }}>EPLAN 文本自动翻译系统 · 全流程数据库驱动 · 无 Mock 数据</Footer>
      </footer>

      <Modal
        title={editingEngine ? '编辑翻译引擎' : '新建翻译引擎'}
        open={engineModalOpen}
        onCancel={() => setEngineModalOpen(false)}
        onOk={saveEngine}
        confirmLoading={submitting}
        okText="保存"
        cancelText="取消"
      >
        <Form form={engineForm} layout="vertical">
          <Form.Item name="name" label="引擎名称" rules={[{ required: true, message: '请输入引擎名称' }]}>
            <Input placeholder="例如：离线词典引擎" />
          </Form.Item>
          <Form.Item name="engine_type" label="引擎类型" rules={[{ required: true, message: '请选择引擎类型' }]}>
            <Select
              options={[
                { label: '离线词典', value: 'offline' },
                { label: 'HTTP接口', value: 'http' },
              ]}
            />
          </Form.Item>
          <Form.Item name="api_url" label="接口地址">
            <Input placeholder="HTTP接口类型可填写，例如 https://api.example.com/translate" />
          </Form.Item>
          <Form.Item name="api_key" label="接口密钥">
            <Input.Password placeholder="可选" />
          </Form.Item>
          <Form.Item name="status" label="状态" rules={[{ required: true, message: '请选择状态' }]}>
            <Select
              options={[
                { label: '可用', value: 'active' },
                { label: '停用', value: 'inactive' },
              ]}
            />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="手动编辑译文"
        open={cacheModalOpen}
        onCancel={() => setCacheModalOpen(false)}
        onOk={saveCacheEdit}
        okText="保存"
        cancelText="取消"
      >
        <Form form={cacheEditForm} layout="vertical">
          <Form.Item label="原文">
            <Input value={editingCache?.source_text} disabled />
          </Form.Item>
          <Form.Item name="translated_text" label="译文" rules={[{ required: true, message: '请输入译文' }]}>
            <TextArea rows={4} placeholder="请输入修订后的译文" />
          </Form.Item>
        </Form>
      </Modal>
    </Layout>
  );
}
