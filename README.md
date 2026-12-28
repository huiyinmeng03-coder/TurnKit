<h1 align="center">TurnKit</h1>
<p align="center">by Huiyin · 回音工作室</p>
<p align="center">Delete individual messages, batch delete or rewind turns in local Codex chats on Windows.</p>
<p align="center"><a href="https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.9-beta-fix1"><strong>Download v0.6.9 Beta · Fix 1</strong></a> · <a href="README.zh-CN.md">简体中文</a> · <a href="https://github.com/huiyinmeng03-coder/TurnKit/issues">Issues</a></p>

**Windows x64 · GPL-3.0-only · Five interface languages**

## What's new in v0.6.9 Beta · Fix 1

- **Delete an interactive question.** Some questions with options previously failed to match their stored message ID. TurnKit checks the ID, options and delivery receipt. Your answer stays by default and may quote the question. Select the linked answer explicitly to remove it too.
- **Review related messages.** After you delete a progress update, another one may take its place. The preview labels progress updates, final replies and questions. Expand **Review other messages** to include additional verified items. They start unchecked. Adding items opens a final review of the full selection. TurnKit reports the count after verifying deletion.
- **Scope.** This fix supports an identifiable single question. Individual questions in a multi-question group and system notices such as usage limits are unsupported.

The safeguards from v0.6.9 remain in place. TurnKit stops if another writer is active, preserves identifiable late tool events from other turns and tries to return to the chat unless you navigate away.

> **Deleting messages after context compaction**  v0.6.9 blocks deletion of messages that predate the most recent Codex context compaction. If a batch includes any such message, the entire batch stops. Select only messages sent after the latest compaction. Segmented history also blocks Delete and Select. Back up important chats first.

> **Windows 11 has not been tested on hardware or in a VM.** This independent beta edits local history. Back up important chats and try it on a disposable conversation first.

<p align="center"><img src="docs/images/controls.png" alt="Four controls below each prompt and reply" width="780"></p>

## Choose what to remove

| Control | Result |
| --- | --- |
| Rewind | Remove the selected turn and all later turns. |
| Delete | Remove one supported message, including its attached images. Keep later turns. |
| Trim after | Keep the selected turn and remove all later turns. |
| Select | Preview and remove up to 50 messages in one chat. |

Rewind and Trim after use the native history operation without a TurnKit backup. They do not reverse file edits or commands. Delete and Select can remove the first or last message, a whole turn or all messages. Emptying a turn also removes its tool history. The sidebar title may remain. Quotes in other messages, original image files and saved memories may remain.

## Before and after

**Selected** · The Python answer and the Git question are marked in green. The action bar shows two selected messages.

<p align="center"><img src="docs/images/selection.png" alt="Two messages selected across turns" width="780"></p>

**After deletion** · The Python question and Git answer remain in their original order. The GitHub exchange is untouched. Remaining questions and answers may no longer form pairs.

<p align="center"><img src="docs/images/result.png" alt="Remaining messages after the two selected entries were removed" width="780"></p>

## Run on Windows

1. Download the unsigned **TurnKit-0.6.9-beta-fix1.exe** from [Releases](https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.9-beta-fix1). Check its SHA-256 against the published checksum. Python is only needed to run from source.
2. Quit Codex completely, including its system tray process. Open TurnKit to launch Codex.
3. Open an idle local conversation. Check the selection preview before deleting. Do not edit the same chat from multiple windows.
4. Use the teal **T** tray icon to change languages or open backups. Controls support English, Chinese, Japanese, Korean and Spanish. Some diagnostics use English or Chinese.

<p align="center"><img src="docs/images/languages.png" alt="Windows tray language menu from v0.6.4" width="540"></p>

*Language menu shown in v0.6.4.*

To disable TurnKit, close Codex and launch it normally. Exiting through the tray removes the controls. The pipe process stays idle until Codex closes.

## Compatibility

| Environment | Evidence |
| --- | --- |
| Windows 10 Pro x64, build 19044 | Packaged self-test passed. Tests used synthetic chats, a local Codex backend and a simulated desktop UI. |
| Windows 11 x64 | Intended target. **No Windows 11 device or VM test yet.** |
| Windows ARM64, 32-bit Windows, macOS, Linux | No supported build in this release. |
| Codex desktop 26.1218.6710.0 | Reference version. The author tested interactive questions and progress updates on the local Fix 1 build. |

Requires the Windows chatgpt-desktop.exe app alias. Controls require a matching local thread. Cloud ChatGPT conversations are unsupported. Single-message edits support recognized paginated history under 128 MiB. Internal interfaces and database formats can change with Codex updates.

Run the optional self-test in PowerShell from the download directory. It uses temporary records and a simulated page in headless Edge, independently of the real chat history.

~~~powershell
.\TurnKit-0.6.9-beta-fix1.exe --check-windows
~~~

## Privacy and recovery

TurnKit uses a local debugging pipe to load its controls. This grants extensive access to the desktop app. Review the source and only run builds you trust. The launcher does not need a separate API key.

Delete and Select replace the archived JSONL file and update its SQLite index before restoring the chat. The matching display event and model history entry are removed. Other references and summaries may remain. A brief chat unavailable screen may appear. If a saved edit is not visible, restart Codex before retrying. After an interruption, restart TurnKit and check archived chats. The recovery journal only restores a file when it can verify the original index and file hashes. If a conflict remains, stop editing and preserve the recovery files.

Each successful Delete or Select edit keeps a snapshot of the pre-edit chat file. Later messages go to the active history. Closing Codex does not append them to that snapshot. Backups in `%USERPROFILE%\.codex\turnkit-recovery` (or the configured CODEX_HOME) contain private data. At startup, managed backups expire after seven days. Above 500 MiB, the oldest are removed first. The latest 24 hours, legacy backups, altered copies and pending recovery files are exempt from size pruning. **Never attach chat files, databases, backups or credentials to an issue.** Include Windows and Codex versions and steps using a disposable chat.

## Build and test

Use Python 3.13 x64 on Windows. Run these commands in the source directory.

~~~powershell
python -m pip install pyinstaller==6.22.2 pywin32==312
python test_safety.py
python test_images.py
python test_late.py
python test_tray.py
python test_ui.py
python -m PyInstaller --onefile --windowed --name TurnKit-0.6.9-beta-fix1 --icon turnkit.ico --add-data "turnkit.js;." --add-data "turnkit.ico;." --add-data "pywin32-LICENSE.txt;." start.py
~~~

For additional checks, run `node test_retry.cjs` with Node.js. The optional integration test `python test_backend.py <path-to-codex.exe>` uses a temporary Codex home, a loopback mock model and headless Edge. It requires a compatible Windows Codex app server. Run `test_question.py`, `test_question_pair.py` and `test_backend_extra.py` with the same argument to check question matching, linked answers and progress updates.

## License and credits

TurnKit is independent of OpenAI.

[GPL-3.0-only](LICENSE). See also the [pywin32 notices](pywin32-LICENSE.txt). Inspired by [DSH Message Recall](https://github.com/kyle123740/dsh-message-recall) and [Codex++](https://github.com/BigPizzaV3/CodexPlusPlus).
