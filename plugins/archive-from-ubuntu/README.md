# archive-from-ubuntu

A skill that moves files or folders from your home folder to a backup drive to free disk space. The copy keeps the full source path under a dated folder, is verified by checksum, and the originals are deleted only after you approve.

**This skill deletes files.** It only starts when you type the command, and it asks before it deletes.

## Install

Claude Code:

```
/plugin marketplace add supersom/agent-skills
/plugin install archive-from-ubuntu@supersom-skills
```

Codex:

```
codex plugin marketplace add supersom/agent-skills
codex plugin add archive-from-ubuntu@supersom-skills
```

For another agent, copy `skills/archive-from-ubuntu/` into its skills folder.

## Use

```
/archive-from-ubuntu:archive-from-ubuntu <path or glob>... [--to <backup root>]
```

Set `BACKUP_ROOT` in your shell profile, for example `export BACKUP_ROOT=/media/me/BackupDrive/laptop`, to leave out `--to`. With neither, it asks.

What happens: it checks the drive, reports sizes, copies with `rsync -aR` into `<backup root>/<YYYYMMDD>/<full path>`, compares contents with `rsync --checksum --dry-run`, shows what it will delete, waits for your yes, deletes the verified originals and reports free space.

## Changes made on your machine

- Writes copies under the backup root.
- After your approval, deletes the original files with `rm -rf`. This cannot be undone except from the backup.
- If the drive is not mounted, it only proposes `mount` or `ntfsfix` commands, and runs them, with `sudo`, only after you approve each one.
- No network calls.

## Limits

- Needs `rsync` and GNU coreutils. Written for Ubuntu, tried on Ubuntu 26.04 with Claude Code 2.1.351. Other agents and other systems are untested.
- It refuses paths outside your home folder unless you confirm them by name.
- It cannot tell a drive that is healthy from one that is failing. Keep another copy of anything you cannot lose.

## Uninstall

```
/plugin uninstall archive-from-ubuntu@supersom-skills
```

For Codex: `codex plugin remove archive-from-ubuntu@supersom-skills`.
