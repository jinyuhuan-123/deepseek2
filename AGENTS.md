# 学生 DeepSeek 聊天平台 · 开发计划（Implementation Plan）

> **For agentic workers:** 实施时须使用 `superpowers:executing-plans` 按步骤执行；仅在用户选用子代理方式时使用 `superpowers:subagent-driven-development`。用 `- [ ]` 跟踪任务。任何执行方式都不得越过用户确认点。

**目标：** 交付学生可以独立登录、管理学习记录、切换模型并获得流式回答的聊天应用。

**架构：** 单仓库、同源部署。前端按账号和会话隔离显示状态；后端统一鉴权，处理模型与检索，并以短事务保存问答和生成状态。

**技术栈：** React + TypeScript、FastAPI + Python、MySQL。具体版本和配套依赖在引入前核实，计划不等于安装许可。

**规格：** [CLAUDE.md](CLAUDE.md) 第 1–4 节。只维护这两份文档；界面参照 [离线原型](prototype.html)，其模拟登录、预置答案和输入上限不作为产品协议。

**当前：第 08、09 步合并推进，用户已授权工程提交、推送和 PR 集成到 `dev`。** 第 10 步未开始。第 04 步的离线原型与正式 React 启动页不同。

- 08a–c：核对工作区、提交身份、忽略范围，创建空基线并从 `dev` 新建 `feature/001-project-init`。本项目只允许 `main`、`dev` 与 `feature/*`，详见第 3 节。
- 09：安装并记录依赖，`bash scripts/check.sh 09-local` 通过：Git 策略、前端 2 项测试与构建、后端规范和 7 项非 MySQL 实例测试通过。后端测试客户端有 1 条弃用警告。Edge 验证了后端未启动时的提示及启动后的连接与重试；直连和代理健康检查均返回 200。初始编写阶段未取得先失败再通过的完整测试记录。
- 尚未执行真实 MySQL 升级、回退、再升级及字符往返测试，需另行授权专用空测试库；未连接模型、配置远程或启用 CI。

## 全局约束（Global Constraints）

- `/api/v1`，UTF-8 JSON；ID 对外为十进制字符串，时间为 UTC ISO 8601；私有响应禁止缓存。写请求校验同源 `Origin` 与 `X-Student-Client: web`，身份只从有效的服务端会话得出。
- 用户名 2–32 字，密码 8–128 字，标题 1–50 字，提问最多 8,000 字并保留缩进。列表默认 20、范围 1–50。只用合成数据和隔离测试库，凭据、学生对话不进入日志、提交或报告。
- `flash`、`v4_pro` 是内部键。两个开关均显式传递。真实外部请求、费用、数据库变更和发布须获相应授权；不支持的能力禁用并说明，不伪造或静默替换。模拟与真实联调分开验收。
- 每会话最多一个生成任务，按请求标识查重。SSE 空闲每 15 秒保活，状态查询从 2 秒退避至最多 10 秒，断流禁止自动重发生成请求。所有受保护资源按归属查询，越权与不存在统一 `404 NOT_FOUND`。

## 重点复查（Review Focus）

1. **R1 · 换号后的迟到响应（10、14）：** 旧账号的请求即使最后才返回，也不能恢复旧身份、草稿或正文。
2. **R2 · 中文输入法回车（11）：** 确认候选词不发送，换行保留缩进，一次真实发送只触发一次。
3. **R3 · 同时刻分页（12）：** 多条记录活动时间相同，按 ID 破除并列；切换搜索词不得复用旧游标。
4. **R4 · 首帧之前停止（14）：** 停止请求先于占位记录到达时，仍能停止正确的一次生成，不误停下一轮。
5. **R5 · 分块跨越公式、代码或链接（15）：** 任意切分后最终显示与一次性渲染一致，未闭合内容也不能执行 HTML。

## 1. Agent 必须遵守的执行规则

适用于整个项目和所有受委派的 Agent。每次开始或恢复任务时阅读两份文档，核对用户最近一次授权。不得通过委派、切换工具或自行放宽规则绕过限制。

1. **开工前：** 用中文说明当前步骤、范围和验收条件。核对项目根目录、分支来源、暂存与未暂存改动、未跟踪文件。遇到错误分支、分离头指针、用户改动冲突或权限不明时，停止相关操作并询问。不得覆盖、丢弃或混入他人的工作。
2. **执行中：** 只做当前获批步骤，不擅自变更技术栈、需求、数据收集范围或开发规则。业务变更先写相应测试，再实现、检查和复查差异。不删除测试或削弱断言来获得通过。
3. **交付时：** 按规格设计中的验收标准验证，更新本表进度，不为更新记录越权修改受保护分支。报告步骤与分支、文件变更、检查结果、失败摘要、未运行原因、验收方法、遗留问题和实际 Git 操作。未运行的检查不得写成通过。
4. **每一步都要询问用户并停止等待。** “继续”仅批准上一轮明确提出的一个下一步，不是 Git、数据库或发布操作的通用授权。用户要求修改时留在原步骤，重新验证后再询问。只有用户明确确认，才能把“待验收”改为“已确认”。进度记录本身不构成授权。

## 2. 步骤、进度与预定分支

| 步骤 | 交付目标 | 预定分支 | 状态 |
| --- | --- | --- | --- |
| 01 | 学生使用场景和核心需求 | — | 已确认 |
| 02 | 核心技术栈、Git Flow 和 Agent 约束 | — | 已确认 |
| 03 | 规格设计、开发计划两份文档 | — | 已确认 |
| 04 | 登录、注册、聊天与会话操作 UI 原型 | — | 已确认 |
| 05 | 补充架构和数据库设计 | — | 已确认 |
| 06 | 补充 API、鉴权、SSE 协议及异常处理 | — | 已确认 |
| 07 | 细化本计划的任务范围和验收标准 | — | 已确认 |
| 08 | 初始化仓库与工程规范 | `feature/001-project-init` | 空基线已建，已关联远程 |
| 09 | React、FastAPI、MySQL 工程初始化 | `feature/001-project-init` | 本地检查通过；专用 MySQL 库待验 |
| 10 | 注册、登录与身份认证 | `feature/002-auth` | 未开始 |
| 11 | 聊天页布局 | `feature/003-chat-layout` | 未开始 |
| 12 | 会话管理 | `feature/004-conversation` | 未开始 |
| 13 | 消息管理与历史记录 | `feature/005-chat-message` | 未开始 |
| 14 | DeepSeek SSE 流式对话 | `feature/006-deepseek-sse` | 未开始 |
| 15 | Markdown 流式渲染 | `feature/007-markdown` | 未开始 |
| 16 | Flash 与 V4 Pro 手动切换 | `feature/008-model-switch` | 未开始 |
| 17 | 深度思考 | `feature/009-deep-thinking` | 未开始 |
| 18 | 联网搜索与来源展示 | `feature/010-web-search` | 未开始 |
| 19 | 移动端适配与交互优化 | `feature/011-responsive` | 未开始 |
| 20 | 综合测试与安全检查 | `feature/012-acceptance` | 未开始 |
| 21 | 部署、使用说明与版本发布 | `feature/013-deployment` | 未开始 |

## 3. Git Flow 与权限

只允许三类分支。`origin` 指向 `jinyuhuan-123/deepseek2`。本地检查不能代替远程保护，不得假定其他克隆已启用钩子。

### 分支规则

| 分支 | 用途 | 约束 |
| --- | --- | --- |
| `main` | 只读保留 | 禁止修改、提交、推送、合入、移动或删除，包括初始化、修复和发布。 |
| `dev` | 开发集成 | 禁止直接开发、提交或推送代码；只接收已授权、已验收的 `feature/*` PR。 |
| `feature/*` | 全部任务 | 每项任务从最新 `dev` 新建独立分支，只在其上修改、测试和提交，唯一合并目标是 `dev`。适用于代码、文档、配置、修复和发布准备。 |

- **首次建库：** 本地 `dev` 已创建唯一空基线 `edcbadf`；初次仅允许用此空提交创建远程 `dev`。本地 `main` 保留原空提交，禁止推送。首次工程代码也必须走功能分支和 PR。
- **执行前检查：** 经授权同步并校验 `dev` 与 `origin/dev` 一致。从 `dev` 建立任务分支，核对起点；发现分叉、缺少前置合并、错误分支或未归属改动时停止。不得在长期分支上先写文件再转移。
- **日常权限：** 可做本地只读检查。创建或切换分支、提交、推送、创建 PR、合并、删除分支、打标签、发布和部署均须明确授权具体操作及目标，授权不互相包含。未获授权只报告，不执行。
- **禁止操作：** 不得强推、跳过检查或关闭保护。重写历史、丢弃改动或破坏性数据库操作须先说明影响、备份与恢复方案并取得专项授权。共享变更优先以纠正提交和 PR 回退。

### 提交与评审

1. 任务分支使用 `feature/<三位以上唯一编号>-<小写短横线主题>`，编号与计划步骤分开。只在获准的提交范围内逐文件或逐块暂存，复查差异，不混入个人配置、密钥、学生数据、依赖目录或构建产物。
2. 一次提交一个目的，格式为 `<type>(<scope>): <中文描述>`，按要求附署名。类型：`feat`、`fix`、`docs`、`style`、`refactor`、`perf`、`test`、`chore`、`build`、`ci`、`revert`。示例：`feat(auth): 添加学生注册与登录校验`。
3. 通过 PR 合并，说明任务、来源与目标、变更范围、接口与数据影响、隐私、检查结果、未验证项、人工验收与回退方案。无远程时不得擅自改用本地合并。缺少用户验收、必要检查失败、冲突或审批不足时停止；评审后有改动须重验。
4. 合并后核对远程 `dev` 和 PR 对应的代码；保留功能分支，清理需另获授权。钩子、CI 和远程保护须经实际配置与验证后才能报告生效。

## 4. 实施地图与逐步验收

### 文件分工

下文路径前缀：`B/` = `backend/app/`，`T/` = `backend/tests/`，`F/` = `frontend/src/`，`E/` = `tests/e2e/`。花括号表示逐项展开。首次出现的文件为新建，后续引用为修改或复用；现有原型只读。除明确列出的文件外，后端新增路由统一接入 `B/main.py`，前端页面接入 `F/App.tsx`，类型变更同步 `F/api/types.ts`，新增测试组接入 `scripts/check.sh`。

| 责任 | 对应位置 | 交接约定 |
| --- | --- | --- |
| 工程、配置与数据结构 | `backend/pyproject.toml`、`B/{main,config,db,models}.py`、`backend/migrations/`、`frontend/package.json` | 第 09 步提供应用入口、隔离测试库和第 2 节五表基线；后续模块不自行建表。 |
| 业务与外部请求 | `B/auth/`、`B/conversations/`、`B/chat/`、`B/providers/` | 路由只处理协议；服务校验归属、控制事务；第三方返回值由适配器转为平台事件。 |
| 学生端 | `F/api/`、`F/auth/`、`F/chat/`、`F/conversations/` | 公共请求层处理凭据、类型和错误；视图不持有密钥。`User / Conversation / Turn / Answer` 严格采用规格 §3 字段。 |
| 验证与交付 | `T/`、前端同目录 `*.test.ts(x)`、`E/`、`scripts/`、`deploy/` | 先单元与接口、再真实浏览器与部署冒烟；外部适配器默认用测试替身，真实服务另验。 |

### 跨步骤接口

- `B/chat/contracts.py`（13 新建）与 `F/api/types.ts`（09 建立，分步补齐）使用规格 §3 的同名结构。`GenerationCommand` 是 §3.3 的新提问或重生成二选一：前者携带 `content`，后者带路径中的 `question_id`。`Snapshot` 对应 §3.3，`Reference` 对应 §3.2 的单条来源。后端负责把内部整数 ID 转为字符串。
- `B/providers/deepseek.py`（14）定义 `ProviderChunk`，只接纳正文和第 17 步启用的公开摘要；`B/chat/events.py` 将其连同生命周期和搜索状态转为 §3.4 五种事件。`F/api/types.ts` 用同一组事件名称定义 `ChatEvent`，不得向前端返回供应商原始对象。
- `F/chat/generation.ts`（14）提供 `submit(cid: string, command: GenerationCommand): Promise<Snapshot>` 和 `stop(cid: string, requestId: string): Promise<Snapshot>`；流中由页面订阅增量，结束时复用已有快照或按原请求标识取回服务端结果。失败或授权失效按 §3.5 处理。第 16–18 步只扩展选项及事件，不增加平行发送路径。

### 每个编号步骤的执行规则

- 第 2 节的编号、任务分支和本节同号任务一一对应。以下复选框是该步骤内的检查项，不是跨步骤授权。第 09 步起，确认前置产物已在基线，取得目标分支授权再写文件。若上一步未并入 `dev`，先报告阻塞，不私自从未合并分支继续。
- `验 N` 表示在仓库根目录运行拟建的 `bash scripts/check.sh N`。第 09 步创建入口；按编号执行下列具名测试，前端组同时做类型、规范和构建检查，后端组同时做代码检查。未注册编号、零测试、缺失必需环境或失败均非通过。断言使用测试场景内的变量名，不是现有代码。
- 每个业务步骤先写断言、运行并确认失败原因，再按后端 → 前端顺序实现，最后重跑同组检查。预期成功为列出的断言全部通过、无意外跳过、退出码 0。环境失败不能代替预期的业务失败。多组子任务分别执行该循环。
- **每步收尾：** 复查差异 → 更新该行“待验收” → 汇报实际结果和未验证项 → 停等。验收后如需提交，按第 3 节单独申请对应文件及提交主题；PR、合并等分别授权。下列提交主题不是执行指令。无代码变更的验收不制造空提交。

### 08 · 仓库基线与保护规则

**输入 → 输出：** 建立空 `dev` 基线和本地只读 `main`；规范、原型及第 09 步的工程文件随首个功能分支提交。

- [x] 08a 已核对根目录、已有仓库、忽略范围和 Git 身份配置，候选基线见文首。未关联远程。
- [x] 08b 已创建 `.gitignore`、`.githooks/{pre-commit,commit-msg,pre-push}`、`scripts/check-policy.sh`、`tests/policy.sh`。验证仅允许任务分支提交、拒绝敏感文件名及非法标题，禁止推送到 `main` 或直接更新 `dev`。
- [x] 08c 从空 `dev` 基线建立本地只读 `main` 及 `feature/001-project-init`，首次工程提交不得落在长期分支上。
- [ ] 08d 核对远程地址、空基线推送和功能分支 PR。启用持久化钩子、远程保护与 CI 需单独确认；不得向 `main` 推送。

### 09 · 可运行的前后端与隔离测试库

**文件：** 第 4 节工程文件，另建 `.env.example`、`backend/{alembic.ini,migrations/env.py,migrations/versions/0001_initial.py}`、`T/{conftest,test_bootstrap}.py`、`frontend/{index.html,tsconfig.json,vite.config.ts,package-lock.json}`、`F/{main.tsx,App.tsx,App.test.tsx,api/types.ts}`、`scripts/check.sh`。

- [ ] 核实兼容版本、锁定依赖，先建立前端组件测试、后端测试与 `scripts/check.sh` 分组入口。`test_schema_roundtrip` 断言 `tables == {'users', 'login_sessions', 'conversations', 'messages', 'search_references'}`（仅计业务表）；`app_mounts` 断言 `root.childElementCount > 0`。验 09，确认缺应用或表失败。
- [ ] 在 `B/main.py` 提供 `create_app() -> FastAPI`，在 `B/db.py` 提供请求级 `session()`；配置缺失应明确报错且不泄密。按规格 §2.2 建迁移、唯一约束、外键和索引，只在获批的空测试库演练升级、回退、再升级。拒绝非测试库回退。
- [ ] 挂载 `F/App.tsx`，开发环境保持前后端同源请求路径。按已确认托管平台接入检查入口，未获 CI 配置授权只运行本地检查。验 09：重启后可访问占位页，中文及表情往返一致，未接入模型。候选提交 `chore(project): 初始化前后端与数据基线`。

### 10 · 账号与登录生命周期

**文件：** `B/auth/{routes,service,guards}.py`、`B/{errors,limits}.py`、`F/api/client.ts`、`F/auth/{AuthPage.tsx,session.ts,session.test.ts}`、`T/test_auth.py`。

- [ ] 写 `test_auth_cycle`：`statuses == [201, 401, 200, 200, 204, 401]` 对应注册、未登录查询、登录、恢复、退出、再查询。测规范化重名 409、错误来源 403、过期 401、限流 429、重复退出 204。R1 `late_me_after_switch`：`currentUser.id === second.id`。验 10，应因鉴权缺失失败。
- [ ] `guards.py` 提供 `require_session(request) -> Principal`（`user_id, session_id`）。实现 §3.1 四个认证接口、密码哈希、凭据摘要、7 天到期、换号撤销、写入来源约束、独立限流与 §3.5 脱敏错误。验证双设备退出仅撤销当前登录。
- [ ] `client.ts` 提供 `request<T>(path, options): Promise<T>`，处理 204 与错误；`session.ts` 用登录代次丢弃旧回调。注册后跳转登录，刷新恢复，退出清空私有状态。验 10：边界值、Cookie 属性、日志脱敏和 R1 通过。候选提交 `feat(auth): 完成注册与登录状态管理`。

### 11 · 聊天布局与输入

**文件：** `F/chat/{ChatPage.tsx,Sidebar.tsx,Composer.tsx,chat.css,Composer.test.tsx}`。

- [ ] R2 `ime_enter`：候选确认和 Shift+Enter 后 `sendCount === 0`，正式 Enter 后 `sendCount === 1`。另测纯空白禁发、8,000 字可发、8,001 字提示且不截断。验 11，应因输入区未实现失败。
- [ ] 消费第 10 步登录态，按原型实现侧栏、主页、消息区、主题、四个快捷问题及自适应输入高度。`Composer({draft, onChange, onSend, disabled})` 保留缩进，快捷项只填入草稿。先用组件测试回调验证，真实发送在 14 步接通前禁用。
- [ ] 验 11：桌面展开与收起均不遮挡输入区，键盘可操作，未接通功能不显示伪造结果。候选提交 `feat(chat): 搭建学习对话界面`。

### 12 · 会话管理与隔离

**文件：** `B/conversations/{routes,service}.py`、`F/conversations/{api.ts,ConversationList.tsx,ConversationList.test.tsx}`、`T/test_conversations.py`；修改 `F/chat/Sidebar.tsx`。

- [ ] R3 `test_tied_cursor`：同时间 21 条分两页，`len(set(ids)) == 21`，换关键词复用游标返回 400。`test_creation_replay`：`first.id == repeated.id`；`test_owner_scope`：另一账号读、改、删均 404。验 12，确认路由尚缺失。
- [ ] 基于 `Principal` 实现 `get_owned(user_id: int, cid: int) -> Conversation` 和 §3.2 五个会话接口。锁定后删除引用、消息、会话；模拟中途失败应全部回滚，生成中返回 409。重命名不改变最近提问时间。
- [ ] 对接分页、过滤、新建、切换、改名和二次确认删除；取消删除时 `deleteCalls === 0`。验 12：空列表可新建，刷新保留名称，删除当前项回空态。候选提交 `feat(conversation): 管理学生独立会话`。

### 13 · 历史、版本与生成事务

**文件：** `B/chat/{history,turns,context}.py`、`T/{test_history,test_turns}.py`、`F/chat/{History.tsx,History.test.tsx}`；修改 `B/conversations/routes.py`、`F/chat/ChatPage.tsx`。

- [ ] `test_one_turn_per_question`：重生成后 `question_count == 1`、`attempts == [1, 2]`；`test_idempotent_begin`：并发同键只新增一条回答，异参同键 409。`test_history_pages`：21 轮分页 `page_sizes == [20, 1]`，同轮版本不分离。验 13，应缺少事务实现。
- [ ] 在 `turns.py` 提供 `begin(principal, cid, command) -> (Snapshot, is_new)`、`checkpoint(answer_id, content) -> bool`、`finish(answer_id, status, content) -> Snapshot`。`command` 为 §3.3 请求加可选目标问题 ID；`Snapshot` 为 §3.3 快照。按 §2.3 短事务处理标题、请求去重、最后一轮、并发互斥与条件终态。手动标题永不由首问覆盖。
- [ ] `context.py` 提供 `build_context(turns, budget, question) -> list`，按预算裁整轮，只选最新成功版本，不重复当前问题。实现历史 GET 与前端按轮次加载、版本查看。验 13：失败版本不覆盖成功版本，回滚无半轮记录，跨账号历史 404。候选提交 `feat(message): 保存轮次与回答版本`。

### 14 · 流式对话、停止与恢复

**文件：** `B/providers/deepseek.py`、`B/chat/{routes,generation,events}.py`、`F/chat/{sse.ts,generation.ts,sse.test.ts,generation.test.ts}`、`T/{test_generation,test_stream}.py`；修改 `F/chat/{ChatPage,Composer}.tsx`、`B/auth/service.py`。先接一个已核实可用模型，两个开关先关闭；没有可用配置时明确报错。

- [ ] 后端测试 `test_single_upstream`：相同请求 `upstream_calls == 1`，重复返回 JSON 快照；`test_terminal_race`：停止与完成竞争 `terminal_writes == 1`。验 14，应缺少生成路由。
- [ ] `deepseek.py` 将外部响应归一化为 `stream(context, options) -> AsyncIterator[ProviderChunk]`，初始片段只含正文。`generation.py` 消费 13 步接口；`routes.py` 实现 §3.3 四个接口。只对新请求调用上游，起始提交在 `start` 前，最终提交在 `done` 前。定时保存快照与存活时间，处理取消、超时失联、登出、错误及 15 秒保活。状态查询和停止必须校验归属。
- [ ] 前端测试 `split_utf8`：逐字节输入含中文、CRLF、注释和多帧，`text === '学习'`，重复帧不追加。R4 `stop_before_start`：暂时 404 后补停同一请求，`newerStopped === false`。R1 `late_delta_after_logout`：`visibleText === ''`。验 14，确认解析和停止逻辑尚缺失。
- [ ] `sse.ts` 提供 `decodeSse(chunks: AsyncIterable<Uint8Array>): AsyncIterable<ChatEvent>`；`generation.ts` 按账号代次、会话、请求与回答绑定事件。区分 JSON 和流；缺帧、无终帧、损坏帧查原快照，轮询间隔 2、4、8、10 秒封顶。停止请求先到服务端，终态替换临时文本，切换会话不串流。
- [ ] 验 14：用受控上游复现断流、重新生成、关页与并发停止，断流后 `extraGenerationPosts === 0`。核实模型与费用并另获授权后，用合成问题验证真实首段先于结束到达、停止后刷新仍有部分回答。未联调则明确标记。候选提交 `feat(chat): 接入可停止的流式回答`。

### 15 · Markdown 增量展示

**文件：** `F/chat/{MarkdownBody.tsx,MarkdownBody.test.tsx,markdown.css}`；修改 `F/chat/History.tsx` 与实时回答视图 `F/chat/ChatPage.tsx`。

- [ ] R5 `split_markdown`：对代码围栏、数学公式、表格、链接逐字符切分，`finalDOM === fullDOM`，每个中间态 `executableElements === 0`。`copy_code`：`copied === rawCode`。验 15，应因仍为纯文本显示失败。
- [ ] `MarkdownBody({source: string})` 用同一渲染路径处理历史和累积正文，支持标题、列表、表格、代码高亮、复制与公式。保留原文，禁用原始 HTML，对链接校验协议；未闭合片段可暂按文本显示。
- [ ] 验 15：停止在半个代码块时仍可阅读，刷新后排版一致，复制不含按钮文字。候选提交 `feat(markdown): 渲染增量学习内容`。

### 16 · 模型选择

**文件：** `B/chat/catalog.py`、`T/test_catalog.py`、`F/chat/{ModelPicker.tsx,ModelPicker.test.tsx}`；修改 `B/chat/{routes,generation}.py` 与 `F/chat/{ChatPage.tsx,generation.ts}`。

- [ ] `test_modes`：未知组合 `code == 'UNSUPPORTED_MODE'`、不可用模型 `code == 'MODEL_UNAVAILABLE'`、`upstream_calls == 0`。`switch_mid_stream`：`keys === ['flash','v4_pro']`（按值比较），旧回答不变。验 16，确认尚无模型目录与切换。
- [ ] 实现 `GET /models` 与 `resolve(model_key, thinking_enabled, search_enabled) -> ModelConfig`。仅公布已核实的可用组合，优先可用 Flash；新请求固定选项，重新生成可改模型，禁用组合显示原因，不自动降级。
- [ ] 验 16：同会话前后两次使用不同键、刷新后历史标签正确；分别记录两款模型的真实验证状态。候选提交 `feat(model): 手动切换回答模型`。

### 17 · 深度思考开关与公开摘要

**文件：** `T/test_thinking.py`、`F/chat/{Summary.tsx,Summary.test.tsx}`；修改 `B/providers/deepseek.py`、`B/chat/{catalog,events,turns}.py`、`F/chat/{Composer.tsx,generation.ts,History.tsx}`。

- [ ] `test_public_summary_only`：开关关闭或没有可展示摘要时 `summary_events == []`、`stored_summary is None`；`fold_summary`：切换折叠后 `bodyBefore === bodyAfter`。验 17，确认摘要链路缺失。
- [ ] 仅按核实的能力传递思考选项。扩展 `ProviderChunk`、`ChatEvent` 及快照写入以处理 `summary_delta`，不透传或保存原始推理。实时与历史共用折叠组件，没有摘要不展示空面板。
- [ ] 验 17：切换只影响新请求，摘要与 Markdown 正文分离，停止或刷新后不混入后续上下文。候选提交 `feat(thinking): 支持思考选项与公开摘要`。

### 18 · 联网搜索与来源

**文件：** `B/providers/search.py`、`B/chat/references.py`、`T/test_search.py`、`F/chat/{Sources.tsx,Sources.test.tsx}`；修改 `B/chat/{catalog,events,generation,turns}.py`、`F/chat/{Composer.tsx,generation.ts,History.tsx}`。

- [ ] `test_search_opt_in`：关闭时 `search_calls == 0`，开启只发送必要检索词。`test_search_failure`：`warning.code == 'SEARCH_FAILED'`、`references == []`。`replace_sources`：重复更新后 `positions` 仍为 `[1, 2]`。验 18，应缺少搜索链路。
- [ ] 核实供应方和数据处理边界后实现 `search(query: str) -> list[Reference]`，按 §3.4 发送 `search` 状态，按回答版本保存有效来源。前端整体替换引用列表。失败显示“检索失败，以下回答未联网”，取消时未完成检索标为 `cancelled`。
- [ ] 验 18：对每个模型覆盖两个开关的四种组合，未支持组合明确拒绝。核对跨账号不可读、删除无残留、引用可追溯，真实检索只用授权的合成查询。候选提交 `feat(search): 展示可核实的联网来源`。

### 19 · 移动端与可访问性

**文件：** `E/responsive.spec.ts`、`tests/playwright.config.ts`；修改 `F/chat/{chat.css,markdown.css,ChatPage.tsx,Sidebar.tsx,Composer.tsx}` 和 `F/auth/AuthPage.tsx`。

- [ ] `mobile_layout` 在 360×800、768×1024、1440×900 下检查 `pageWidth <= viewportWidth`；`reading_position` 在用户上翻时断言 `scrollJump === 0`。验 19，记录布局缺陷，不为制造失败而改坏已通过行为。
- [ ] 手机使用抽屉与焦点归还，处理软键盘、长标题、代码和表格内部滚动、末尾跟随和返回底部；两种主题均保留键盘焦点及控件名称。
- [ ] 验 19：在真实浏览器检查登录、抽屉、切换与停止，逐屏查看截图；模拟视口与真机结果区分记录。候选提交 `feat(ui): 优化移动端阅读与输入`。

### 20 · 综合验收

**文件：** `E/{student-flow,isolation}.spec.ts`、`T/test_contract.py`、`scripts/check.sh`。新增回归用例使用 `feature/012-acceptance`，发现的产品问题另申请独立 `feature/*`，不得混在测试提交中。

- [ ] `test_contract` 对规格 §3 的 15 个方法与路径逐项比对，`missing == []`；`student_flow` 从注册至删除，`remainingTurns === 0`；`isolation` 验证第二账号访问会话、引用、快照、重生成和停止均不可见，`foreignWrites === 0`。
- [ ] 验 20：串行复跑 09–19 各组与端到端场景，覆盖 R1–R5、权限边界、429、代理断开、失败回退及日志脱敏。失败保留最小复现与脱敏输出，修复经单独验收后再全量复测。
- [ ] 按规格 §4 汇总实际通过、未执行和阻塞项。真实服务未验证时不得宣称全链路通过；必要检查未通过不发布。新增测试的候选提交 `test(e2e): 覆盖学生完整学习流程`。

### 21 · 部署演练与发布

**文件：** `frontend/Dockerfile`、`backend/Dockerfile`、`compose.yaml`、`deploy/nginx.conf`、`tests/deploy/smoke.sh`；在 `CLAUDE.md` 内补使用、配置与回退说明，不新建文档。

- [ ] 在授权的隔离环境先写 `stream_through_proxy` 冒烟检查：`first_delta_at < done_at`，停止后刷新可见终态，私有响应不缓存。验 21，记录部署前缺失的服务或代理配置。
- [ ] 在 `feature/013-deployment` 准备同源 HTTPS、运行时注入密钥、数据库持久化及备份、流路径禁缓冲和适配心跳的超时。验 21：构建启动、迁移、登录、代理流式输出、重启恢复和回退演练均通过。候选提交 `chore(deploy): 准备同源部署与回退验证`。
- [ ] 部署配置通过 PR 合入 `dev` 后，复验 20、21。按第 3 节分别申请版本标记、发布和部署。禁止合入、修改或推送 `main`。任一操作未授权即停，不以演练代替正式上线。
