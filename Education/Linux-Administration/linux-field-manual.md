# Linux field manual

## Routine health check — read-only

```bash
hostnamectl
cat /etc/os-release
uptime
free -h
df -hT
lsblk -f
systemctl --failed
journalctl -b -p warning..alert -n 100 --no-pager
```

These commands summarize identity, load, memory, filesystem capacity, attached storage, failed units, and recent warnings. A warning is a clue, not a diagnosis. Check the time window, repeatability, and related service or kernel messages before changing anything.

## Package maintenance

```bash
sudo apt update
apt list --upgradable
sudo apt upgrade
```

Review the package list and proposed changes. Save work before kernel, bootloader, graphics, or desktop updates. Check whether a reboot is requested with:

```bash
test -e /var/run/reboot-required && cat /var/run/reboot-required
```

After an update, check `systemctl --failed`, `df -hT`, and the service you rely on. Do not use `apt autoremove`, `apt purge`, `apt full-upgrade`, or release-upgrade commands as routine cleanup; inspect their proposed removals and dependencies first.

## systemd service workflow

Inspect a service and its recent logs:

```bash
systemctl status SERVICE.service --no-pager
systemctl is-enabled SERVICE.service
journalctl -u SERVICE.service -b -n 100 --no-pager
```

For user services, add `--user` to both `systemctl` and `journalctl`. Useful system-level actions, only after reading status and logs:

```bash
sudo systemctl restart SERVICE.service
sudo systemctl enable SERVICE.service
sudo systemctl disable --now SERVICE.service
```

`enable` changes future boot behavior. `disable --now` changes boot behavior and stops the service. Check the unit file before editing it; after a unit-file change run `sudo systemctl daemon-reload`, then inspect status. Prefer application configuration or a systemd drop-in over editing a vendor unit in `/usr/lib/systemd/system`.

## Logs and boot diagnosis

```bash
journalctl -b -p err --no-pager
journalctl -k -b --no-pager | tail -100
journalctl --list-boots
journalctl -b -1 -p warning --no-pager
```

`-b` selects a boot; `-b -1` selects the previous boot. `-u` selects a unit, `-k` selects kernel messages, `-p` filters by severity, `-n` limits lines, and `--since` narrows the time range. Logs can contain usernames, device identifiers, network addresses, or private paths; inspect before sharing them.

## Disk space

```bash
df -hT
sudo du -xhd1 / 2>/dev/null | sort -h
journalctl --disk-usage
```

Start with the filesystem reported by `df`; then look for the largest directories on that filesystem. The `-x` option keeps `du` on one filesystem. Do not delete from `/var`, `/usr`, or another system directory by guesswork. Package caches can be cleaned with APT, but understand the effect first. A full root filesystem can prevent logs, updates, databases, and desktop applications from working.

## Network and SSH

```bash
ip -brief address
ip route
resolvectl status
ss -lntup
systemctl status ssh.service tailscaled.service --no-pager
```

`ss -lntup` lists listening TCP/UDP sockets; verify each listener belongs to a service you intend to run. Validate an SSH server configuration before reloading it:

```bash
sudo sshd -t
```

Keep a working SSH session open while changing network or SSH configuration. Confirm a second session works before closing the first. Check the firewall before enabling or tightening it; preserve a rule for the actual SSH port and connection path. Do not paste private keys, passwords, or authentication tokens into notes or support messages.

## Users and software inventory

```bash
id
getent passwd
getent group sudo
sudo -l
apt list --installed
snap list
```

Review account purpose before changing groups or removing accounts. `sudo` grants administrative power; do not add users to it as a troubleshooting shortcut. Prefer Ubuntu packages from the configured repositories. Inspect a third-party repository and its signing key before adding it.

## File copy and backup basics

For ordinary Linux-to-Linux copies, `rsync -a` preserves directory structure, timestamps, and symlinks. For a portable backup archive, `tar -cpf backup.tar folder/` stores Linux metadata inside a single file. FAT/exFAT filesystems do not represent Linux ownership, permission bits, or symbolic links in the same way as ext4, so an archive is useful when those attributes matter.

Create and check a checksum for an important archive:

```bash
sha256sum backup.tar > backup.tar.sha256
sha256sum -c backup.tar.sha256
```

A checksum proves that the file matches the checksum record; it does not prove that the backup contains the right files or that a restore will work. Periodically extract a small sample into a temporary directory and open it.
