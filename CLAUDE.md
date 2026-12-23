# 学生 DeepSeek 聊天平台 · 规格设计

本文件记录产品需求、技术边界和验收标准。任务进度、Git Flow 和 Agent 执行规则统一维护在 [开发计划](AGENTS.md) 中。每次开工前须阅读两份文件，未经用户同意不再拆分项目文档。

@AGENTS.md

## 1. 产品需求与验收

学生登录后可以围绕不同学习主题独立对话，恢复以往的学习记录，并按需选择模型、深度思考和联网搜索。

| 模块 | 预期行为与验收要点 |
| --- | --- |
| 账号 | 支持注册、登录、退出。未登录不能读取学生数据；更换账号后不能查看或修改上一位学生的会话。 |
| 会话 | 可查看列表、新建、切换、重命名和删除会话。删除前确认，刷新后能恢复已保存的历史记录，不同会话的消息不混用。 |
| 流式对话 | 通过 SSE 逐段展示回答，支持多轮上下文和停止生成。能区分正常完成、主动停止、网络中断和服务失败。 |
| Markdown | 边接收边渲染标题、列表、表格、代码块和数学公式。分块跨越语法边界时不中断，完成后展示正确，代码可复制。 |
| 模型选择 | 可手动切换 Flash 与 V4 Pro，切换不清空当前会话，下一次请求使用所选模型。 |
| 深度思考 | 独立开关。仅展示服务实际提供的可展示内容，支持折叠，不伪造思考过程。 |
| 联网搜索 | 独立开关。关闭时不发起搜索；开启后展示真实引用来源，检索失败时明确提示。 |
| 界面 | 覆盖登录、注册、聊天首页、会话详情与操作菜单，适配桌面和移动端。具体视觉和交互待原型确认。 |

### 第 04 步 · 界面原型（已确认进入下一步，未完成浏览器实测）

[离线交互原型](prototype.html) 默认展示学习首页。桌面端左侧为可收起的会话栏，顶部选择模型，中央输入区提供思考、搜索两个独立开关和四种学习示例。发出消息后输入区移至底部，回答区展示可折叠摘要、来源和正文。手机端改为抽屉式会话栏。右上角可切换主题、打开登录或注册界面。

原型不采集密码、不保存数据，不调用模型或搜索服务。预置内容仅用于演示排版与逐段输出，不代表已接入 SSE、Markdown 解析或真实认证。

## 2. 系统架构与数据库设计（第 05 步，已确认）

### 2.1 系统边界

按已选的前后端分离、同仓管理方案，首版采用一个分模块的后端服务。学生端不直接连接数据库、模型或搜索服务。相比浏览器直连，这样便于保护密钥并统一校验数据归属；相比拆成多个后端服务，不需要跨服务协调一次提问的写入。

```text
学生浏览器 · React
  账号界面 │ 会话栏 │ 对话与 Markdown 渲染 │ 输入及模型选项
        ↓ 身份凭据、会话操作与提问       ↑ 业务结果、SSE 增量
应用服务 · FastAPI
  接入层：校验身份和输入，将业务结果交给前端
  业务层：账号管理、会话管理、上下文选择、回答生成与停止
  数据访问层 → MySQL           外部服务适配层 → DeepSeek / 可选搜索服务
```

- **浏览器**按账号、会话和回答 ID 区分草稿与生成内容。切换会话不把迟到的片段写入新窗口；退出后关闭流、清空缓存和草稿。服务端历史是刷新后的依据。
- **会话模块**只在当前学生的会话范围中查找、修改、删除。新建会话默认标题为“新对话”；首问提交时可用首行截取标题，不覆盖手动命名。列表按最近活动时间和 ID 倒序分页，历史按轮次读取，避免把同一轮拆成两页。
- **生成模块**从当前会话按轮次取最近的完整问答，按模型可用上下文预算从最早一轮开始裁剪，再附上本次问题。排除失败、未完成内容、旧版回答和内部推理。重试同一问题时不把该轮带入历史。
- **适配层**将 Flash / V4 Pro 产品选项映射到已核实的服务配置。一次请求固定模型和两个开关，切换只影响后续请求。搜索关闭则完全跳过检索；开启时只发送最少必要的检索词。检索失败须明确提示，不冒充已联网。仅展示服务允许公开的摘要，不保存原始推理过程。

### 2.2 数据关系与字段

四张聊天业务表加一张登录状态表。登录状态与学习记录分别管理，退出当前设备不会删除聊天会话。以下是逻辑设计，不是已执行的建表脚本。

```text
users  1 ── N  login_sessions
  └──  1 ── N  conversations  1 ── N  messages  1 ── N  search_references
                                        └─ 仅助手回答可关联来源
```

各表均有主键 `id` 和 UTC 创建时间 `created_at`。内部主键及其外键采用同类型整数；请求标识采用随机唯一值。文本支持中文、公式与表情。下表中的 `?` 表示可空，未特别说明的字段必填。

| 表 | 字段与含义 | 约束及查询索引 |
| --- | --- | --- |
| `users` 学生 | `username` 展示名、`username_key` 规范化登录名、`password_hash` 密码哈希、`updated_at` | `username_key` 唯一；注册、登录使用相同的去首尾空白和大小写归一规则，重名由数据库最终裁决。 |
| `login_sessions` 登录状态 | `user_id → users.id`、`credential_digest` 登录凭据摘要、`expires_at` 到期时间、`revoked_at?` 撤销时间 | 摘要唯一，不存原始凭据；按 `user_id` 查询，按 `expires_at` 清理。只接受未过期且未撤销的登录。 |
| `conversations` 聊天会话 | `user_id → users.id`、`creation_key` 新建请求标识、`title` 标题、`title_manual` 是否手动命名、`last_activity_at` 最近活动时间、`updated_at` | `(user_id, creation_key)` 唯一，避免重试创建空会话；列表索引 `(user_id, last_activity_at, id)`。标题去首尾空白后 1–50 字。 |
| `messages` 问题与回答 | `conversation_id → conversations.id`、`turn_no` 轮次、`attempt_no` 版本、`role` 角色、`content` 原始文本或 Markdown、`status` 生成状态、`updated_at`；回答专用字段见下文 | `(conversation_id, turn_no, attempt_no)` 唯一并用于历史排序；`(conversation_id, request_id)` 对非空请求标识唯一；`(status, updated_at)` 用于排查超时生成。 |
| `search_references` 引用 | `message_id → messages.id`、`position` 引用序号、`title`、`url`、`snippet?` 必要摘录 | `(message_id, position)` 唯一；只允许关联已开启搜索的助手回答。校验链接，仅展示有效的 HTTP/HTTPS 来源，不保存整页。 |

**消息规则：** 同一轮只有一条 `user` 问题，版本为 0，状态为 `completed`。`assistant` 回答从版本 1 开始，重新生成只允许针对最后一轮，并追加版本，不重复保存问题。回答必须有 `request_id`、`model_key`、`thinking_enabled`、`search_enabled`、`search_status`；可选 `summary`（允许展示的摘要）、`error_code`（脱敏错误类别）、`finished_at`。问题不填回答专用字段。搜索状态区分 `off / pending / succeeded / failed / cancelled`，与回答状态分开。若新版本失败，保留并可查看之前成功的回答；后续上下文只使用每轮最新成功版本。

### 2.3 一次提问的写入与恢复

1. **接收：** 通过有效登录确定学生身份。在短事务内按学生 ID 和会话 ID 确认归属并锁定该会话，所有新增、重试和删除遵循同一顺序。先查请求标识：相同请求返回既有状态，不重复调用模型；同一标识对应不同内容或选项则拒绝。每个会话同时仅允许一个生成任务，不同会话彼此独立。
2. **起始写入：** 新提问分配下一轮次，同时写入问题和 `generating` 回答占位；重生成仅追加回答版本。更新会话活动时间并提交。任一步失败整体回滚，不启动外部调用。模型、搜索及流式传输期间不持有数据库事务。
3. **输出：** 按回答 ID 接收片段，前端逐步渲染，后端批量保存正文快照并定期更新存活时间，不逐字写库。搜索结果与其所属回答关联。写入只更新仍在生成的记录，不允许迟到片段重建或覆盖已结束的回答。
4. **结束：** `generating` 只能转为 `completed`（正常）、`stopped`（用户停止）、`interrupted`（断连或工作进程失联）或 `failed`（服务错误）。用带旧状态条件的短事务保存最终正文、搜索结果状态和结束时间，先提交再报告成功。竞争时首次有效终态生效；未完成的搜索标记取消。停止或断连尽力取消上游，保留已收到的正文，进程异常时只保证恢复到最近一次已提交快照。超时任务按存活时间复核后转为中断，不自动重发收费请求。
5. **重新打开：** 查询已存问题、回答版本、状态与对应引用。中断或失败可由学生主动重试，使用新请求标识。尚在生成时显示生成中，不重复启动；本阶段不承诺断点续传。

### 2.4 数据隔离、删除与验收场景

- 不从请求体信任学生 ID。对消息、引用、停止和重试均经 `会话 → 所属学生` 校验，越权与资源不存在使用相同对外结果。每次访问都验证当前登录状态，退出仅撤销当前登录并结束其活动流。
- 删除前二次确认。生成中先提示停止，待任务结束再删除。删除事务再次校验归属和生成状态，在同一事务内按引用、消息、会话的顺序物理删除；失败全部回滚。删除不影响学生账号或其他会话，不以删除登录状态触发内容删除。
- 实施时用两个合成账号验证：跨账号读取、重命名、删除、获取引用和停止均被拒绝；双击发送只生成一次；停止后刷新仍能看到部分回答；重生成不重复问题；切换模型不改变旧记录；删除后不存在孤立引用。事务与并发行为须在隔离测试库验证。

### 2.5 安全与待核实事项

- **访问控制：** 所有会话、消息、引用和流式请求均由服务端校验身份和资源归属，不能只依赖前端隐藏入口。
- **凭据保护：** 密码只保存安全哈希；模型密钥和数据库口令仅在服务端配置。密钥、令牌、学生对话不得写入仓库、日志、截图或报告。示例使用占位值，测试使用合成数据。
- **外部服务：** 搜索只发送必要信息，不外发学生身份或完整聊天记录。模型输出、网页和 Markdown 均视为不可信输入。模拟结果不得冒充真实服务调用。
- **待核实：** 实际模型标识、思考模式、搜索服务、费用、依赖版本及兼容性。建表前须核实目标 MySQL 版本的字符排序、索引、可空唯一约束及事务行为。额度和消耗统计等额外功能未获批准，不默认实施。

## 3. API 与 SSE 协议设计（第 06 步，已确认）

本节是浏览器与本项目后端之间的契约，不是 DeepSeek 的上游接口。首版采用同源部署、服务端登录状态、一次 POST 返回一条 SSE 流。问题、模型及开关放在请求体里，避免在 URL 中暴露提问，也无需先创建任务再开第二条订阅连接。查状态与停止生成使用独立请求，不依赖原连接仍然可用。

### 3.1 通用约定与登录鉴权

- 以下路径统一加 `/api/v1`。请求体使用 UTF-8 JSON；无正文的操作不要求空对象。成功默认 `200`，直接返回所列对象；`204` 无正文。私有响应禁止缓存。资源 ID 对外为十进制字符串，时间为 UTC ISO 8601，轮次和版本为整数。拒绝未声明的写入字段，特别是 `user_id`、`role`、系统提示及上游地址。
- 生产环境只用 HTTPS。登录成功换发随机不透明凭据，使用 `__Host-student_session` Cookie（`Secure; HttpOnly; SameSite=Lax; Path=/`，不设 Domain）。后端仅保存凭据摘要，首版建议绝对有效期 7 天；每次访问校验有效期与撤销状态。前端不保存令牌到本地存储。切换账号时撤销浏览器原有登录，关闭旧流并清空界面数据。
- 所有写请求（含注册、登录、退出和流式 POST）校验 `Origin` 与配置的前端源完全匹配，要求 `X-Student-Client: web`，不允许跨站凭据访问；来源缺失或不匹配一律拒绝。自定义头不能代替身份校验。只对注册、登录开放匿名写入；退出在凭据已失效时仍可清除本机 Cookie。
- `User = {id, username}`。用户名去首尾空白后 2–32 字，按第 2 节规范化判重；密码 8–128 字，不自动修剪或回显。注册、登录和生成分别限流，登录失败统一返回“用户名或密码错误”。任何错误、日志和追踪都不记录凭据、问题正文或回答正文。

| 方法与路径 | 请求 | 成功结果 |
| --- | --- | --- |
| `POST /auth/register` | `{username, password}` | `201 User`；注册后进入登录页，不自动登录。 |
| `POST /auth/login` | `{username, password}` | `{user: User, expires_at}`，同时写入登录 Cookie。 |
| `GET /auth/me` | 无 | `{user: User, expires_at}`；前端刷新时恢复身份，失效返回 `401`。 |
| `POST /auth/logout` | 无 | `204`；撤销当前登录、终止其活动流、清除 Cookie。可重复，不删除历史。 |
| `GET /models` | 无 | `{default_model_key, items}`；每项含 `model_key, label, available, modes`。`modes` 列出允许的 `{thinking_enabled, search_enabled}` 组合。 |

模型产品键只用 `flash` 和 `v4_pro`，不是上游模型 ID。优先选择可用的 Flash；未核实的能力不标为可用。前端禁用不支持的组合并说明原因，后端再次校验。若选定模型不可用，明确报错，不自动切换模型或关闭开关。

### 3.2 会话与历史记录

下表中 `{cid}` 是会话 ID。`Conversation = {id, title, title_manual, created_at, updated_at, last_activity_at}`。所有子资源必须同时匹配路径中的会话和当前登录学生。不存在或不属于本人统一返回 `404 NOT_FOUND`。

| 方法与路径 | 请求 | 成功结果 |
| --- | --- | --- |
| `POST /conversations` | `{creation_key}`，每次明确新建使用新的随机 UUID | `201 Conversation`；同一学生重复提交已有标识返回 `200` 和原会话，不新增。 |
| `GET /conversations` | 可选 `q, cursor, limit`；`q` 只匹配当前学生的会话标题 | `{items: Conversation[], next_cursor}`，按 `last_activity_at, id` 倒序。 |
| `GET /conversations/{cid}` | 无 | `Conversation`；定位当前会话、刷新自动生成的标题。 |
| `PATCH /conversations/{cid}` | `{title}`，去首尾空白后 1–50 字 | 返回更新后的 `Conversation`，置 `title_manual=true`，不改变最近提问时间。 |
| `DELETE /conversations/{cid}` | 前端二次确认后发送 | `204`；正在生成则 `409 GENERATION_ACTIVE`，须先停止并确认终态。 |
| `GET /conversations/{cid}/messages` | 可选 `cursor, limit`，按完整轮次分页 | `{items: Turn[], next_cursor}`；首屏取最近若干轮，页内从旧到新，继续翻页取更早轮次。 |

两类列表默认 `limit=20`，范围 1–50。`next_cursor=null` 表示到底。游标绑定账号、资源和筛选条件，不能跨会话或跨搜索条件复用；列表变化后以 ID 去重并刷新首页。新对话首页可先留空，首次发送前须拿到会话 ID，再提交问题。

- `Turn = {turn_no, question, answers}`。`question` 包含 `id, role, content, created_at`；`answers` 按 `attempt_no` 升序，含成功、失败、停止和生成中版本。引用直接随回答返回，不设可绕开会话授权的全局引用接口。
- `Answer` 包含 `id, role, request_id, attempt_no, model_key, thinking_enabled, search_enabled, status, search_status, content, summary, references, error_code, created_at, updated_at, finished_at`。`content` 为原始 Markdown；`summary` 没有公开摘要时为 `null`。`references` 是按 `position` 从 1 排序的 `{position, title, url, snippet}` 数组，无结果为 `[]`。可空字段见第 2 节。

### 3.3 发送、重生成、查询和停止

| 方法与路径 | 用途 | 成功结果 |
| --- | --- | --- |
| `POST /conversations/{cid}/messages` | 新问题；请求体见下例 | 新请求 `200 text/event-stream`；已受理的同一请求返回 `200 application/json` 快照。 |
| `POST /conversations/{cid}/messages/{question_id}/regenerate` | 重新生成最后一轮回答；同下例但不传 `content`，目标必须为该轮用户消息 | 与发送相同；只新增回答版本，不重复写问题。 |
| `GET /conversations/{cid}/generations/{request_id}` | 查询某次生成；无需已收到首帧 | `200` 快照。未查到不代表可以自动发起另一笔生成。 |
| `POST /conversations/{cid}/generations/{request_id}/stop` | 停止指定的一次生成，无正文 | `200` 返回实际终态快照。重复停止返回既有终态，不影响同一会话的新回答。 |

发送与重生成请求声明 `Accept: text/event-stream, application/json`。`request_id` 是客户端为一次明确操作生成的随机 UUID，两个布尔值与模型键均必传。`content` 不可全为空白，首版最多 8,000 字，保留代码缩进；超出模型输入预算另行拒绝，不静默截断学生的问题。

```json
{
  "request_id": "61c0df22-e64f-48ed-952a-1fc4cc249fd3",
  "content": "如何用配方法求二次函数的最小值？",
  "model_key": "flash",
  "thinking_enabled": true,
  "search_enabled": false
}
```

**快照与重复提交：** 快照为 `{conversation_id, turn_no, question_id, answer: Answer}`。先鉴权、核对归属，再按 `(conversation_id, request_id)` 查重。比较操作类型、原问题或目标问题 ID、模型与开关；一致则直接返回快照，即使已切换轮次也不重放、不再次计费调用。不一致返回 `409 REQUEST_ID_CONFLICT`。完成查重后才对新操作检查当前轮次、模型可用性和生成互斥。双击发送复用同一标识；主动重新生成必须换新标识。

**停止与恢复：** 点击停止后先向服务端请求停止，不能仅关闭本地读取。若停止早于首帧且记录暂不存在，保留停止意图，收到 `start` 后补发；若连接已断则先按原标识查询。停止和自然结束竞争时以服务端首次提交的终态为准。前端以终态快照替换临时内容，忽略随后到达的旧帧。刷新或响应丢失后先查历史或快照；仍为 `generating` 时从 2 秒起退避到最多每 10 秒查询一次，离开页面或到终态即停。禁止自动重发生成 POST。

### 3.4 SSE 事件格式

新请求通过校验且第 2 节的起始事务已提交，才发送 `200` 流响应。使用 UTF-8、`Content-Type: text/event-stream`、`Cache-Control: no-store, no-transform`，部署时关闭该路径的代理缓冲。服务端空闲时每 15 秒发注释 `: ping` 和空行，仅保活、不计序号。每条业务事件一行 `event:`、一行 `data:`（单行 JSON）、一个空行。下例为精简的完整正常流，ID 和文本均为合成示例。

```text
event: start
data: {"seq":1,"conversation_id":"31","request_id":"61c0df22-e64f-48ed-952a-1fc4cc249fd3","question_id":"81","answer_id":"82","turn_no":1,"attempt_no":1,"model_key":"flash","thinking_enabled":true,"search_enabled":false}

event: delta
data: {"seq":2,"answer_id":"82","text":"先配成完全平方，再利用平方项非负求最小值。"}

event: done
data: {"seq":3,"answer_id":"82","status":"completed","search_status":"off","error":null}

```

| 事件 | 数据与语义 |
| --- | --- |
| `start` | 恰好一次。绑定本次请求、会话、轮次、回答 ID 与选项，见上例。 |
| `search` | 仅开启搜索时发送。除 `seq, answer_id` 外含 `search_status, references, warning`。先 `pending`，再 `succeeded` 或 `failed`；每次整体替换来源列表。检索失败用 `warning.code=SEARCH_FAILED` 提示“检索失败，以下回答未联网”，允许继续回答，不能展示虚构引用。 |
| `summary_delta` | 可选，`{seq, answer_id, text}`。仅在开启思考且服务提供可公开摘要时追加到独立折叠区。没有摘要不展示空面板。 |
| `delta` | `{seq, answer_id, text}`。只向正文追加原始 Markdown，不能把每个分块当作独立文档渲染。 |
| `done` | 唯一终止事件，持久化后发送。`status` 为 `completed / stopped / interrupted / failed` 之一；`search_status` 为最终检索状态。失败或中断用 `error` 携带下节错误对象，正常完成或主动停止为 `null`。发送后关闭流，不再发送其他业务事件。 |

前端先判断 HTTP 状态和响应类型，再选择 JSON 或流解析。以增量 UTF-8 解码，兼容 LF / CRLF，缓存未完成行和未闭合事件，按空行分帧；一次读取可能包含零到多帧。`seq` 在单条流中从 1 连续递增，重复序号忽略，序号缺口、身份不符、格式损坏或未收到 `done` 就断开时停止拼接并查快照。断开不等于成功，也不能直接认定生成失败。首版不做事件重放。Markdown 禁用原始 HTML，链接及来源只允许安全的 HTTP/HTTPS 地址。

### 3.5 统一错误处理与验收

开流前返回对应 HTTP 状态及 `application/json`，结构如下。开流后不变更 HTTP 状态，若仍能写流且终态已保存，则通过 `done.error` 返回同形的内层对象；无法确认落库或连接已断时不伪造终态，按快照恢复。`trace_id` 是服务端排查标识，不同于生成请求标识。`retryable` 只表示可在条件恢复后由用户重试，不授权自动重复生成。

```json
{"error":{"code":"GENERATION_ACTIVE","message":"本会话仍在回答，请先停止或等待结束。","retryable":false,"trace_id":"demo-42"}}
```

| HTTP（开流前） | 错误码 | 客户端处理 |
| --- | --- | --- |
| 400 / 422 | `INVALID_CURSOR`、`VALIDATION_ERROR`、`UNSUPPORTED_MODE`、`INPUT_TOO_LONG` | 重置游标或提示修正字段、模式和长度。 |
| 401 / 403 | `INVALID_CREDENTIALS`、`AUTH_REQUIRED`、`ORIGIN_DENIED` | 登录失败统一提示；登录失效清空私有视图并重新登录；来源异常拒绝请求。 |
| 404 | `NOT_FOUND` | 资源不存在或不可见，刷新当前账号的列表，不披露归属。 |
| 409 | `USERNAME_TAKEN`、`REQUEST_ID_CONFLICT`、`GENERATION_ACTIVE`、`NOT_LAST_TURN` | 分别提示更换用户名、核对原请求、等待或停止、刷新最后一轮。 |
| 429 | `RATE_LIMITED` | 根据 `Retry-After` 提示等待，不自动发起生成。 |
| 500 / 502 / 503 / 504 | `INTERNAL_ERROR`、`UPSTREAM_ERROR`、`MODEL_UNAVAILABLE`、`UPSTREAM_TIMEOUT` | 展示脱敏提示和追踪标识，先查原请求状态，再允许手动重试。 |

**实施验收：** 两个测试账号互访会话、消息、引用、生成快照和停止操作均不可越权；相同请求重复提交仅调用一次模型，不同内容复用标识被拒绝；测试中文跨字节分块、同块多帧、代码围栏、重复帧、缺帧、无终帧断流；覆盖搜索失败、无公开摘要、停止与完成竞争、刷新恢复、主动重生成和退出后旧流迟到。框架的 SSE 写出、取消与代理行为在实现前核对实际版本，在第 14 步联调，不把协议示例当作已运行的接口。

## 4. 变更验收标准

| 范围 | 最低检查要求 |
| --- | --- |
| 规格与计划 | 两份文件互相引用正确，步骤、授权规则和当前状态一致，不含真实敏感信息。 |
| React | 类型与代码检查、相关组件测试、构建，以及可复现的交互验收。 |
| FastAPI | 代码、接口与服务测试，覆盖未登录和跨账号访问被拒绝。 |
| MySQL | 在隔离测试库验证迁移，说明已有数据影响与恢复方案。 |
| SSE 与 AI | 验证分块边界、正常结束、停止、中断和失败，区分模拟测试与真实联调。 |
| 端到端 | 验证关键流程、错误提示，以及前端开关与后端实际行为的一致性。 |

## 5. 本地工程入口（第 08–09 步，前后端连接已验证）

正式前端入口是 `frontend/src/main.tsx`，不是 `prototype.html`。当前 React 启动页仅检查 `GET /api/v1/health` 是否返回 `{"status":"ok"}`。该路由验证进程存活，不代表登录、数据库或模型已就绪。前端开发服务把 `/api` 转发至 `127.0.0.1:8000`。

以下是 Windows Git Bash 下从项目根目录执行的首次安装步骤。实测环境：Python 3.13.12、Node.js 26.15.0、npm 11.21.3。`frontend/package-lock.json` 和 `backend/constraints-dev.lock` 记录本次安装版本，后者针对本机 Windows 开发环境。

```bash
npm --prefix frontend ci
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -c backend/constraints-dev.lock -e './backend[dev]'
bash scripts/check.sh 09-local
```

另开两个终端，各自从项目根目录运行一条命令：

```bash
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
npm --prefix frontend run dev
```

在浏览器访问 `http://127.0.0.1:5173`，确认后端状态。停止后端并点击重新检测，应显示未连接；重新启动并再次检测，应恢复已连接。启动页无需 `.env`。后续数据库操作需按 `.env.example` 配置本地 `.env`，不要使用示例口令。

`09-local` 只做 Git 策略、本地前端检查、后端测试和离线迁移 SQL 验证。`09` 还会对环境变量 `TEST_DATABASE_URL` 指向的专用空库 `student_chat_test` 执行升级、回退、再升级；此命令会改动表结构，只能在获批的、可丢弃的本地测试库运行。应用启动不会自动迁移。
