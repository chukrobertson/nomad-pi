# Offline School (Kolibri)

Offline School runs Kolibri 0.19.5 on the Raspberry Pi 4 as an on-demand user
service on loopback `http://127.0.0.1:8082/`. Live state lives on the SSD, not
on the exFAT card.

## Content

- Channel: Khan Academy (English), version 14
  (`1ceff53605e55bef987d88e0908658c5`)
- Facility: Field School (informal preset, English)
- Full archive imported 2026-12-20: 3,900 available videos, 1,620 available
  exercises, 1,262 available topics, and 39,999 available local files
  (10,785,182,700 bytes, 10.04 GiB).
  - Available local files by type: 3,381 MP4, 30,278 WebVTT subtitles, 1,395
    Perseus items, and 4,945 PNG images. All 3,900 available videos have an
    available MP4, and all 1,620 available exercises have an available Perseus
    file.
  - 1,247 of 1,262 available topics have an available thumbnail (943 distinct
    PNG files); 15 topics, including the root, have no thumbnail.
- The card archive has 40,439 available local files. Its 440 extra files
  (31,884,146 bytes) are topic PNG thumbnails linked only to unavailable
  topics and are not needed by the live content.
- Spot check exercise: `Add within 10`
  (`1bbb548367bd586797ef3849d8941831`) has 20 Perseus items, m-of-n 5/7
  mastery, `input-number` widgets, and bundled images.
- Spot check video: `Counting with small numbers`
  (`4a789e3c5c0c5de99cbbf73d87b44ce8`) has 1 MP4 (336,974 bytes), 57 WebVTT
  subtitle files, and 1 PNG thumbnail.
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

- `OfflineSchool/data/` — verified exercise-only snapshot of the Kolibri home
  from before the full-video import (left unchanged)
- `OfflineSchool/import/` — card-only import staging copy (duplicate content
  DB plus extra PNGs not marked available; not copied to the SSD)
- `khan-academy-english-20261122/` — full 15 GB Khan archive with videos;
  source for the 2026-12-20 SSD import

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
- Full-video import: `kolibri manage importcontent --node_ids <3,900
  archive-available video IDs> disk 1ceff53605e55bef987d88e0908658c5
  /srv/nomad/Nomad/Education/khan-academy-english-20261122` ran with the
  service stopped and finished with `import rc=0` in about 10.5 minutes.
- SQLite integrity is `ok` for the main and channel databases; the channel DB
  SHA-256 matches the card archive
  (`337262f5e8e26061ed1a196e0cbe72ecd5da1e51bf7429ebf0492cfcb02814ac`).
- Live content: 3,900 available videos, 1,620 available exercises, 1,262
  available topics, 39,999 available local files (10,785,182,700 bytes). Every
  available local file exists with the expected size; every available video
  has an available MP4 and every available exercise has an available Perseus
  file.
- Topic thumbnails match the archive: 1,247 of 1,262 available topics have an
  available thumbnail (943 distinct files), and the same 15 topics have none,
  including the root.
- Account, facility, device settings, and progress rows match the pre-import
  backup; only content and content-cache tables changed.
- User service runs as `pichvk`, `Nice=5`, `Umask=0077`; only `127.0.0.1:8082`
  (web) and `127.0.0.1:8083` (zipcontent) listen, and the service is not
  reachable on the Pi's LAN address.
- HTTP checks: root redirects to the local login; public info and channel API
  return Khan Academy (English) v14; exercise and video node APIs return 200;
  exercise Perseus asset serves 899,926 bytes, PNG serves 17,087 bytes, video
  thumbnail serves 15,682 bytes, and a video MP4 byte-range request returns
  206.
- Cold start takes about 40 s with the full library; Stop shuts down cleanly
  and frees ports 8082/8083. The launcher Open/Stop paths were verified with
  fake Zenity/xdg-open, and the service is not enabled at boot.
- Live `data/` is mode 0700 with files mode 0600, `options.ini` is unchanged,
  and `LOGIN.txt` is mode 0600. Field Library's 39-test suite passes with the
  card mounted.

## Useful commands

```bash
systemctl --user start offline-school.service
systemctl --user stop offline-school.service
systemctl --user status offline-school.service
journalctl --user -u offline-school.service -n 50 --no-pager
curl -s http://127.0.0.1:8082/api/public/info/
curl -s 'http://127.0.0.1:8082/api/content/channel/?available=true'
curl -s http://127.0.0.1:8082/api/content/contentnode/4a789e3c5c0c5de99cbbf73d87b44ce8/
```
