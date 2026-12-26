<h1 align="center">TurnKit</h1>
<p align="center">回音工作室出品</p>
<p align="center">Windows 版 Codex 本地会话管理 · 单条删除、批量删除与对话撤回</p>
<p align="center"><a href="https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.6-beta"><strong>下载 v0.6.6 Beta</strong></a> · <a href="README.md">English</a> · <a href="https://github.com/huiyinmeng03-coder/TurnKit/issues">反馈问题</a></p>

> [!WARNING]
> **v0.6.6 Beta 已知风险，请暂停使用「删除单条」和「多选」删除。**
> 曾发现删除后继续聊天时，新消息被写入旧备份，导致当前会话可能缺失后续内容。请先独立备份重要会话。若发现消息缺失，请暂停在该会话中发送或删除消息，保留现有记录和 TurnKit 备份，避免覆盖或清理。反馈时请勿公开私人聊天记录。
>
> 「撤回本轮」和「删此后」会移除整轮历史，操作后可能出现分段存储，部分按钮可能不可用。删除原消息后，压缩摘要或保留的上下文中仍可能存在相关内容。

**Windows x64 · GPL-3.0-only · 五种界面语言**

> **Windows 11 尚未实机测试。** 这是独立开发的测试版，会修改本地聊天记录。请先备份重要内容，在不重要的聊天里试用。

**v0.6.6** 支持跨压缩点删除原消息，摘要仍会保留，模型可能继续使用其中的信息。回退记录核对一致时可删除更早的消息。临时归档后会尝试自动返回原聊天。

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

1. 从[发布页](https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.6-beta)下载 **TurnKit-0.6.6-beta.exe**。程序未签名，建议对照发布页的 SHA-256 校验。运行无需 Python。
2. 从系统托盘完全退出 Codex，再双击 TurnKit。打开空闲的本地会话，核对预览后再确认。
3. 点击 Windows 右下角的绿色 **T** 图标切换语言或打开备份目录。默认跟随 Windows，支持中文、英语、日语、韩语和西班牙语。

<p align="center"><img src="docs/images/languages.png" alt="托盘菜单及五种语言选项，截图来自 v0.6.4" width="540"></p>

*托盘截图来自 v0.6.4，展示语言选择方式。*

## 兼容性和已知限制

- Windows 10 专业版 x64（19044）通过打包自测。Windows 11 x64 尚未实机或虚拟机验证。参考 Codex 桌面版本为 26.1218.6710.0。
- 需要可用的 `chatgpt-desktop.exe` 执行别名。仅支持可核对的本地分页聊天，文件需小于 128 MiB。云端 ChatGPT 会话不支持。客户端升级可能导致功能不可用。
- 删除时会临时归档并恢复聊天，偶尔会短暂显示“聊天不可用”。若提示已写入但界面没更新，先重启 Codex 核对，避免重复删除。
- 若要停用，完全退出 Codex 后从原图标启动。单独退出托盘菜单时，连接进程会等 Codex 关闭后再结束。

## 隐私与备份

TurnKit 通过本地调试管道加载界面，拥有较高的应用访问权限。请仅使用可信来源。单删和多选会替换聊天文件并更新 SQLite 索引。不要在多个窗口同时编辑。异常中断时请保留备份，重新启动并检查已归档聊天。自动恢复仅适用于校验通过的情况。

备份含原文，默认保存在 `%USERPROFILE%\.codex	urnkit-recovery`，也会跟随自定义 CODEX_HOME。启动时清理满 7 天的新版托管备份，超过 500 MiB 时优先清理较早的文件。最近 24 小时、旧版、已修改或待恢复的备份可能保留。原始图片、其他消息中的引用和独立记忆仍可能存在。

[反馈问题](https://github.com/huiyinmeng03-coder/TurnKit/issues)时请附 Windows 与 Codex 版本及脱敏复现步骤，不要上传聊天、数据库、备份或凭证。构建步骤见[英文说明](README.md)。本项目与 OpenAI 无隶属关系，采用 [GPL-3.0-only](LICENSE)。另见 [pywin32 许可声明](pywin32-LICENSE.txt)。
