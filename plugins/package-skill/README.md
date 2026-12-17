# package-skill

A skill that turns a skill you built during a conversation into a distributable plugin: the portable `skills/<name>/` folder, thin manifests, a README, a licence and checks that it installs from a clean config folder. Nothing is published for you.

## Install

Claude Code:

```
/plugin marketplace add supersom/agent-skills
/plugin install package-skill@supersom-skills
```

Codex:

```
codex plugin marketplace add supersom/agent-skills
codex plugin add package-skill@supersom-skills
```

## Use

```
/package-skill:package-skill [skill name or path] [destination folder]
```

It asks which agents the package should support, shows the file list and waits for your approval before writing. If the destination is a shared repo with a root `.claude-plugin/marketplace.json`, the plugin goes in its `plugins/` folder and is added to that marketplace.

## Changes made on your machine

- Writes the package files into the destination you approve, and adds the plugin to a shared repo's marketplace file and README table.
- Runs `claude plugin` and `codex plugin` commands against temporary config folders, and may start a headless Claude Code session in a disposable folder.
- Only after asking: installs the plugin for you and moves the original skill folder to `retired-skills/` in the agent's config folder.
- It never commits, creates a remote or pushes.

## Limits

- It runs in Claude Code. Its steps use the `claude` and `codex` command line tools, so other agents are untried.
- The Codex steps were checked by installing a plugin from a local marketplace into a temporary `CODEX_HOME` (Codex 0.167.2). Installing from GitHub in Codex has not been tried.
- Needs `git` for the history of a standalone package.
- Tried on Linux. macOS and Windows are untested.

## Uninstall

```
/plugin uninstall package-skill@supersom-skills
```

For Codex: `codex plugin remove package-skill@supersom-skills`.
