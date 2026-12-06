<div align="center">
  <img src="docs/assets/motum_logo.webp" alt="Motum logo" width="112" />

  <h1>Motum Media</h1>

  <p>
    <strong>Curated WebP photo library, license attribution metadata, and manifest pipeline for Motum.</strong>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Status-Early%20Stage-7F52FF?style=flat-square" alt="Status: Early Stage" />
    <img src="https://img.shields.io/badge/Format-WebP-4285F4?style=flat-square" alt="WebP" />
    <img src="https://img.shields.io/badge/Scripts-Python%203-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3" />
    <img src="https://img.shields.io/badge/Scripts%20License-Apache--2.0-3DDC84?style=flat-square" alt="Apache-2.0" />
  </p>

  <p>
    <strong>English</strong> · <a href="README.pt-BR.md">Português (BR)</a>
  </p>
</div>

---

## Overview

**Motum Media** holds the optimized vehicle photos, per-file license credits, and manifest generation scripts for [Motum](https://github.com/EuFellipeLima/motum-app-android). Technical specifications live in [`motum-db`](https://github.com/EuFellipeLima/motum-db); this repository deals exclusively with images.

> **Status:** Early stage. Directory layout and image recipe may evolve as the first photo sets come in.

### Why a Separate Repository

* Photos are heavy and change on their own schedule. Keeping them out of `motum-db` keeps the database archive small and its Git history clean.
* Every photo requires a verified license and author credit. This repository centralizes that bookkeeping and review process.
* Files are served from a CDN-backed bucket, not from Git, allowing the app to load images on demand and cache them locally.

---

## How It Works

1. Photos are stored here as WebP files, organized using the exact same IDs as `motum-db`.
2. `scripts/build_manifest.py` validates, hashes (SHA-256), and generates `manifest.json`.
3. The contents of `images/` are published to a Cloudflare R2 bucket served at `img.felima.dev`.
4. Once photos are online, a release of this repo attaches `manifest.json` as an asset. The `motum-db` release bundles it into `motum_db.zip` as `images.json`.
5. The Android app imports it alongside the database, then loads photos on demand with Coil 3 and caches them.

Photos only reach the app on the next `motum-db` release, ensuring a manifest never points to an image that is not online yet.

---

## Layout

```text
images/                          ← root of the bucket
├── vehicles/<brand_id>/<model_id>/<generation_id>/
│   ├── full/<angle>.webp
│   ├── thumb/front_34.webp      ← cover thumbnail, used by lists
│   ├── credits.json
│   └── packs/<pack_id>/
│       ├── full/<angle>.webp
│       └── credits.json
├── engines/<brand_id>/<family_id>/<engine_id>/full/main.webp
└── platforms/<brand_id>/<platform_id>/full/main.webp
scripts/
└── build_manifest.py
manifest.json                    ← generated, not edited by hand

```

IDs match `motum-db` (e.g., `vw_gol_g5`). Names are lowercase `snake_case`, without spaces or accents.

---

## Angles

| Group | Angle | Description |
| --- | --- | --- |
| Exterior | `front_34` | Front three-quarter view *(recommended default cover)* |
| Exterior | `rear_34` | Rear three-quarter view |
| Exterior | `side` | Full side profile |
| Exterior | `front` | Straight-on front |
| Exterior | `rear` | Straight-on rear |
| Interior | `interior_cockpit` | Wide view of dashboard, center console, and infotainment (from the rear seat or passenger door) |
| Interior | `interior_steering_wheel` | Close-up of steering wheel and instrument cluster |
| Interior | `interior_seats` | Front seats or rear legroom |
| Cargo & mechanical | `trunk` | Trunk / cargo area |
| Cargo & mechanical | `frunk` | Front trunk (when applicable) |
| Cargo & mechanical | `engine_bay` | Engine bay with the hood open |

**No angle is strictly required** — finding properly licensed vehicle photos can be difficult. `front_34` is **recommended** as the default cover, and any additional angles are a welcome bonus. The file name matches the angle (`front_34.webp`), while `manifest.json` remains the source of truth.

---

## Photos by Generation, Packs for Exceptions

By default, photos belong to a generation and every trim of it uses them. When a trim looks different (3-door vs. 5-door, special editions, exclusive styling), a **pack** inside that generation holds only the photos that change, and the manifest lists which trims use it.

For each angle of a trim, the app picks the pack photo if it exists and falls back to the generation photo otherwise. Bodywork-dependent angles (`side`, `*_34`, `front`, `rear`) are not inherited by default, preventing a 5-door photo from showing up on a 3-door trim. Packs only inherit body-independent angles such as interior and engine bay.

---

## Image Recipe

| Variant | Used For | Max Width | Format |
| --- | --- | --- | --- |
| `full` | Carousel, detail view, comparator | 1600 px | WebP, lossy, quality 80 |
| `thumb` | Lists (`front_34` cover) | 480 px | WebP, lossy, quality 80 |

Metadata (EXIF) is stripped. Files are never overwritten once published: an updated photo gets a new hash, and the app caches by it.

### Converting a Photo

Install `cwebp` (Fedora: `libwebp-tools`; Ubuntu/Debian: `webp`; macOS: `brew install webp`). Then, from the folder with your source image:

```bash
# full (carousel, detail, comparator)
cwebp -q 80 -m 6 -resize 1600 0 -metadata none input.jpg -o front_34.webp

# thumb (lists, front_34 cover)
cwebp -q 80 -m 6 -resize 480 0 -metadata none input.jpg -o front_34.webp

```

Notes:

* The source should be at least 1600 px wide so `cwebp` does not upscale it.
* Check orientation after conversion. If rotated, normalize first (e.g., `magick input.jpg -auto-orient fixed.jpg`).
* Different `cwebp` versions can produce slightly different bytes — run `cwebp -version` and note it in your pull request.

---

## Credits & Licenses

Every photo records its author, license, license URL, and source URL in the adjacent `credits.json`. The app displays this attribution directly in the photo viewer.

```json
{
  "front_34": {
    "author": "Jane Doe",
    "license": "CC BY-SA 4.0",
    "license_url": "[https://creativecommons.org/licenses/by-sa/4.0/](https://creativecommons.org/licenses/by-sa/4.0/)",
    "source_url": "[https://commons.wikimedia.org/wiki/File:Example.jpg](https://commons.wikimedia.org/wiki/File:Example.jpg)"
  }
}

```

* **Accepted:** CC0, public domain, CC BY, CC BY-SA, or the maintainer's own photos.
* **Not accepted:** NC, ND, or anything without a clear license permitting redistribution. When in doubt, the photo does not go in.

### Photo Guidelines (Draft)

* Prefer the car's left side. Do not mirror photos.
* No watermarks or heavy edits/filters that alter the vehicle's appearance.
* Clean backgrounds are nice, but a clear, accurate photo beats an empty background.

---

## Related Repositories

| Repository | Purpose | License |
| --- | --- | --- |
| **[motum-app-android](https://github.com/EuFellipeLima/motum-app-android)** | Native Android client | Source-available |
| **[motum-db](https://github.com/EuFellipeLima/motum-db)** | Source-verified vehicle, engine, and platform datasets | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) |
| **motum-media** *(this repo)* | Vehicle photo pipeline and curated image manifests | Scripts: [Apache-2.0](https://www.google.com/search?q=LICENSE) · Photos: individual licenses per file |

---

## Roadmap

* [x] First pilot photo set (`audi_a3_8v`) and initial manifest generator (`build_manifest.py`)
* [ ] Conversion and validation scripts
* [ ] Bucket publishing and cache headers
* [ ] Release workflow feeding `motum-db`
* [ ] Contribution guide and pull request template

---

## License

* **Scripts:** Apache License 2.0 — see [`LICENSE`](https://www.google.com/search?q=LICENSE).
* **Photos:** Not covered by Apache-2.0. Each photo keeps its own license stated in its `credits.json`. Resized and converted versions are distributed under the same license as the original (e.g., a CC BY-SA photo remains CC BY-SA).
* **Manifest:** Generated metadata bundled into the Motum Database, licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
