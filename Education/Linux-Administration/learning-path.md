# Learning path: Linux system administration

This course is designed for short practice sessions on the Pi. Use a terminal logged in as the normal user. Most exercises are read-only; use `sudo` only when a lesson calls for an administrator action. Keep notes on what changed and how you verified it.

## 1. Shell and filesystem

Learn the prompt, current directory, paths, hidden files, pipes, and help pages.

Practice:

```bash
pwd
ls -lah
cd /etc
less os-release
man ls
command -v systemctl
```

Understand the common directories: `/etc` is configuration, `/home` contains user data, `/var` holds changing data such as logs and caches, `/usr` contains installed programs, `/run` is temporary runtime state, and `/mnt` or `/media` are common mount locations. Use `find` for targeted searches and `less` to read long output. A leading `/` means an absolute path; `~` means the current user's home directory.

## 2. Users, groups, and permissions

Inspect ownership and permissions before changing them:

```bash
id
getent passwd pichvk
ls -ld /home/pichvk
namei -l /path/to/file
```

Read permission bits as owner, group, and other. Directories need execute permission to be traversed. Use `sudo` for a specific administrator command; avoid working as root for ordinary tasks. Do not use `chmod -R 777` to solve access problems. Diagnose the owner, group, mount options, and the smallest required permission instead.

## 3. Packages and updates

APT manages Ubuntu's `.deb` packages. First refresh package metadata, then review available changes, then upgrade interactively:

```bash
sudo apt update
apt list --upgradable
sudo apt upgrade
```

Read the proposed package changes before confirming. `apt upgrade` handles ordinary package upgrades. A release upgrade is a different operation; do not run `do-release-upgrade` as a routine update. Be especially careful with `full-upgrade`/`dist-upgrade`, which can remove packages to resolve dependencies. See the official package-management guide in [references](references.md).

## 4. Processes, services, and logs

A process is a running program. A systemd unit can start, stop, and supervise a process. Inspect before restarting:

```bash
systemctl --failed
systemctl status ssh.service --no-pager
systemctl is-enabled ssh.service
journalctl -u ssh.service -n 50 --no-pager
```

For a user service, use `systemctl --user` and `journalctl --user`. `restart` interrupts a service; use it only when needed. Do not disable an unfamiliar unit just because it appears in a failed list. Read the unit description and recent logs first.

## 5. Storage and filesystems

Learn the difference between a physical disk, a partition, a filesystem, and a mount point:

```bash
lsblk -f
df -hT
findmnt
sudo blkid
```

`lsblk` describes devices; `df` reports space in mounted filesystems; `findmnt` shows where a filesystem is attached. A filesystem is available to ordinary paths only after it is mounted. See [the Pi maintenance guide](pi-maintenance.md) before mounting the Nomad card.

## 6. Networking and remote access

Inspect addresses, routes, DNS, and listeners:

```bash
ip -brief address
ip route
resolvectl status
ss -lntup
```

Use SSH for remote shell access. Keep an existing session open while changing SSH or firewall settings, and verify a second login before closing it. Never expose a new service publicly just to make it easier to reach; prefer the existing trusted LAN or Tailscale path.

## 7. Backups and recovery

A backup is useful only if it is readable and its contents can be identified. Keep at least one copy separate from the device being backed up. For a small personal data folder, learn `rsync`; for a portable archive that must preserve Linux symlinks and permissions, learn `tar`. Verify important copies with SHA-256 checksums. Practice restoring a sample file into a temporary folder, not over the live system.

## 8. Capstone: monthly health review

Run the read-only checklist in [the Linux field manual](linux-field-manual.md). Record the date, free space, failed units, update count, and backup date. Investigate changes rather than applying broad cleanup commands automatically.
