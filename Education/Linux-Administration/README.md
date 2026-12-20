# Linux administration and Pi maintenance

Offline learning notes for the Nomad library. The practical examples are tailored to the Pi 4 running Ubuntu 26.04 ARM64 and booting from its SSD. They were prepared on 2026-12-19. Verify live state before applying a command: addresses, free space, device names, packages, and service status change over time.

## Start here

1. Follow [the learning path](learning-path.md) in order.
2. Use [the Linux field manual](linux-field-manual.md) for routine administration.
3. Use [the Pi maintenance guide](pi-maintenance.md) for this specific system and its Nomad SD card.
4. See [official references](references.md) for the current Ubuntu and Raspberry Pi documentation.
5. Use [Pi hardware references](hardware/README.md) for offline board documents.

Commands are marked **inspect** when they only read state and **change** when they alter the system. Read the whole command and review its output before approving a change. Never copy a device name such as `/dev/sda` from an old note into a format or partition command: Linux device names can change between boots.
