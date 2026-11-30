#!/usr/bin/env python3

# Copyright 2026 Fellipe Lima
# SPDX-License-Identifier: Apache-2.0

from pathlib import Path
import json
import hashlib
from datetime import datetime, timezone

SCHEMA_VERSION = 1
BASE_URL = "https://img.felima.dev"
ROOT = Path(__file__).resolve().parent.parent
IMAGES_DIR = ROOT / "images"
VEHICLES_DIR = IMAGES_DIR / "vehicles"
OUTPUT_PATH = ROOT / "manifest.json"

ANGLES = [
    "front_34",
    "rear_34",
    "side",
    "front",
    "rear",
    "interior_cockpit",
    "interior_steering_wheel",
    "interior_seats",
    "trunk",
    "frunk",
    "engine_bay",
]

def get_sha8(file_path):
    raw_bytes = file_path.read_bytes()
    full_hash = hashlib.sha256(raw_bytes).hexdigest()
    return full_hash[:8]

def load_credits(credits_file):
    return json.loads(credits_file.read_text(encoding="utf-8"))

def angle_position(photo):
    return ANGLES.index(photo["angle"])

def build_thumb(gen_dir):
    thumb = gen_dir / "thumb" / "front_34.webp"
    return {
        "angle": thumb.stem,
        "path": thumb.relative_to(IMAGES_DIR).as_posix(),
        "sha256": get_sha8(thumb)
    }
        
def build_photos(gen_dir, credits_data):
    photos = []

    for image in (gen_dir / "full").glob("*.webp"):
        angle = image.stem
        credit = credits_data[angle]

        photos.append({
            "angle": angle,
            "path": image.relative_to(IMAGES_DIR).as_posix(),
            "sha256": get_sha8(image),
            "author": credit["author"],
            "license": credit["license"],
            "license_url": credit["license_url"],
            "source_url": credit["source_url"],
        })
    
    photos.sort(key=angle_position)
    return photos

def build_vehicles():
    vehicles = {}

    for gen_dir in VEHICLES_DIR.glob("*/*/*"):
        gen_id = gen_dir.name
        credits_data = load_credits(gen_dir / "credits.json")

        vehicles[gen_id] = {
            "thumb": build_thumb(gen_dir),
            "photos": build_photos(gen_dir, credits_data),
            "packs": {},
        }

    return vehicles

def main():
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest = {
        "schema_version": SCHEMA_VERSION,
        "generated_at": generated_at,
        "base_url": BASE_URL,
        "vehicles": build_vehicles(),
        "engines": {},
        "platforms": {}
    }

    json_text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    OUTPUT_PATH.write_text(json_text, encoding="utf-8")
    print(f"Manifest generated at {OUTPUT_PATH}")

if __name__ == "__main__":
    main()