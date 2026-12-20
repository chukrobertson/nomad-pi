#!/usr/bin/env python3
"""Simple CoMaps MWM map label extractor.

Reads .mwm map files and prints the place-name strings found within.
Useful for getting a text-based overview of map content without
installing a dedicated GIS viewer.

The .mwm files are CoMaps binary maps (regional maps for Kentucky & Ohio).
A manifest.json describes each map with IDs, affiliations, and online CDN URLs.

Usage:
    python3 field_map_viewer.py

No third-party packages required — only stdlib (re, json, sys, pathlib).
"""

import json
import re
import sys
from pathlib import Path


def extract_mwm_labels(mwm_path: Path, max_strings: int = 30) -> list[str]:
    """Extract short null-terminated strings from a CoMaps MWM file.

    MWM files store map data as a succession of null-separated strings.
    We look for sequences of 3–100 non-null bytes followed by a null byte,
    then decode them as UTF-8 (replacing errors).  We keep only strings
    whose decoded length is 3–60 chars and that do not look like URLs.
    """
    data = mwm_path.read_bytes()
    all_strings = re.findall(rb"[^\x00]{3,100}(?=\x00)", data)

    labels: list[str] = []
    for s in all_strings[:max_strings]:
        try:
            d = s.decode("utf-8", errors="replace")
        except Exception:
            continue
        if not (3 <= len(d) <= 60):
            continue
        if d.startswith("http"):
            continue
        labels.append(d)
    return labels


def main() -> None:
    maps_dir = Path("/srv/nomad/Nomad/Maps/RegionalMaps/261105")
    manifest_path = maps_dir / "manifest.json"

    if not manifest_path.exists():
        print("❌ manifest.json not found at", maps_dir, file=sys.stderr)
        sys.exit(1)

    manifest = json.loads(manifest_path.read_text())

    print(f"CoMaps Map Viewer — {manifest.get('map_series', 'unknown series')}")
    print(f"Source: {manifest.get('source', 'unknown')}")
    print()

    files = manifest.get("files", [])
    if not files:
        print("⚠ No map entries in manifest.json")
        sys.exit(0)

    for file_info in files:
        mwm_file = maps_dir / file_info["file"]
        if not mwm_file.exists():
            print(f"🗺 {file_info['id']} ({', '.join(file_info.get('affiliations', []))})")
            print("   ⚠ MWM file not found on disk")
            continue

        labels = extract_mwm_labels(mwm_file, max_strings=25)
        affiliations = ", ".join(file_info.get("affiliations", []))

        print(f"🗺 {file_info['id']} ({affiliations})")
        if labels:
            # Deduplicate while preserving order
            seen = set()
            uniq = []
            for l in labels:
                if l not in seen:
                    seen.add(l)
                    uniq.append(l)
            print(f"   Labels: {', '.join(uniq)}")
        else:
            print("   (no short labels found — map contains raster/vector data)")
        print()


if __name__ == "__main__":
    main()