# 自我驱动系统 · Self-Drive

一个单用户的目标管理与行动建议应用。把长期目标拆成里程碑，再结合当前精力、时间和待办选择下一步。建议可以进一步拆成可执行的小步骤，完成后留下记录。

## 试用场景

用虚构目标「两周内完成一个读书分享」创建里程碑，切换横向和纵向时间线。回到首页，输入「只有 20 分钟，先做什么」，查看建议与下一步。没有配置模型时使用内置备用建议，结果与模型输出不同。

## 代码导览

- [目标规则](backend/app/goal_rules.py) 与 [目标数据层](backend/app/goal_repo.py) 处理目标、里程碑和进度。[Vue 组件](frontend/src/components/goals) 负责时间线和编辑。
- [建议接口](backend/app/routers/suggestions.py) 组织上下文、生成建议和恢复步骤。[提示词](backend/app/prompts.py) 与 [模型适配](backend/app/ai_service.py) 分开维护。
- [登录与会话](backend/app/auth.py) 使用单用户密码哈希和可撤销会话。[数据库迁移](backend/migrations) 按版本管理结构。

## 本地运行

推荐 Python 3.12、MySQL 8、Node.js 24。以下为 Windows PowerShell 命令。先在 MySQL 中创建独立空库 `selfdrive_demo` 和仅有该库建表、修改结构及读写权限的本地用户。不要使用生产库。

从仓库根目录进入后端，创建虚拟环境。若本机已有 Python 3.12，也可直接使用 python 。

```powershell
cd backend
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe -m unittest discover -s tests
Copy-Item .env.example .env
```

首次运行时在本地 .env 填写 MYSQL_USER、MYSQL_PASSWORD 等连接参数。运行以下命令设置登录账号和密码，检查迁移目标后再应用表结构。

```powershell
.venv/Scripts/python.exe scripts/configure_login.py
.venv/Scripts/python.exe scripts/migrate_db.py --status
.venv/Scripts/python.exe scripts/migrate_db.py --apply
.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

在另一个终端从仓库根目录启动网页端。开发服务器将 /api 转发到本机后端。

```powershell
cd frontend
npm ci
npm run test:platform
npm run build
npm run dev -- --host 127.0.0.1
```

访问终端显示的本地地址，使用刚才设置的账号登录。可通过 http://127.0.0.1:8000/api/health 查看配置状态。

## 数据与展示范围

请使用虚构内容。保持 DEEPSEEK_API_KEY 为空即可使用无密钥模式。若主动配置模型，生成建议时会向 DeepSeek 传输相关输入与上下文，本地数据库也会保存交互记录。不要提交 .env、个人记录或数据库导出。

本版保留 Vue 3、TypeScript、Vant、FastAPI、LangChain 和 MySQL 的网页应用链路。移除原生安装工程、图标、PWA 打包、私有文档、部署配置及外部数据库集成测试，替换部分时间示例，关闭默认调试。依赖由 npm 和 pip 安装，适用各自许可。

验证范围为前端类型检查与构建、平台逻辑测试和 Python 单元测试。未在此副本上连接真实 MySQL 或模型服务，也未验证移动端安装。
