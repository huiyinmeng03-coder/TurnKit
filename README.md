<h1 align="center">TurnKit</h1>
<p align="center">by Huiyin · 回音工作室</p>
<p align="center">Delete individual messages, batch delete or rewind turns in local Codex chats on Windows.</p>
<p align="center"><a href="https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.9-batch-rc6"><strong>Releases and downloads</strong></a> · <a href="README.zh-CN.md">简体中文</a> · <a href="https://github.com/huiyinmeng03-coder/TurnKit/issues">Issues</a></p>

**Windows x64 · GPL-3.0-only · Five interface languages**

## 0.6.9 Batch RC6 · Choose a launch mode

| Goal | Open |
| --- | --- |
| Use the tool immediately | `TurnKit.exe` starts without the film or a playback delay. |
| Watch the intro during startup | `TurnKit-引月.exe` starts the same core first, then plays the optional 19-second Yinyue intro above the opening Codex window. Click or press Esc, Space or Enter to skip. M toggles mute. |
| Watch only | Play `引月开场动画.mp4` in the ZIP or download `TurnKit-Yinyue.mp4` separately. It runs no TurnKit code. Compatible players on macOS and phones can play it. |

Choose one executable. Missing, damaged, undecodable or stalled video does not block the core. The optional launcher uses Windows .NET Framework and media components. If it cannot run, open `TurnKit.exe` directly.

**Review the selection.** Delete and Select can include folded assistant progress from the chosen turns. This option starts unchecked. Unselected final replies stay. Expand the review to select individual items. Answers to interactive questions stay by default and may quote the question. If the preview exceeds 50 messages, reduce the selection. The backend blocks oversized writes.

> **Deleting messages after context compaction**  v0.6.9 blocks deletion of messages that predate the most recent Codex context compaction. If a batch includes any such message, the entire batch stops. Select only messages sent after the latest compaction. Segmented history also blocks Delete and Select. Back up important chats first.

> **Windows 11 x64 compatibility has not been verified.** This independent beta edits local history. Back up important chats and try it on a disposable conversation first.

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

1. Look for the matching `TurnKit-0.6.9-batch-rc6-windows-x64.zip` on [Releases](https://github.com/huiyinmeng03-coder/TurnKit/releases/tag/v0.6.9-batch-rc6). Both executables are unsigned. Compare `Get-FileHash -Algorithm SHA256 .\TurnKit-0.6.9-batch-rc6-windows-x64.zip` with `SHA256SUMS.txt` before extracting the entire archive to a new folder. No Python installation is needed.
2. Quit Codex and any older TurnKit from the system tray. Open one of the two executables above.
3. Open an idle local conversation. Check the selection preview before deleting. Do not edit the same chat from multiple windows.
4. Use the teal **T** tray icon to change languages or open backups. Controls support English, Chinese, Japanese, Korean and Spanish. Some diagnostics use English or Chinese.

<p align="center"><img src="docs/images/languages.png" alt="Windows tray language menu from v0.6.4" width="540"></p>

*Language menu shown in v0.6.4.*

To disable TurnKit, close Codex and launch it normally. Exiting through the tray removes the controls. The pipe process stays idle until Codex closes.

## Compatibility

| Environment | Evidence |
| --- | --- |
| Windows 10 Pro x64, build 19044 | Packaged self-test passed. Tests used synthetic chats, a local Codex backend and a simulated desktop UI. |
| Windows 11 x64 | **Compatibility has not been verified.** |
| Windows ARM64, 32-bit Windows, macOS, Linux | No supported build in this release. |
| Codex desktop 26.1218.6710.0 | Reference version. Retest with disposable data after client updates. |

Requires the Windows chatgpt-desktop.exe app alias. Controls require a matching local thread. Cloud ChatGPT conversations are unsupported. Single-message edits support recognized paginated history under 128 MiB. Internal interfaces and database formats can change with Codex updates.

Run the optional self-test in PowerShell from the download directory. It uses temporary records and a simulated page in headless Edge, independently of the real chat history.

~~~powershell
.\TurnKit.exe --check-windows
~~~

## Privacy and recovery

TurnKit uses a local debugging pipe to load its controls. This grants extensive access to the desktop app. Review the source and only run builds you trust. The launcher does not need a separate API key.

Delete and Select replace the archived JSONL file and update its SQLite index before restoring the chat. The matching display event and model history entry are removed. Original images, references, summaries and independent memories may remain. Deletion does not guarantee model forgetting. A brief chat unavailable screen may appear. If a saved edit is not visible, restart Codex before retrying. After an interruption, restart TurnKit and check archived chats. The recovery journal only restores a file when it can verify the original index and file hashes. If a conflict remains, stop editing and preserve the recovery files.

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
python test_interleaved.py
python test_progress_rows.py
python portable/build.py .\dist-rc6 --movie .\引月开场动画.mp4
python portable/test_intro.py .\dist-rc6
~~~

Use a new output directory. Building the optional launcher requires the x64 .NET Framework C# compiler and WPF. The MP4 is a separate release asset. Omit `--movie` for a build without the video and skip the playback tests. The launcher verifies the matching core at startup. Rebuild both together if you change the core. The intro test compiles an isolated copy that starts the core with `--selftest` and exercises the player off-screen.

Run `node test_retry.cjs` to check archive retries. Integration tests use a dedicated temporary Codex home, a local mock model, a compatible Windows Codex app server and headless Edge. Run `python test_backend.py <path-to-codex.exe>` and repeat with `test_question.py`, `test_question_pair.py` and `test_backend_extra.py`. For `test_acceptance.py`, point TEMP, TMP and TURNKIT_TEST_ROOT at the same new, disposable directory before running with that argument.

## License and credits

TurnKit is independent of OpenAI.

[GPL-3.0-only](LICENSE). See also the [pywin32 notices](pywin32-LICENSE.txt). Inspired by [DSH Message Recall](https://github.com/kyle123740/dsh-message-recall) and [Codex++](https://github.com/BigPizzaV3/CodexPlusPlus).
