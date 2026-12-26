# TurnKit

[简体中文](README.zh-CN.md) · [Download v0.6.2 Beta](https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.2-beta) · [Report a bug](https://github.com/huiyinmeng03-coder/TurnKit/issues)

TurnKit adds four controls below messages in local Codex chats on Windows. Remove a stray screenshot, select several messages, or rewind a conversation without sending a new prompt. TurnKit is an independent project and has no affiliation with OpenAI.

> [!WARNING]
> **First public beta. Windows 11 has not been tested on a physical device.** Start with a disposable chat. TurnKit modifies local history, and some operations cannot be undone. Back up important conversations first.

## Choose what to remove

| Control | Result |
| --- | --- |
| Rewind | Remove the selected turn and all later turns. |
| Delete | Remove one supported message, including its attached images. Keep later turns. |
| Trim after | Keep the selected turn and remove all later turns. |
| Select | Preview and remove up to 50 messages in one chat. |

Rewind and Trim after use the native history operation without a TurnKit backup. They do not reverse file edits or commands. Delete and Select require at least one message to remain in each affected turn and preserve the first prompt. Quotes in other messages, original image files and saved memories may remain.

## Run on Windows

1. Download the unsigned **TurnKit-0.6.2-beta.exe** from [Releases](https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.2-beta). Check its SHA-256 against the published checksum. Python is only needed to run from source.
2. Quit Codex completely, including its system tray process. Open TurnKit to launch Codex.
3. Open an idle local conversation. Check the selection preview before deleting. Do not edit the same chat from multiple windows.
4. Use the teal **T** tray icon to change languages or open backups. Controls support English, Chinese, Japanese, Korean and Spanish. Some diagnostics use English or Chinese.

To disable TurnKit, close Codex and launch it normally. Exiting through the tray removes the controls. The pipe process stays idle until Codex closes.

## Compatibility

| Environment | Evidence |
| --- | --- |
| Windows 10 Pro x64, build 19044 | Packaged self-test passed. Local history edits were tested on an isolated copy with a simulated UI. |
| Windows 11 x64 | Intended target. **No Windows 11 device or VM test yet.** |
| Windows ARM64, 32-bit Windows, macOS, Linux | No supported build in this release. |
| Codex desktop 26.1218.6710.0 | Reference version. Full signed-in desktop workflow remains unverified. |

Requires the Windows chatgpt-desktop.exe app alias. Controls require a matching local thread. Cloud ChatGPT conversations are unsupported. Single-message edits support recognized paginated history under 128 MiB. Internal interfaces and database formats can change with Codex updates.

Run the optional self-test in PowerShell from the download directory. It uses temporary records and a simulated page in headless Edge, independently of the real chat history.

~~~powershell
.\TurnKit-0.6.2-beta.exe --check-windows
~~~

## Privacy and recovery

TurnKit uses a local debugging pipe to load its controls. This grants extensive access to the desktop app. Review the source and only run builds you trust. The launcher does not need a separate API key.

Delete and Select briefly archive and restore the chat, replace its JSONL file and rebuild its SQLite history index. These operations are separate. After an interruption, restart TurnKit and check archived chats. The recovery journal only restores a file when it can verify the original index and file hashes. If a conflict remains, stop editing and preserve the recovery files.

Backups in `%USERPROFILE%\.codex\turnkit-recovery` (or the configured CODEX_HOME) contain private data. At startup, managed backups expire after seven days. Above 500 MiB, the oldest are removed first. The latest 24 hours, legacy backups, altered copies and pending recovery files are exempt from size pruning. **Never attach chat files, databases, backups or credentials to an issue.** Include Windows and Codex versions and steps using a disposable chat.

## Build and test

Use Python 3.13 x64 on Windows. Run these commands in the source directory.

~~~powershell
python -m pip install pyinstaller==6.22.2 pywin32==312
python test_safety.py
python test_images.py
python test_tray.py
python test_ui.py
python -m PyInstaller --onefile --windowed --name TurnKit-0.6.2-beta --icon turnkit.ico --add-data "turnkit.js;." --add-data "turnkit.ico;." --add-data "pywin32-LICENSE.txt;." start.py
~~~

## License and credits

[GPL-3.0-only](LICENSE). See also the [pywin32 notices](pywin32-LICENSE.txt). Inspired by [DSH Message Recall](https://github.com/kyle123740/dsh-message-recall) and [Codex++](https://github.com/BigPizzaV3/CodexPlusPlus).
