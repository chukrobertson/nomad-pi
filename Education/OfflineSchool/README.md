# Offline School (Kolibri)

Offline School runs Kolibri 0.19.5 on the Raspberry Pi 4 as an on-demand user
service on loopback `http://127.0.0.1:8082/`. Live state lives on the SSD, not
on the exFAT card.

## Content

- Channel: Khan Academy (English), version 14
  (`1ceff53605e55bef987d88e0908658c5`)
- Facility: Field School (informal preset, English)
- 1,620 available exercises, 1,003 topics, 2,339 available local files
  (451,610,040 bytes; no videos)
- Spot check: `Add within 10`
  (`1bbb548367bd586797ef3849d8941831`) has 20 Perseus items, m-of-n 5/7
  mastery, `input-number` widgets, and bundled images.
- Login help for the local administrator is in
  `Education/OfflineSchool/LOGIN.txt` (mode 0600, ignored by git).

## Files

Tracked source in this directory:

- `offline-school.service` — user unit, started on demand, `KOLIBRI_HOME` on
  the SSD, `127.0.0.1:8082`, `UMask=0077`, `Nice=5`
- `offline-school.py` — Zenity launcher: Open school / Stop school and free
  memory, then `xdg-open http://127.0.0.1:8082/`
- `local.nomad.offline-school.desktop` — desktop entry pointing at the launcher

Live on the SSD:

- `Education/OfflineSchool/data/` — live `KOLIBRI_HOME` (SQLite DBs, content,
  runtime logs; ignored by git)
- `Education/OfflineSchool/LOGIN.txt` — local login help (mode 0600; ignored)

Portable card copy under `/srv/nomad/Nomad/Education/`:

- `OfflineSchool/data/` — verified snapshot of the Kolibri home
- `OfflineSchool/import/` — card-only import staging copy (duplicate content
  DB plus extra PNGs not marked available; not copied to the SSD)
- `khan-academy-english-20261122/` — full 15 GB Khan archive with videos

## Package and service setup (installed 2026-12-20)

Kolibri 0.19.5 is installed system-wide (`0.19.5-0ubuntu1`) from the cached
package
`~/SharedArchive/Projects/OnePlus/archives/phone-library-20261211/phone-files/kolibri_0.19.5-0ubuntu1_all.deb`
with preseeded settings so no `kolibri` system account was created. The
packaged boot-time `kolibri.service` is **disabled** so no server starts at
boot; it previously failed harmlessly because the `kolibri` account does not
exist, and it is not used. No `~/.kolibri` home remains.

Reinstall / repair reference (requires interactive root):

```bash
sudo debconf-set-selections <<'EOF'
kolibri kolibri/init boolean false
kolibri kolibri/user string pichvk
EOF
sudo dpkg -i /home/pichvk/SharedArchive/Projects/OnePlus/archives/phone-library-20261211/phone-files/kolibri_0.19.5-0ubuntu1_all.deb
sudo systemctl disable --now kolibri.service
```

Install the on-demand user service and desktop launcher from this directory:

```bash
install -m 0644 offline-school.service ~/.config/systemd/user/
install -m 0644 local.nomad.offline-school.desktop ~/.local/share/applications/
systemctl --user daemon-reload
update-desktop-database ~/.local/share/applications
```

The user service is intentionally not enabled at boot and is left stopped
until needed. The desktop menu entry **Offline School** opens it, waits up to
2 minutes for HTTP 200 on `127.0.0.1:8082`, and opens the browser; choosing
**Stop school and free memory** stops the service.

## Verification (2026-12-20)

- Installed `/usr/bin/kolibri --version` reports `0.19.5`.
- User service runs as `pichvk`, `Nice=5`, `Umask=0077`; only `127.0.0.1:8082`
  (web) and `127.0.0.1:8083` (zipcontent) listen; no LAN exposure.
- HTTP checks: public info 200, channel API returns Khan Academy (English) v14
  with 1,620 resources, exercise node API returns `Add within 10`, Perseus
  asset serves 899,926 bytes, PNG serves 17,087 bytes with expected headers,
  login page 200.
- Launcher Open path starts the service and calls
  `xdg-open http://127.0.0.1:8082/` (~29 s cold start); Stop path stops in
  ~3 s and frees ports 8082/8083 cleanly.
- SQLite DBs are stored only on the SSD; the card snapshot stayed untouched.

## Useful commands

```bash
systemctl --user start offline-school.service
systemctl --user stop offline-school.service
systemctl --user status offline-school.service
journalctl --user -u offline-school.service -n 50 --no-pager
curl -s http://127.0.0.1:8082/api/public/info/
curl -s 'http://127.0.0.1:8082/api/content/channel/?available=true'
```
