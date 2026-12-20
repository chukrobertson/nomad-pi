# Official references

This offline handbook was checked against the following primary sources on 2026-12-19. The local notes summarize common operating steps; use the online pages for release-specific changes when the Pi has internet access.

## Ubuntu

- [Ubuntu Server documentation](https://ubuntu.com/server/docs/) — tutorials, networking, security, software, storage, and administration. It currently documents Ubuntu 26.04 LTS and notes that some pages will move to Ubuntu OS documentation in 2027.
- [Manage packages with APT](https://ubuntu.com/server/docs/how-to/software/package-management/) — update package lists, install/remove packages, and review automatic updates.
- [Automatic updates](https://ubuntu.com/server/docs/how-to/software/automatic-updates/) — unattended security updates and configuration.
- [Systemd overview](https://ubuntu.com/os/docs/latest/explanation/system-management/system-services/systemd-overview/) — unit and service concepts.
- [System logging](https://ubuntu.com/os/docs/latest/how-to/system-management/system-services/system-logging/) — journal, `journalctl`, persistent logs, and log rotation.
- [Networking](https://ubuntu.com/server/docs/how-to/networking/) and [network configuration](https://ubuntu.com/server/docs/configuring-networks/) — network tools, Netplan, and configuration.
- [OpenSSH server](https://ubuntu.com/server/docs/service-openssh/) — SSH server configuration.
- [Security suggestions](https://ubuntu.com/server/docs/explanation/security/security_suggestions/) — updates, least privilege, firewall, and remote access.
- Local manual pages: `man apt`, `man systemctl`, `man journalctl`, `man fstab`, `man mount`, and `man sshd_config`.

## Raspberry Pi

- [Raspberry Pi computer hardware](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html) — model identification, USB behavior, and board hardware.
- [Raspberry Pi configuration](https://www.raspberrypi.com/documentation/computers/configuration.html) — boot and configuration mechanisms.
- [Raspberry Pi 4 product information portal](https://pip.raspberrypi.com/categories/545-raspberry-pi-4-model-b) — product brief, datasheet, and reduced schematic. Raspberry Pi publishes a reduced schematic, not a complete board-level schematic.
- [Raspberry Pi 4 specifications](https://www.raspberrypi.com/products/raspberry-pi-4-model-b/specifications/) — connectors, power, storage, and hardware specifications.

## Pi-specific local runbooks

The Nomad card also carries the project's checked operational notes in `FieldLibrary/source` and the original phone backup. The PC workspace contains the installation and maintenance records for the Pi's UPS monitor, touchscreen recovery, SSH/Tailscale, and development setup. Use those records alongside these general references; they describe this particular installation and explicitly mark unresolved hardware issues.

## Offline Raspberry Pi PDFs

The `hardware/` folder in this directory contains the Raspberry Pi 4 datasheet, reduced schematic, and BCM2711 peripheral reference for offline reading. The reduced schematic is not a complete board-level schematic.
