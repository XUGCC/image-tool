# Image Tool

本地批量生图工具，基于 `Vue 3 + Vite + Element Plus + FastAPI + SQLite + ComfyUI` 构建，面向需要批量整理提示词、预览生成参数、串行提交工作流并管理结果的桌面使用场景。

## 项目定位

这个项目将“批量文本解析 -> Prompt 预览 -> 创建任务 -> 历史管理 -> 结果下载”串成了一条完整流程，适合在本地搭配 ComfyUI 使用，减少手动重复提交工作流的成本。

## 功能特性

- 批量解析原始文本，生成结构化任务列表
- 提交前预览 Prompt、文件名和约束拼接结果
- 支持统一设置宽高、比例、步数、输出格式和 Seed 策略
- 后端串行调度 ComfyUI 工作流，降低批量任务混乱度
- 使用 SQLite 持久化 Job、Item、图片元数据
- 提供历史任务浏览、重跑、取消、删除和下载能力
- 设置页可保存 `config.json`，并检测 ComfyUI 连通性
- 提供 Windows 一键启动脚本，适合日常直接双击使用

## 技术栈

- Frontend: Vue 3, Vite, TypeScript, Element Plus, Pinia, Vue Router
- Backend: FastAPI, Uvicorn, HTTPX
- Storage: SQLite
- Image workflow: ComfyUI

## 目录结构

```text
.
├─ frontend/                 # Vue 3 前端
├─ backend/                  # FastAPI 后端、服务层、测试
├─ ico/                      # 桌面启动图标
├─ config.json               # 系统配置
├─ image_z_image_turbo.json  # ComfyUI 工作流
├─ launch-app.ps1            # Windows 启动器
├─ launch-app.vbs            # 隐藏控制台启动入口
├─ start-app.bat             # 运行已构建版本
└─ start-dev.bat             # 开发模式启动
```

## 核心页面

- 批量生成页：录入原始文本、解析任务、预览 Prompt、提交生成
- 历史任务页：查看任务状态、轮询进度、重跑和打包下载
- 系统设置页：维护 ComfyUI 地址、工作流路径、输出目录和默认参数

## 运行前提

- Windows 环境
- Python 3.11+
- Node.js 16.14+ 与 npm 8+
- 已安装并可访问的 ComfyUI
- `config.json` 中的 `comfyui_base_url` 指向实际运行地址

## 快速开始

### 1. 安装后端依赖

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. 安装前端依赖

```powershell
cd frontend
npm install
```

### 3. 启动开发环境

```powershell
start-dev.bat
```

默认会启动：

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8010`

## 构建与运行

### 构建前端

```powershell
cd frontend
npm run build
```

### 启动应用

```powershell
start-app.bat
```

或者直接双击：

- `launch-app.vbs`：后台启动，不弹 PowerShell 窗口

启动器行为：

- 自动检查 `config.json` 中的 ComfyUI 地址
- 当 ComfyUI 未就绪时尝试自动启动
- 启动本地后端服务
- 以独立应用窗口形式打开页面
- 关闭独立窗口后，自动关闭本次启动的后端进程

## 配置说明

根目录 `config.json` 主要包含以下内容：

- `comfyui_base_url`：ComfyUI HTTP 地址
- `workflow_path`：工作流 JSON 路径
- `output_dir`：图片输出目录
- `temp_dir`：临时文件目录
- `job_store`：SQLite 数据库路径
- `node_mapping`：工作流关键节点映射
- `defaults`：默认生成参数

当前默认工作流文件为 `image_z_image_turbo.json`。

## 测试

### 后端测试

```powershell
python -m pytest backend/tests
```

### 前端测试

```powershell
cd frontend
npm run test
```

## 已实现能力

- 单进程、单 worker 串行生成
- 任务级进度追踪与历史记录
- 单图下载与整批 ZIP 下载
- ComfyUI 连通性检查与配置持久化

## 当前限制

- 暂不支持并发生成
- 暂不支持 WebSocket 实时推送
- 暂不支持断点续跑
- 默认工作流依赖固定节点映射，需要与 `config.json` 对齐

## 适用场景

- 本地批量生图
- 提示词批处理与校对
- 面向固定工作流的轻量桌面操作台
- 需要保留任务历史和结果归档的生成流程
