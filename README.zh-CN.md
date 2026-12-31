<h1 align="center">TurnKit</h1>
<p align="center">回音工作室出品</p>
<p align="center">Windows 版 Codex 本地会话管理 · 单条删除、批量删除与对话撤回</p>
<p align="center"><a href="https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.9-batch-rc6"><strong>查看发布与下载</strong></a> · <a href="README.md">English</a> · <a href="https://github.com/huiyinmeng03-coder/TurnKit/issues">反馈问题</a></p>

**Windows x64 · GPL-3.0-only · 五种界面语言**

## 0.6.9 Batch RC6 · 选择启动方式

| 想做什么 | 打开什么 |
| --- | --- |
| 直接用删除工具 | `TurnKit.exe`。不加载影片，不等待片头。 |
| 启动时播放《引月》 | `TurnKit-引月.exe`。先启动同目录的核心，再播放 19 秒片头。播放时片头保持置顶。点击、Esc、空格或回车可跳过，M 切换静音。 |
| 只看影片 | 打开包内的 `引月开场动画.mp4`，或单独下载 `TurnKit-Yinyue.mp4`。无需运行程序，macOS 和手机可用兼容播放器观看。 |

两个入口共用一个核心，任选其一。影片缺失、损坏、无法解码或播放停滞时，核心仍可使用。带动画入口需要 Windows 的 .NET Framework 和媒体组件。若该入口无法运行，直接打开 `TurnKit.exe`。

**选择删除范围**　单删或多选时可以一并删除所选轮次中折叠在“用时”里的助手进度，默认不勾选，未选的最终回复保留。展开“查看其他消息”可逐条核对。交互提问的关联回答默认保留，可能引用原问题。确认前请检查总数，若显示超过 50 条，请减少选择，后台会拦截超额写入。

> **上下文压缩后的删除限制**　如果 Codex 在所选消息之后压缩过上下文，v0.6.9 会停止删除该消息。多选时，只要包含这类消息，整批都不会删除。可以只选择最近一次压缩之后的消息。若会话历史已分段，单删和多选也会停止。请先备份重要聊天。

> **Windows 11 x64 兼容性尚未验证通过。** 这是独立开发的测试版，会修改本地聊天记录。请先备份重要内容，在不重要的聊天里试用。

<p align="center"><img src="docs/images/controls.png" alt="英文界面下，提问和回答下方都有四个操作按钮" width="780"></p>

## 四个按钮，怎么选？

| 按钮 | 删除范围 |
| --- | --- |
| 删除单条 · Delete | 只删所选消息及其附图，保留后面的对话。 |
| 多选 · Select | 在同一聊天中跨轮选择最多 50 条，核对后一次删除。 |
| 撤回本轮 · Rewind | 从当前轮开始，连同后面所有轮次一起删除。 |
| 删此后 · Trim after | 保留当前整轮，只移除后面的轮次。 |

**单删和多选**可以选首条、末条或整轮。删空一轮时，该轮的工具记录也会移除。即使清空全部轮次，侧栏仍可能保留聊天标题。**撤回本轮和删此后**不生成 TurnKit 备份。所有操作都不会撤销已经执行的命令或文件修改。

## 跨两轮删除，其他消息原样保留

**选择时**　图中绿色勾选的是 Python 的回答和 Git 的提问。底部显示已选 2 条。

<p align="center"><img src="docs/images/selection.png" alt="跨轮选中两条消息，底部显示 Delete selected · 2" width="780"></p>

**删除后**　Python 的提问和 Git 的回答都还在，后面的 GitHub 问答也保留了。原来的问答可能不再成对。

<p align="center"><img src="docs/images/result.png" alt="删除后的消息按原顺序保留" width="780"></p>

## 开始使用

1. 从[发布页](https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.9-batch-rc6)选择与本说明同版的 `TurnKit-0.6.9-batch-rc6-windows-x64.zip`。两个程序均未签名。用 PowerShell 的 `Get-FileHash -Algorithm SHA256 .\TurnKit-0.6.9-batch-rc6-windows-x64.zip` 对照 `SHA256SUMS.txt`，一致后完整解压到新目录。无需安装 Python。
2. 从托盘完全退出 Codex 和旧版 TurnKit，再打开上表中的一个入口。使用空闲的本地会话，核对预览后再确认。请勿同时编辑同一聊天。
3. 点击 Windows 右下角的绿色 **T** 图标切换语言或打开备份目录。默认跟随 Windows，支持中文、英语、日语、韩语和西班牙语。

<p align="center"><img src="docs/images/languages.png" alt="托盘菜单及五种语言选项，截图来自 v0.6.4" width="540"></p>

*托盘截图来自 v0.6.4，展示语言选择方式。*

## 兼容性和已知限制

- Windows 10 专业版 x64（19044）通过打包自测。Windows 11 x64 兼容性尚未验证通过。Windows ARM64、32 位 Windows、macOS 和 Linux 暂无受支持的删除工具。参考 Codex 桌面版本为 26.1218.6710.0。
- 需要可用的 `chatgpt-desktop.exe` 执行别名。仅支持可核对的本地分页聊天，文件需小于 128 MiB。云端 ChatGPT 会话不支持。客户端升级可能导致功能不可用。
- 删除时会临时归档并恢复聊天，偶尔会短暂显示“聊天不可用”。若提示已写入但界面没更新，先重启 Codex 核对，避免重复删除。
- 若要停用，完全退出 Codex 后从原图标启动。单独退出托盘菜单时，连接进程会等 Codex 关闭后再结束。

## 隐私与备份

TurnKit 通过本地调试管道加载界面，拥有较高的应用访问权限。请仅使用可信来源。单删和多选会替换聊天文件并更新 SQLite 索引。不要在多个窗口同时编辑。异常中断时请保留备份，重新启动并检查已归档聊天。自动恢复仅适用于校验通过的情况。

单删与多选每次写入都会保留一份删除前的会话文件。后续聊天写入当前记录，关闭应用不会追加到旧备份。备份含原文，默认保存在 `%USERPROFILE%\.codex\turnkit-recovery`，也会跟随自定义 CODEX_HOME。启动时清理满 7 天的新版托管备份，超过 500 MiB 时优先清理较早的文件。最近 24 小时、旧版、已修改或待恢复的备份可能保留。单删和多选会删除匹配的消息事件及模型历史条目。原始图片、摘要、其他消息中的引用和独立记忆仍可能存在。不保证模型遗忘，也无法保证清除所有副本或节省固定数量的 token。

[反馈问题](https://github.com/huiyinmeng03-coder/TurnKit/issues)时请附 Windows 与 Codex 版本及脱敏复现步骤，不要上传聊天、数据库、备份或凭证。构建步骤见[英文说明](README.md)。本项目与 OpenAI 无隶属关系，采用 [GPL-3.0-only](LICENSE)。另见 [pywin32 许可声明](pywin32-LICENSE.txt)。
