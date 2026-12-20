# Maintaining this Raspberry Pi 4

## System baseline

Last documented baseline: Raspberry Pi 4 Model B Rev 1.1, Ubuntu 26.04.1 LTS, ARM64 (`aarch64`), 4 GB RAM. Ubuntu boots from the USB SSD; the Nomad microSD is a separate portable data volume and is not the boot device. The account is `pichvk`. SSH and Tailscale are the established remote access methods.

At the 2026-12-19 evening inspection, the 468 GB SSD root filesystem had about 58 GB free (it had been down to about 3.2 GB earlier that day before cleanup). Recheck `df -hT` before installing packages or building indexes; the value will change as the system is cleaned or updated.

## Nomad card

The Nomad microSD is exFAT, label `Nomad`, UUID `7B67-212C`. It is configured in `/etc/fstab` with `x-systemd.automount` at `/srv/nomad`. The files are under the card's `Nomad/` folder, so the card root is `/srv/nomad`, the Nomad tree is `/srv/nomad/Nomad`, and the Field Library source and data are under `/srv/nomad/Nomad/FieldLibrary/source`. On insertion, identify the card by label, UUID, filesystem, and size—not by an assumed `/dev/sdX` name:

```bash
lsblk -f
findmnt /srv/nomad
ls -la /srv/nomad/Nomad
```

The current `/etc/fstab` entry on this Pi is:

```text
UUID=7B67-212C /srv/nomad exfat defaults,noatime,uid=1000,gid=1000,umask=0022,nofail,x-systemd.automount,x-systemd.device-timeout=10s 0 0
```

If the card must be mounted manually (for example, on another system or if the fstab entry is missing), use a separate mount point such as `/mnt/nomad`:

```bash
sudo mkdir -p /mnt/nomad
sudo mount -t exfat UUID=7B67-212C /mnt/nomad
findmnt /mnt/nomad
ls -la /mnt/nomad/Nomad
```

To change startup mounting, first confirm the UUID with `lsblk -f`, back up `/etc/fstab`, edit the entry, then validate and test before rebooting:

```bash
sudo findmnt --verify --verbose
sudo systemctl daemon-reload
sudo mount -a
findmnt /srv/nomad
```

If the card is absent, `nofail` lets boot continue. The UUID in this note describes the current card; a future reformat changes it. Always confirm the live value.

exFAT makes the card easy to move among Linux, Windows, and macOS computers. It does not provide the Linux ownership, permissions, journaling, and symlink behavior expected by many live services. Use it for portable documents, maps, PDFs, and read-only content. Keep databases, app state, virtual environments, system configuration, and frequently changing logs on the SSD's ext4 filesystem. The full phone backup is stored as a tar file so its original Linux symlinks and metadata remain inside the archive.

Before removing the card, stop anything using it, flush writes, and unmount it:

```bash
sudo sync
sudo umount /srv/nomad
```

Do not pull the card while a file copy, database, or service is using it. If unmount reports `busy`, find the open process or directory and close it; do not force-unmount a writing filesystem.

## Monthly Pi check

```bash
hostnamectl
cat /etc/os-release
uptime
free -h
df -hT
lsblk -f
systemctl --failed
systemctl status ssh.service tailscaled.service --no-pager
```

If the touch display is in use, check actual taps and drags; a running driver or recovery service alone does not prove physical touch works. The touch recovery timer has a three-attempt-per-boot cap; inspect its logs rather than raising the cap blindly:

```bash
systemctl status pi-touch-recovery.timer --no-pager
sudo journalctl -u pi-touch-recovery.service -n 30 --no-pager
```

The Waveshare UPS percentage is a voltage-based estimate, not a fuel gauge or runtime estimate. Check recent samples and service status before relying on it:

```bash
systemctl --user status waveshare-ups waveshare-ups-indicator --no-pager
journalctl --user -u waveshare-ups -u waveshare-ups-indicator -n 50 --no-pager
pi-battery --json
```

A good status reading is not proof of a completed backup-power test.

## Pi hardware checks

Read-only checks:

```bash
lsusb
lsblk -f
ip -brief address
cat /sys/class/thermal/thermal_zone0/temp
```

The thermal file reports thousandths of a degree Celsius; divide by 1000. `gpioinfo -c gpiochip0` inspects GPIO lines when libgpiod tools are installed. GPIO Zero uses BCM numbering, not physical header-pin numbering. Never run output examples or wire a circuit from a text example alone; verify the pinout, voltage, and circuit before driving a line.

The Pi 4 has a limited shared USB power budget. If a USB device resets, disappears, or behaves intermittently, check its cable and power draw; a powered hub may be needed. Check the offline [Pi hardware references](hardware/README.md) and live documentation in [references](references.md) before changing power or boot settings. The included Pi 4 schematic is reduced, not a complete board-level repair drawing.

## Safe recovery order

1. Save current work and capture the exact error and time.
2. Run the read-only health check and inspect the relevant service/kernel logs.
3. Check disk space, power, cables, and whether the issue repeats.
4. Change one setting at a time and record the previous value.
5. Verify both the service status and the real hardware/user-facing behavior.
6. Keep a way back: a tested backup, a restore command, or local keyboard/display access.

Do not reboot, reset a bus, unbind a driver, change boot configuration, or edit firewall/SSH settings as a first diagnostic step. Use the Pi4 workspace's existing touch and UPS runbooks for those components; they record current limitations and guarded recovery procedures.
