---
name: archive-from-ubuntu
description: Move files or folders from the home directory to a backup drive, keeping their full path under a dated folder, verify the copy by checksum, and delete the originals only after the user approves, to free disk space. Use only when the user asks to archive, back up and remove, or move files to the backup drive.
argument-hint: "<path or glob>... [--to <backup root>]"
disable-model-invocation: true
---

# Archive from Ubuntu

Request: <request>$ARGUMENTS</request>

If the tags above hold an unfilled placeholder, take the request from the user's message.

Move files or directories from the user's home folder to a backup drive. The copy goes under a dated folder and keeps the full source path. The originals are deleted only after the copy is verified and the user approves.

Needs `rsync`, and GNU `coreutils` as on Ubuntu.

## Settings

- **Sources:** the paths or globs in the request. They must be inside the user's home folder (`$HOME`). Refuse `$HOME` itself, `/`, and anything outside home. If the user insists on a path outside home, ask them to confirm it by name.
- **Backup root:** the folder after `--to` in the request, otherwise the `BACKUP_ROOT` environment variable, otherwise ask. Never guess a drive.
- **Date folder:** `date +%Y%m%d`, for example `20260605`.

## Destination layout

```
<backup root>/<YYYYMMDD>/<full source path>
```

For example, `$HOME/code/projects/foo` is copied to `<backup root>/20260605/home/<user>/code/projects/foo`.

## Steps

### 1. Check the drive

```bash
findmnt -T "<backup root>"
df -h "<backup root>"
for p in "$HOME" "<backup root>"; do findmnt -no SOURCE,FSTYPE -T "$p"; lsblk -no PKNAME "$(findmnt -no SOURCE -T "$p")"; done
```

The last command prints each path's parent disk (blank for a tmpfs or network mount).

- **Not mounted, or the root does not exist:** do not mount or repair anything yet. Show `lsblk -f` and `findmnt`, tell the user what you see, and propose the exact command for the situation (a `mount` command for the right device, and for an NTFS volume that was not shut down cleanly, `ntfsfix` before mounting). Wait for approval. Run only the commands the user approved, and nothing else with `sudo`.
- **Same physical disk as the source** (same parent disk, even if it is another partition), or a **memory-backed or temporary filesystem** (`tmpfs`, `ramfs`): a copy there neither protects the files nor survives a reboot. Tell the user and wait.
- **Not enough free space** for the sizes from step 2: tell the user and stop.

### 2. Expand globs and check sizes

```bash
ls -d <glob> 2>/dev/null
du -sh <path(s)>
```

Report the paths and sizes to the user before proceeding.

### 3. Copy with rsync

```bash
rsync -aR --info=progress2 <source(s)> "<backup root>/<YYYYMMDD>/"
```

`-R` recreates the full source path under the date folder, so no directories need creating first. Use a single `rsync` call for several sources. Large copies take minutes: allow a long timeout or run it in the background.

### 4. Verify by checksum

```bash
rsync -aRcn --itemize-changes <source(s)> "<backup root>/<YYYYMMDD>/"
```

This dry run compares file contents. **No output means the copy is identical.** Any output line is a difference: do not delete anything, and report it. Matching `du` sizes are not enough.

### 5. Confirm deletion with the user

Show exactly which paths will be deleted and wait for a yes. Ask every time, even if the user approved a deletion before.

### 6. Delete the originals

```bash
rm -rf -- <verified source(s)>
```

Only the paths that were copied and verified. Never widen a glob at this step.

### 7. Report freed space

```bash
df -h "$HOME"
```

## Common mistakes

- **Skipping the checksum check** and trusting sizes.
- **Deleting before the user says yes.**
- **Mounting or repairing a drive unasked.** Propose, then wait.
- **A backup root on the same disk as the source.**
- **Forgetting the drive may not survive a reboot.** Check the mount every time.
