# YOJANASETU Geography Dataset (LGD)

## Overview

YOJANASETU uses a single bundled JSON dataset at `data/geography/india_lgd_districts.json` as the shared source of truth for both the FastAPI backend (`backend/app/utils/geography.py`) and the React + Vite frontend (`@geography` alias). No external API request is required at runtime.

## Source Provenance

| Field | Value |
| --- | --- |
| Primary Source | Government of India — Local Government Directory (LGD), Ministry of Panchayati Raj |
| Official Portal | https://lgdirectory.gov.in/ |
| Download Mirror | `ramSeraph/opendata` (`lgd-parquet-latest` daily LGD snapshot) |
| Release URL | https://github.com/ramSeraph/opendata/releases/tag/lgd-parquet-latest |
| Dataset Version | `LGD-2026-12-08` |
| Snapshot Date (`observed_on`) | `2026-12-08` |
| Download Date | `2026-12-28` |
| States Parquet SHA-256 | `3a760944dab3b3ff8f22daf8c2e0ee40812bb75e3120daa12d00b9935d3567fa` |
| Districts Parquet SHA-256 | `8edd1bf95e5bfeec468c23075cc60360cab2b55d955a60e2e330462cfe84b97f` |

## Loaded Counts

- **Total States & Union Territories:** `36` (`28` States, `8` Union Territories)
- **Total Official LGD Districts:** `790`
- **File Size:** ~71 KB uncompressed (bundled locally)

## Shared District Names Across States

Three official LGD district names legitimately exist in two states each:

1. **Bilaspur** — Chhattisgarh (`CG`, LGD `375`) and Himachal Pradesh (`HP`, LGD `15`)
2. **Hamirpur** — Himachal Pradesh (`HP`, LGD `17`) and Uttar Pradesh (`UP`, LGD `149`)
3. **Pratapgarh** — Rajasthan (`RJ`, LGD `629`) and Uttar Pradesh (`UP`, LGD `174`)

Backend conflict detection stores a `frozenset` of valid state codes per district name so these districts are accepted in either owning state and flagged only when submitted under an unrelated state.

## How to Update

When the Government of India publishes updated LGD state/district files:

1. Obtain the latest `states.parquet`, `districts.parquet`, and accompanying `.json` metadata files from `lgd-parquet-latest` (or export directly from `lgdirectory.gov.in` and adapt the reader).
2. Run:
   ```powershell
   python backend/scripts/build_lgd_geography.py `
     --states-parquet <path\to\states.parquet> `
     --districts-parquet <path\to\districts.parquet> `
     --states-meta <path\to\states.json> `
     --districts-meta <path\to\districts.json>
   ```
3. Run backend tests, frontend tests, and the Vite production build. Both backend and frontend pick up the updated JSON automatically with zero manual list editing.
