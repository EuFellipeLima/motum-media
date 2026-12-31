#!/usr/bin/env python3

# Copyright 2026 Fellipe Lima
# SPDX-License-Identifier: Apache-2.0

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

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
VALID_ANGLES = set(ANGLES)


def get_sha8(file_path: Path) -> str:
    full_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return full_hash[:8]


def load_credits(credits_file: Path, errors: list[str]) -> dict:
    if not credits_file.is_file():
        errors.append(f"Missing credits.json: {credits_file.relative_to(ROOT)}")
        return {}
    try:
        data = json.loads(credits_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {credits_file.relative_to(ROOT)}: {exc}")
        return {}
    if not isinstance(data, dict):
        errors.append(f"Expected JSON object in {credits_file.relative_to(ROOT)}")
        return {}
    return data


def angle_position(angle: str) -> int:
    return ANGLES.index(angle)


def build_thumb(gen_dir: Path, errors: list[str]) -> dict | None:
    thumb_dir = gen_dir / "thumb"
    if not thumb_dir.is_dir():
        return None

    for item in sorted(thumb_dir.iterdir()):
        if item.is_file() and item.suffix.lower() != ".webp":
            errors.append(f"Non-WebP file in thumb/: {item.relative_to(ROOT)}")

    preferred = thumb_dir / "front_34.webp"
    if preferred.is_file():
        thumb = preferred
    else:
        candidates = [
            p for p in thumb_dir.glob("*.webp") if p.stem in VALID_ANGLES
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda p: angle_position(p.stem))
        thumb = candidates[0]

    return {
        "angle": thumb.stem,
        "path": thumb.relative_to(IMAGES_DIR).as_posix(),
        "sha256": get_sha8(thumb),
    }


def build_photos(gen_dir: Path, credits_data: dict, errors: list[str]) -> list[dict]:
    full_dir = gen_dir / "full"
    if not full_dir.is_dir():
        errors.append(f"Missing full/ directory: {full_dir.relative_to(ROOT)}")
        return []

    photos = []
    seen_angles = set()

    for item in sorted(full_dir.iterdir()):
        if not item.is_file():
            continue
        if item.suffix.lower() != ".webp":
            errors.append(f"Non-WebP file in full/: {item.relative_to(ROOT)}")
            continue

        angle = item.stem
        if angle not in VALID_ANGLES:
            errors.append(
                f"Unknown angle '{angle}' in {item.relative_to(ROOT)} "
                f"(allowed: {', '.join(ANGLES)})"
            )
            continue

        seen_angles.add(angle)
        credit = credits_data.get(angle)
        if not isinstance(credit, dict):
            errors.append(
                f"Missing credit entry for angle '{angle}' in "
                f"{(gen_dir / 'credits.json').relative_to(ROOT)}"
            )
            continue

        author = credit.get("author")
        license_name = credit.get("license")
        if not author or not isinstance(author, str):
            errors.append(
                f"Missing or invalid 'author' for '{angle}' in "
                f"{(gen_dir / 'credits.json').relative_to(ROOT)}"
            )
            continue
        if not license_name or not isinstance(license_name, str):
            errors.append(
                f"Missing or invalid 'license' for '{angle}' in "
                f"{(gen_dir / 'credits.json').relative_to(ROOT)}"
            )
            continue

        photos.append({
            "angle": angle,
            "path": item.relative_to(IMAGES_DIR).as_posix(),
            "sha256": get_sha8(item),
            "author": author,
            "license": license_name,
            "license_url": credit.get("license_url"),
            "source_url": credit.get("source_url"),
        })

    for credit_angle in credits_data:
        if credit_angle not in VALID_ANGLES:
            errors.append(
                f"Unknown angle key '{credit_angle}' in "
                f"{(gen_dir / 'credits.json').relative_to(ROOT)}"
            )
        elif credit_angle not in seen_angles:
            errors.append(
                f"Unused credit entry '{credit_angle}' (no matching WebP in full/) in "
                f"{(gen_dir / 'credits.json').relative_to(ROOT)}"
            )

    photos.sort(key=lambda photo: angle_position(photo["angle"]))
    return photos


def build_vehicles(errors: list[str]) -> dict:
    vehicles = {}
    if not VEHICLES_DIR.is_dir():
        return vehicles

    gen_dirs = sorted(
        (p for p in VEHICLES_DIR.glob("*/*/*") if p.is_dir()),
        key=lambda p: p.name,
    )

    for gen_dir in gen_dirs:
        gen_id = gen_dir.name
        if gen_id in vehicles:
            errors.append(f"Duplicate generation ID '{gen_id}' at {gen_dir.relative_to(ROOT)}")
            continue

        credits_data = load_credits(gen_dir / "credits.json", errors)
        photos = build_photos(gen_dir, credits_data, errors)
        thumb = build_thumb(gen_dir, errors)

        vehicles[gen_id] = {
            "thumb": thumb,
            "photos": photos,
            "packs": {},
        }

    return vehicles


def main() -> int:
    errors: list[str] = []
    vehicles = build_vehicles(errors)

    if errors:
        print("Manifest validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest = {
        "_warning": "AUTO-GENERATED by scripts/build_manifest.py — do not edit manually.",
        "schema_version": SCHEMA_VERSION,
        "generated_at": generated_at,
        "base_url": BASE_URL,
        "vehicles": vehicles,
        "engines": {},
        "platforms": {},
    }

    json_text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    OUTPUT_PATH.write_text(json_text, encoding="utf-8")
    print(f"Manifest generated at {OUTPUT_PATH} ({len(vehicles)} vehicles)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())