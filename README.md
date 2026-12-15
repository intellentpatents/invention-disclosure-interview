# Invention Disclosure Interview

**Don't ask AI to write your patent. Ask it to document your invention.**

Ask an AI for a patent application and it will write one, filling the gaps in what you told it with details you never gave it. A better use is to have it interview you: what you built, how it works, what failed along the way, what else would work. The result is a thorough record you can hand to a patent practitioner, or use as input to AI yourself.

This is a skill, a set of instructions your AI tool follows, that runs that interview. It presses vague answers ("faster", "more reliable") until they become facts and numbers, then writes everything up. It's free, for anyone, for any purpose.

Here is part of the [fictional sample](tests/fixtures/sample_irrigation_valve_memo.md):

> **Prototype Challenges Overcome**
>
> - The first prototype ran one long cleaning pulse. It lifted the diaphragm but did not crack the scale. Short pulses at 5 Hz did, because the diaphragm strikes the seat each time.
> - An EPDM diaphragm swelled after a few weeks with liquid fertilizer in the line and stopped sealing. Changing to fluorosilicone stopped the swelling.

## Pick your tool

| Your tool | How to set it up | Tested by us |
|---|---|---|
| Claude app (web or desktop) | [Upload the ZIP](#claude-app) | Not yet |
| Claude Code | [Install the folder](#coding-agents) | Yes, on Windows, December 2026 |
| Codex | [Install the folder](#coding-agents) | Yes, on Windows, December 2026 |
| Gemini CLI | [Install the folder](#coding-agents) | No |
| Cursor | [Install the folder](#coding-agents) | No |
| GitHub Copilot in VS Code | [Install the folder](#coding-agents) | No |
| Gemini app | [Upload the ZIP](#gemini-app) | No |
| ChatGPT Business, Enterprise, Healthcare or Edu | [Upload the ZIP](#chatgpt) | No |
| ChatGPT Free or Plus | [Paste the prompt](#any-other-chat-app) | Not yet |
| Any other chat app | [Paste the prompt](#any-other-chat-app) | No |

Where the last column says "No", the steps come from that tool's own documentation, checked in December 2026, and were not tested by us. The macOS and Linux commands below have not been run on those systems. Menus move, so follow the linked page if it disagrees.

The ZIP is here: **[invention-disclosure-interview.zip](https://github.com/intellentpatents/invention-disclosure-interview/releases/latest/download/invention-disclosure-interview.zip)**

### Claude app

1. Turn on code execution: **Settings > Capabilities > Code execution and file creation**. On Team and Enterprise plans, an owner controls this.
2. Open **Plugins** in the sidebar, choose **Add**, then **Upload plugin**, and select the ZIP. If your sidebar says **Customize** instead, go to **Customize > Skills**, choose **+**, then **Create skill**, then **Upload a skill**.
3. Start a new conversation and say "Help me document my invention."

[Claude's documentation](https://support.claude.com/en/articles/12512180-using-skills-in-claude)

### Coding agents

Each agent loads skills from its own folder. Find your agent's first line here, and use it in place of the first line of the commands below. The commands as written are for Codex, Gemini CLI and Cursor.

| Agent | First line on Windows | First line on macOS or Linux |
|---|---|---|
| Claude Code | `$skills = "$HOME\.claude\skills"` | `skills="$HOME/.claude/skills"` |
| Codex, Gemini CLI, Cursor | `$skills = "$HOME\.agents\skills"` | `skills="$HOME/.agents/skills"` |
| GitHub Copilot in VS Code | `$skills = "$HOME\.copilot\skills"` | `skills="$HOME/.copilot/skills"` |

**Windows (PowerShell)**

```powershell
$skills = "$HOME\.agents\skills"
$zip = "$env:TEMP\invention-disclosure-interview.zip"
New-Item -ItemType Directory -Force $skills | Out-Null
Invoke-WebRequest "https://github.com/intellentpatents/invention-disclosure-interview/releases/latest/download/invention-disclosure-interview.zip" -OutFile $zip
Expand-Archive $zip $skills -Force
```

**macOS or Linux**

```bash
skills="$HOME/.agents/skills"
zip="$(mktemp -d)/invention-disclosure-interview.zip"
mkdir -p "$skills"
curl -fL "https://github.com/intellentpatents/invention-disclosure-interview/releases/latest/download/invention-disclosure-interview.zip" -o "$zip"
unzip -o "$zip" -d "$skills"
```

Documentation: [Claude Code](https://code.claude.com/docs/en/skills), [Codex](https://learn.chatgpt.com/docs/build-skills), [Gemini CLI](https://geminicli.com/docs/cli/skills/), [Cursor](https://cursor.com/docs/skills), [VS Code](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference).

Or ask your agent to do it:

```text
Install the skill from https://github.com/intellentpatents/invention-disclosure-interview for this tool. Copy its invention-disclosure-interview folder into my personal skills folder, show me where you put it, and don't change anything else.
```

Then start a new session in an empty folder and say "Help me document my invention." Your files go in a `disclosure-output` folder there, which git is told to ignore.

### Gemini app

1. At [gemini.google.com](https://gemini.google.com), open **Customize**, then **Skills**.
2. Choose **Create**, then **Upload**, and select the ZIP.
3. Review it, choose **Create**, then start a new chat and say "Help me document my invention."

We have not confirmed that the Gemini app runs the scripts that make the Word and PDF files. If it doesn't, you still get the memo. [Google's documentation](https://support.google.com/gemini?p=b_ws_skills)

### ChatGPT

Skills can be uploaded on Business, Enterprise, Healthcare and Edu plans, if the workspace allows it. On other plans, [paste the prompt](#any-other-chat-app) instead.

1. Open **Plugins** in the sidebar and choose the **Skills** tab.
2. Choose **Add**, then **Upload from your computer**, and select the ZIP.
3. Start a new chat and say "Help me document my invention."

[OpenAI's documentation](https://help.openai.com/en/articles/20001066)

### Any other chat app

1. Open [chat/interview-prompt.md](chat/interview-prompt.md) and use the download or copy button at the top of the file.
2. Start a new conversation, then attach the file or paste its text. If you attach it, add "Follow these instructions."
3. The interview starts. When it ends, copy the memo somewhere safe.

The prompt is long, about 28,000 characters, so it won't fit in some apps' saved-instructions box. Use it in the conversation itself.

## What you get

| File | What it is | Skill | Pasted prompt |
|---|---|---|---|
| `.md` | The memo, in plain prose | Yes | Yes, in the chat |
| `.docx` | The same memo as an editable Word document | Yes | No |
| `.pdf` | The same memo as a PDF | Yes | No |
| `.json` | The same facts as structured data, for software or AI | Yes | No |

The Word, PDF and JSON files need a tool that can run Python 3.9 or later. Nothing else has to be installed. The PDF matches the Word document if you have LibreOffice, or Word on Windows. Otherwise it is a plain version of the same text.

The memo covers the problem, what exists now, how the invention works, its parts, what is different, what failed, materials and ranges, alternatives, drawings, and key dates. It ends with a list of what is still unknown.

## Your data

- **It goes to your AI provider.** What you type, and the files it makes, are handled by the company behind the tool you use, under your own account and its settings.
- **Check the training setting first.** Some accounts let the provider use conversations for training. Look at yours before you type anything confidential. If you're unsure whether a tool is suitable for your invention, ask your patent professional before you start.
- **It does not come to us.** Nothing is sent to, logged by, or collected for Intellent Patents.
- **Keep your invention out of GitHub.** Pull requests here are public. Please don't put details of your invention in one.

## What it does not do

It doesn't say whether your invention is patentable, new, or infringing. It doesn't tell you whether, when or how to file, or what a date or disclosure means for your rights. If you ask, it declines and adds your question to the open items for a patent professional.

It is documentation, not legal advice. Using it creates no attorney or agent relationship with Intellent Patents or with Ahmed Alhafidh.

## About Intellent Patents

[Intellent Patents](https://intellentpatents.com) is the patent practice of Ahmed Alhafidh, a USPTO-registered patent agent (Reg. No. 71158). Take your memo to whichever practitioner you like. If you'd like to talk to us, book a call through the website first, and please don't send invention details before we've run a conflict check.

## Changing it

The [MIT license](LICENSE) lets you use, change and share this, including commercially. To run the tests, with Python 3.10 or later:

```text
pip install -r requirements-dev.txt
python -m pytest
```

After editing the skill's reference files or `chat/opening.md`, run `python tools/build_chat_prompt.py`. To build the ZIP, run `python tools/build_skill.py`. The micro-entity income figure in `entity-status-reference.md` needs checking every year.
