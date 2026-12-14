# SpringMonkey Hermes 使用入口

日常使用打开 [Hermes WebApp](https://smapp.briconbric.com)，用现有Nous账号登录。在Message框输入中文任务，按Enter发送。新会话使用你在模型设置中选择的聊天默认模型。原[管理控制台](https://sm.briconbric.com/chat?profile=default)保留。

WebApp的Bots栏中，右键Hermes，选择Open Screen可观看远端桌面。Take over接管鼠标和键盘，Hand back交回；人工持有控制权时Agent的浏览器及computer_use会被拒绝。桌面dock有Terminal和Browser入口，初次空桌面可先打开Browser。使用共用工作区的机器人遇到官网登录时，优先用 Hermes 原生安全弹窗收集登录凭据或受支持的验证码。弹窗不可用、表单不兼容、站点要求本人操作或用户主动要求时，再通过 Bot Screen 接管。请在弹窗或官网登录页输入凭据。

你在会话中明确授权后，Bot 应在该任务范围内直接继续。工具弹出审批卡时，按钮只处理当前等待的调用。遇到阻塞，Bot 应说明具体是工具报错、站点要求本人操作，还是哪项授权仍缺失。

Microsoft Authenticator 数字匹配时，Bot 可在私聊中告诉本人当前微软官网登录页显示的匹配数字，由本人在手机上核对并批准。邮件、短信和验证器生成的一次性验证码继续走安全输入流程。

Bobuy 的实测通过原生弹窗登录，从商家维护进入分类树管理，只读查询成功。该机器人用原生技能工具将流程保存为工作区的 `bobuy-admin`，并回读验证。

可以直接输入：

> 帮我检索 Hermes Agent 的官方文档，整理适合初学者的功能说明，附来源链接，保存成 /workspace/Hermes入门.md。

需要 DeepSeek、Qwen 同时给参考时，使用 `/moa 你的任务`，最终判断和工具调用由 `gpt-6.1-sol` 负责。辅助任务保持自动选择，Discord 未接入。

WebApp的New session开始新任务，Sessions继续历史；右侧Files浏览成果，聊天中的文件卡片可预览和下载。`/workspace`对应SpringMonkey的`/srv/hermes-pilot/workspace`。已实测等待60秒期间关页后继续并产出文件；单次运行预算7200秒，进程崩溃后的外部操作恢复需按任务状态处理。

WebApp当前显示亮色界面，Open settings可调整界面。原Dashboard左下角调色盘可选主题，已保存 `Nous Blue`；Dashboard与WebApp的界面设置分别保存。

底部持续 `retrying` 表示聊天服务连接尚未成功；可把该状态反馈给管理员。管理页能够打开、模型名称显示正确，各自只能证明对应部分工作，完整聊天还需要成功收发一次消息。

此入口为可信单人管理员界面，管理操作与 CLI 的权限不同，勿向其他用户共享登录会话。当前仍有官方移动端布局限制，首次建议在电脑浏览器使用。

依据：[官方 Dashboard 说明](https://hermes-agent.nousresearch.com/docs/user-guide/features/web-dashboard)，[MoA 说明](https://hermes-agent.nousresearch.com/docs/user-guide/features/mixture-of-agents)。

## 后台模型

在新会话中说「把 SteamWorks 报表交给后台查」，Hermes 可以通过原生委派选择日常路由。例行报表、查询和整理默认使用 `routine` 对应的 `gpt-6.1-terra`。需要后台做复杂分析时，可以说「把这个复杂分析交给 Sol」，让 Hermes 选 `complex`。聊天会话自己调用工具时仍使用该会话的模型。已经打开的旧会话可新建会话来加载新的委派工具定义。

未单独指定模型的 Hermes 原生定时任务跟随 `cron.model`，当前为 Terra。需要用 Sol 的定时任务可在该任务上单独指定模型。路由变更本身不创建计划任务。

官方 Advanced Delegation 使用 [审核过的固定提交](https://github.com/NousResearch/hermes-official-plugins/tree/13b2c1c9c8204bf333df240b2aacf98c3e6250b7/advanced-delegation)。部署路径为 `/srv/hermes-pilot/data/plugins/advanced-delegation`，配置见仓库的 `pilot-config.json`。两个路由复用现有兼容网关及其环境变量。模型、鉴权和 MoA 配置各自独立。

回滚时，从 `/srv/hermes-pilot/background-routing-rollback/config.yaml` 恢复本次涉及的委派、插件启用、命名供应商、工具集和 cron 模型字段，然后通过 Hermes 控制套接字重新加载插件。只恢复本次变更的字段可保留后来用户对聊天默认值的调整。

部署验收确认 Hermes 在热加载后发现官方插件。`delegate_task` 省略路由时返回 `model_map/routine`，SteamWorks 报表由 Terra 子会话真实读取，五个指定数值和页面一致。Sol 复杂路由与 Terra 定时任务路由已用原生解析器核对；本次只有报表委派实际调用模型。安装依据为用户要求独立配置后台路由，聊天和 MoA 模型字段保留原值。

## 新机器人继承模型连接

创建机器人时可从主档案复制静态模型密钥。模型要和供应商一同选择。`gpt-6.1-terra` 使用 `springmonkey-background` 的兼容网关，`springmonkey-deepseek` 用于 DeepSeek 模型。只有已经选对的供应商和模型组合才能作为可用的继承配置。

运行中的命名机器人读取该档案自己的凭据范围。容器里已有某个密钥，只能说明主进程或管理员调用可以用它。给已有机器人补配置时，把已有推理密钥写入该档案的私有 `.env`，在配置中保留环境变量引用。新机器人从已设置的主档案创建时可选复制密钥。避免在聊天、日志或仓库中存放密钥原文。

## WebApp 朗读

主 Bot 和 Bobuy 的「朗读」由 Hermes 服务端调用 CCNODE 的 IndexTTS。语音设置为 `indextts-2.5`、`narrator`，每段最多 500 字符，PCM 采样率为 22,050 Hz。语音配置复用各档案已有的网关凭据环境变量。主 Bot 的设置在 `/srv/hermes-pilot/policy/config.yaml`，Bobuy 的设置在 `/srv/hermes-pilot/data/profiles/bobuy/config.yaml`。如需撤销变更，从宿主机私有回滚目录 `/srv/hermes-pilot/indextts-config-rollback` 仅恢复受影响的 TTS 配置。

## 跨会话续接任务

多步任务在 `/workspace/task-state` 按 Bot 和任务保留简短检查点，记录进度、待确认事项及下一步。新会话或压缩失败后，Bot 先读取对应检查点，缺失的细节再用原生 `session_search` 查本 Bot 的旧会话。稳定的偏好和长期事实用原生 `memory` 保存。检查点不存凭据和私有正文。恢复时先确认上次操作的结果，避免重复提交。

本地 Qwen3.8 27B 只用于简短、常规的兜底。复杂分析、长上下文和多步工具任务遇到该回退时，Bot 保存已核实进度并暂停，等有足够能力的模型再续接。以上为工作区规则，网关回退配置保持现状。

新会话启动时载入共用工作区规则和已保存的原生记忆。继续同一会话时，可用 `hermes sessions refresh-prompts --session <ID>`（命名 Bot 加 `-p <profile>`）让下一轮重建系统提示，保留聊天历史。任务检查点在写入后即可读取，Bot 按需查找，既有任务需要有可读的检查点或可查的旧会话。

## Bot Screen 的默认浏览器

SpringMonkey 的 Hermes 容器使用 Microsoft Edge 稳定版。主 Bot、Bobuy 和新建 Bot 的默认浏览器由 Edge 镜像和工作区配置指定，每个 Bot 的 `edge-browser-profile` 独立保存。首次在 Edge 使用某个网站时可能需要重新登录。原 Chromium 配置目录与 Hermes 凭据库保留在原处。

WebApp 容器加载专用 Edge 安全策略。Edge 启动入口确保浏览器沙箱始终开启。主 Bot 与 Bobuy 沿用各自的 Edge 登录目录。该策略只用于 WebApp 容器，宿主机与独立 CLI 容器的策略维持原样。

如果单个页面卡住，先在 Bot Screen 重新打开该标签页。关闭整个 Edge 实例并重开后，Hermes 在下次浏览器操作前核验新的调试连接并切换工具进程。使用原 Bot 的 Edge 登录目录。恢复任务时，请从上一个已核实步骤继续。
