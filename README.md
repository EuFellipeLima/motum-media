# motum-media

Photo library for Motum, an Android app for vehicle technical specs and genealogy. This repository holds the optimized photos, their credits and the manifest that the app reads. Technical data lives in [`motum-db`](https://github.com/EuFellipeLima/motum-db); this repo only deals with images.

> **Status:** early stage. Layout and image recipe may change while the first photos come in.

## Why a separate repo

- Photos are heavy and change on their own schedule. Keeping them out of `motum-db` keeps the database zip small and its history clean.
- Every photo comes with a license and a credit. This repo is where that bookkeeping lives and gets reviewed.
- The files are served from a CDN-backed bucket, not from Git, so the app loads photos on demand and caches them.

## How it works

1. Photos live here as WebP files, organized by the same IDs used in `motum-db`.
2. A script converts, validates and hashes them, and generates `manifest.json`.
3. The contents of `images/` are published to a Cloudflare R2 bucket served at `img.felima.dev`.
4. Once the photos are online, a release of this repo carries `manifest.json` as an asset. The `motum-db` release bundles it into `motum_db.zip` as `images.json`.
5. The app imports it with the rest of the database, then loads photos on demand with Coil and caches them.

Photos only reach the app with the next `motum-db` release, and a manifest never points to a photo that is not online yet.

## Layout

```
images/                          ← root of the bucket
├── vehicles/<brand_id>/<model_id>/<generation_id>/
│   ├── full/<angle>.webp
│   ├── thumb/front_34.webp      ← cover only, used by lists
│   ├── credits.json
│   └── packs/<pack_id>/
│       ├── full/<angle>.webp
│       └── credits.json
├── engines/<brand_id>/<family_id>/<engine_id>/full/main.webp
└── platforms/<brand_id>/<platform_id>/full/main.webp
scripts/
manifest.json                    ← generated, not edited by hand
```

IDs are the same as in `motum-db` (for example `vw_gol_g5`). Names are lowercase snake_case, without spaces or accents.

## Angles

| Group | Angle | What it is |
| --- | --- | --- |
| Exterior | `front_34` | Front three-quarter view (default cover) |
| Exterior | `rear_34` | Rear three-quarter view |
| Exterior | `side` | Full side profile |
| Exterior | `front` | Straight-on front |
| Exterior | `rear` | Straight-on rear |
| Interior | `interior_cockpit` | Wide view of dashboard, center console and infotainment (from the rear seat or passenger door) |
| Interior | `interior_steering_wheel` | Close-up of steering wheel and instrument cluster |
| Interior | `interior_seats` | Front seats or rear legroom |
| Cargo & mechanical | `trunk` | Trunk / cargo area |
| Cargo & mechanical | `frunk` | Front trunk (only when the car has one) |
| Cargo & mechanical | `engine_bay` | Engine bay with the hood open |

Only `front_34` is required. The file name is the angle (`front_34.webp`), but the manifest is the source of truth.

## Photos by generation, packs for exceptions

By default, photos belong to a generation and every trim of it uses them. When a trim looks different (2-door vs 4-door, special editions, exclusive colors), a **pack** inside that generation holds only the photos that change, and the manifest lists which trims use it.

For each angle of a trim, the app picks the pack photo if it exists and falls back to the generation photo otherwise. Angles that depend on the bodywork (`side`, `*_34`, `front`, `rear`) are not inherited by default, because showing a 5-door photo for a 3-door trim would be wrong. Packs only inherit what does not change with the body, such as interior and engine bay.

## Image recipe

| Variant | Used for | Max width | Format |
| --- | --- | --- | --- |
| `full` | carousel, detail, comparator | 1600 px | WebP, lossy, quality 80 |
| `thumb` | lists (`front_34` only) | 480 px | WebP, lossy, quality 80 |

These are starting values, to be fixed after the pilot. Aspect ratio handling (crop here or in the app) is also still to be decided. Metadata (EXIF) is stripped. Files are never overwritten once published: a changed photo gets a new hash, and the app caches by it.

### Converting a photo

Install `cwebp` (Fedora: `libwebp-tools`; Ubuntu/Debian: `webp`; macOS: `brew install webp`). Then, from the folder with your original:

```bash
# full (carousel, detail, comparator)
cwebp -q 80 -m 6 -resize 1600 0 -metadata none input.jpg -o front_34.webp

# thumb (lists, front_34 only)
cwebp -q 80 -m 6 -resize 480 0 -metadata none input.jpg -o front_34.webp
```

Notes:

- The source must be at least 1600 px wide. `cwebp` would upscale anything smaller, so do not use those photos.
- Check the result: the photo should not come out rotated. If it does, fix the orientation first (for example, `magick input.jpg -auto-orient fixed.jpg`).
- Different `cwebp` versions can produce slightly different bytes. Run `cwebp -version` and mention it in your pull request.
- Put the files in the right folders (see Layout), with the angle as the file name.

## Credits and licenses

Every photo records its author, license, license URL and source URL in the `credits.json` next to it. The app shows them as a caption.

```json
{
  "front_34": {
    "author": "Jane Doe",
    "license": "CC BY-SA 4.0",
    "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    "source_url": "https://commons.wikimedia.org/wiki/File:Example.jpg"
  }
}
```

Accepted: CC0, public domain, CC BY, CC BY-SA, or the maintainer's own photos. **Not accepted:** NC, ND, or anything without a clear license that allows redistribution. When in doubt, the photo does not go in.

## Photo guidelines (draft)

- Prefer the car's left side. Do not mirror photos.
- No watermarks and no heavy filters or edits that change the car.
- Plain backgrounds are nice, but a good photo beats a clean one.

## Roadmap

- [ ] First photos online, end to end (whatever is available, no complete set required)
- [ ] Scripts: convert, validate, manifest
- [ ] Bucket publishing and cache headers
- [ ] Release workflow that feeds `motum-db`
- [ ] Contribution guide and pull request template

## License

- **Scripts:** Apache License 2.0, see [`LICENSE`](LICENSE).
- **Photos:** not covered by that license. Each photo keeps its own license, stated in its `credits.json`. Resized and converted versions are distributed under the same license as the original (for example, a CC BY-SA photo stays CC BY-SA).
- **Manifest:** generated metadata, bundled into the Motum Database, which is licensed under CC BY-NC-SA 4.0.
