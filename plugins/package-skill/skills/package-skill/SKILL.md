---
name: package-skill
description: Turn a skill built during a conversation into a distributable plugin for the agents you name, in a folder you choose.
argument-hint: "[skill name or path] [destination folder]"
disable-model-invocation: true
---

# Package a skill for sharing

Request: <request>$ARGUMENTS</request>

If the tags above hold an unfilled placeholder, take the request from the user's message.

The result is a plugin that works on a stranger's machine, holds nothing private, and becomes the source of the skill. Nothing gets published here.

Skills should run with any agent that reads the standard `skills/<name>/SKILL.md` folder. That folder is the core. Manifests are thin wrappers around it. Isolate anything only one agent provides (placeholders, frontmatter keys, environment variables, file formats), and state which agents the skill has been tried with. Never claim an agent you have not tried.

## Updating an existing package

If the skill already has a plugin folder (the destination holds `.claude-plugin/plugin.json`, or the agent's plugin list shows where it is read from), update it in place. Do not build a new one.

- Skip section 1's destination, licence and author questions. Keep what the package has, and ask only about what is missing.
- If the live changes were made outside the package, such as in the agent's own skills folder, show the differences and bring them in file by file.
- Raise the version in `plugin.json` if the change is not already covered by a new one: patch for fixes, minor for new behaviour.
- Recheck section 2's fixes against what changed, and bring the README and tests up to date.
- Run sections 3 and 4 in full, without `git init`. Skip section 5 if the package is already the source.
- In the report, say what changed since the last commit or release.

## 1. Settle what and where

- **Skill:** the one named in the request. Otherwise the one built in this conversation, or ask. It is usually in the agent's skills folder, but may be elsewhere. Read all of its files, and its devlog if there is one.
- **Destination:** the folder named in the request. If none was given, choose the most likely one: a folder that already holds plugins packaged earlier, or a shared repo with a root `.claude-plugin/marketplace.json`. Look at the agent's local marketplaces (`claude plugin marketplace list`, `codex plugin marketplace list`) and at the folders they point to. Suggest it if exactly one candidate stands out, and say why. If there are several, none, or you are unsure, ask and offer the candidates. Never write into an existing non-empty folder without the user's say-so. If the destination is a shared repo, meaning it holds a root `.claude-plugin/marketplace.json`, the plugin goes in `plugins/<name>/` there, and the repo's licence, owner and marketplace name are reused.
- **Agents:** ask which agents the result should support. Offer the ones you can test on this machine. Claude Code and Codex read the same `.claude-plugin/` manifests; for any other agent, the README tells people to copy the skill folder.
- **Licence and author:** unless a shared repo already set them, ask which licence, and what name to publish as. Never fill in the user's name or email yourself. If they want to decide later, leave both out and say the package is not ready to publish.

Show the file list and what you will change, and wait for approval.

## 2. Build

Copy files in one by one. Never copy the whole folder.

```
<dest>/
  .claude-plugin/plugin.json        name, version, description, author, license
  .claude-plugin/marketplace.json   name, owner, plugins: [{name, source: "./", description}]  (not in a shared repo)
  skills/<name>/SKILL.md            plus its scripts and references
  tests/                            for any script
  README.md, LICENSE, .gitignore
```

Fix whatever assumes the author's machine or conversation:

- Paths into the skill folder and argument handling: follow the placeholders reference in this skill's folder (the `references/placeholders.md` file next to this one). Read it before writing the packaged SKILL.md.
- Other absolute or home paths go, or become settings.
- Spell out context that was only in the conversation.
- List every dependency (interpreters, CLIs, MCP servers, accounts, operating system).
- Keep `disable-model-invocation` for anything with side effects.

The README covers install for each agent, use, **every change made on the user's machine** (files written, data kept, network calls), limits including what is untested or undocumented, and uninstall.

## 3. Keep private things out

Leave out devlogs, memory, transcripts, backups, secrets and test output. Then search the package for home paths, the user's name, email, session IDs, internal project names and keys, and read every file once more.

In a shared repo, add the plugin to the root `.claude-plugin/marketplace.json` and the root README table, with no marketplace file of its own. Elsewhere, give the package its own `marketplace.json` and a fresh history with `git init`. Commit, create a remote or push only when the user asks.

If the user keeps devlogs, the devlog of the packaged project goes where they keep them, never in the package. Otherwise skip it.

## 4. Prove it

Use a temporary config folder for every agent, never the real one, and never copy credentials into it.

1. Run the tests.
2. For Claude Code, run `claude plugin validate <dest>` and report its warnings. Then, with `CLAUDE_CONFIG_DIR` set to a new temporary folder, run `claude plugin marketplace add <dest>` and `claude plugin install <name>@<marketplace>`.
3. For Codex, with `CODEX_HOME` set to a new temporary folder, run `codex plugin marketplace add <dest>` and `codex plugin add <name>@<marketplace>`, and check the skill files arrived.
4. Run the command headless with `--plugin-dir <dest>` (Claude Code), with and without arguments, somewhere disposable. Tell the user first if a run would change anything real. Use a real run for any other agent only if the user agrees.

## 5. Make the package the source

Ask before this step. Install it for the user as anyone else would, then move the original skill folder to `retired-skills/` in the agent's config folder, so only one copy is live. Look for other copies of the skill's name in every folder an installed agent reads skills from (for example `~/.claude/skills`, `~/.agents/skills` and `~/.codex/skills`), and move those out too. A retired skill must not stay where an agent can load it, and `retired-skills/` itself must not be one of those folders. Move its devlog to where the user keeps devlogs.

The agent's plugin list shows where the plugin is read from. If that is not the source folder, the installed copy goes stale: after an edit, raise the version and update the plugin.

## Report

Where the package is, the command to type (plugins add a prefix, `/<name>:<name>` in Claude Code), what was tested on which agent and what was not, and what is left before publishing.
