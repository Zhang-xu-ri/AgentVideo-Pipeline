# AgentVideo Pipeline

AgentVideo Pipeline 是一个 Windows 优先的视频生产流水线。它面向两类使用者：普通用户可以用网页拖入素材、一步步生成视频；开发者和 Agent 可以通过 API 编排项目创建、素材导入、时间线生成、字幕、渲染和批量导出。

## 能做什么

- 拖入多个视频、音频或图片素材，只处理你选中的文件。
- 根据脚本文案生成结构化时间线和字幕。
- 导出竖屏、横屏、方形等多平台视频版本。
- 删除口癖、调整字幕、重排片段、检测静音片段。
- 保存素材清单、时间线、字幕稿、版本快照和操作记录。
- 提供 FastAPI 接口，方便 Codex、OpenClaw 或业务系统自动调用。

## 一键启动

下载项目后，在项目最外层双击：

```text
start_agent_video.bat
```

启动脚本会自动检查：

- Python 后端依赖
- Node 前端依赖
- FFmpeg / ffprobe

如果缺少 Python 包或前端包，脚本会尝试自动安装。FFmpeg 可以通过下面这个脚本安装：

```text
install_ffmpeg.bat
```

停止服务：

```text
stop_agent_video.bat
```

启动成功后打开：

```text
http://127.0.0.1:5173
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

## 普通用户怎么用

1. 双击 `start_agent_video.bat`。
2. 打开网页后阅读产品说明。
3. 创建项目。
4. 拖入要处理的视频、音频或图片。
5. 按顶部主按钮继续：上传素材、生成时间线、生成字幕稿、渲染视频。
6. 在页面右侧查看最终 MP4 和生成文件位置。
7. 需要多个平台版本时，使用模板和批量导出。

页面顶部会提示当前步骤、下一步要做什么、文件生成在哪里。底部日志只作为辅助排查。

## Agent 和系统怎么用

这个项目不是只能靠网页点击。后端提供 API，可以被 Agent 或业务系统编排：

- 创建项目
- 上传素材
- 扫描素材
- 生成时间线
- 生成字幕稿
- 修改字幕和片段顺序
- 应用导出模板
- 批量导出多个比例
- 查询任务状态
- 读取输出文件

典型 Agent 指令可以是：

```text
拿这批素材，生成一条 AI 视频自动化科普短视频，同时导出抖音竖屏、B 站横屏、小红书方形三个版本。
```

Agent 可以读取接口文档：

```text
http://127.0.0.1:8000/docs
```

能力描述接口：

```text
http://127.0.0.1:8000/api/agent/capabilities
```

## 项目结构

```text
.
├─ start_agent_video.bat        一键启动
├─ stop_agent_video.bat         一键停止
├─ install_ffmpeg.bat           下载本地 FFmpeg
├─ agent-video/
│  ├─ backend/                  FastAPI 后端
│  ├─ frontend/                 Vue 前端
│  ├─ docs/                     API 和阶段文档
│  └─ scripts/                  测试脚本
└─ tools/                       本地工具目录，默认不提交到 Git
```

## 技术栈

- Backend: FastAPI, Pydantic, Uvicorn
- Frontend: Vue, Vite
- Video: FFmpeg / ffprobe
- Optional ASR: faster-whisper

## 重要说明

- `node_modules`、`tools/ffmpeg`、运行项目、日志、构建产物不会提交到仓库。
- 首次运行可能需要联网安装依赖或下载 FFmpeg。
- ASR 是可选功能，缺少 ASR 不影响普通剪辑和 MP4 导出。
- Windows 是当前主要支持平台。

## 开发者运行

后端：

```powershell
cd agent-video\backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

前端：

```powershell
cd agent-video\frontend
npm install
npm run dev
```

测试：

```powershell
cd agent-video
python scripts\smoke.py
python scripts\test_core.py
```

## 当前定位

给普通用户，它是一个可视化视频生产工具。

给 Agent 和开发者，它是一个开放、可编排、可批量、可接入其它系统的视频生产底座。
