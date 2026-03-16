# EPLAN 文本自动翻译系统

## 🛠 技术栈
- Frontend: React + TypeScript + Ant Design + Vite
- Backend: FastAPI + SQLAlchemy + JWT
- Database: MySQL 8.0

## 🚀 启动指南 (How to Run)
1. 确保 Docker Desktop 已启动。
2. 在根目录执行：`docker compose up --build`
3. 等待容器启动完成。

## 🔗 服务地址 (Services)
- Frontend: http://localhost:13207
- Backend Swagger: http://localhost:18207/docs
- Database: localhost:23306 (user: root / pass: root)

## 🧪 测试账号
- Admin: admin / 123456

## ✨ 功能清单
- EPLAN 文本提取：支持上传 `.epl`/`.txt` 并自动抽取待翻译文本。
- 单条与批量翻译：支持离线词典引擎和可配置 HTTP 翻译引擎。
- 翻译缓存：真实数据库缓存命中，避免重复调用。
- 手动修订：可直接编辑缓存译文并标记为手动修订。
- 翻译历史：按关键词与状态查询翻译日志。
- 导出能力：缓存数据可导出 CSV。
- 项目设置：默认语言、引擎、自动翻译和超时参数可配置。
- 审计日志：关键操作（登录、翻译、配置变更、删除）均记录到数据库。

## 🐳 Docker 镜像源配置 (Docker Registry Configuration)
- 前端 `Dockerfile` 已配置 npm 淘宝源：`https://registry.npmmirror.com`
- 使用官方镜像：`mysql:8.0`、`python:3.11-slim`、`node:20-alpine`、`nginx:alpine`
