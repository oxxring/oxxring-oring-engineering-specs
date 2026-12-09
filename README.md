# O-Ring Engineering Specs & SI Gland Calculator (`AS568` + `ISO 3601`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25010078.svg)](https://doi.org/10.5281/zenodo.25010078)

Open-access, machine-readable O-ring dimensional datasets (`CSV` + `JSON`), MLCommons Croissant metadata, a zero-dependency Python SI metric gland-screening calculator, and a standalone embeddable lookup widget maintained by [OXXRING](https://oxxring.com/) (`SICHUANGDA TECHNOLOGY LIMITED`).

## What Is Included

| File | Description |
|---|---|
| `data/as568_dimensions_si.csv` & `.json` | **394** nominal AS568 dash numbers (`001`–`475` and `901`–`932`) in both SI (`mm`) and imperial (`in`) units |
| `data/iso3601_metric_common_si.csv` & `.json` | Standard ISO 3601 metric cross-section series (`1.0–8.0 mm`) and high-frequency industrial metric ID × CS sizes |
| `data/elastomer_screening_reference.json` | Conservative first-pass screening boundaries for **NBR, EPDM, FKM, VMQ (Silicone), and FFKM** (zero third-party trademarks) |
| `scripts/groove_calculator.py` | Zero-dependency Python 3 SI calculator for stretch %, squeeze %, ambient fill %, and hot/swollen service gland fill % |
| `scripts/iso3601_tolerance.py` | **v1.2.0**: ISO 3601-1 Class B ID/CS tolerance calculator & worst-case squeeze stack-up screener |
| `scripts/dovetail_and_crossref.py` | **v1.2.0**: Dovetail face-seal groove geometry calculator & nearest AS568/ISO 3601 cross-reference screener |
| `embed/oxxring-size-converter-widget.html` | Standalone zero-dependency HTML/JS AS568 lookup (all 394 sizes) & squeeze screener for engineering blogs or course pages |
| `embed/dataset_schema_oxxring_size_guide.jsonld` | Validated `schema.org/Dataset` JSON-LD snippet for Google Dataset Search indexing |
| `.zenodo.json` & `metadata/croissant_metadata.json` | CERN Zenodo DOI deposit metadata + MLCommons Croissant 1.0 dataset descriptor (SHA-256 verified) for Harvard Dataverse / Figshare / AI ingestion |
| `tests/` | Automated geometry, tolerance, dovetail, cross-reference, metadata checksum, embed widget & zero-trademark verification suites (`python -m unittest`) |

## Quick Start (Python SI Groove Calculator)

Example evaluating an **AS568-214** (`24.99 mm ID × 3.53 mm CS`) static radial seal at `+100 K` temperature rise and `15%` fluid swell:

```bash
# Compact 4.20 mm groove -> flags 100.2% gland overfill lock
python scripts/groove_calculator.py --id 24.99 --cs 3.53 --root 25.50 --depth 2.80 --width 4.20 --dt 100 --swell 15

# ISO-style 4.80 mm groove -> 87.7% service fill (SCREENING_OK)
python scripts/groove_calculator.py --id 24.99 --cs 3.53 --root 25.50 --depth 2.80 --width 4.80 --dt 100 --swell 15

# ISO 3601-1 Class B dimensional tolerance + worst-case squeeze stack-up (v1.2.0)
python scripts/iso3601_tolerance.py --id 25.00 --cs 3.55 --depth 2.80 --depth-plus 0.05 --stretch 2.0

# Dovetail face-seal groove screening (v1.2.0)
python scripts/dovetail_and_crossref.py dovetail --cs 3.53 --throat 2.90 --depth 2.80 --angle 60 --dt 80 --swell 8

# Nearest AS568 / ISO 3601 metric size screening (v1.2.0)
python scripts/dovetail_and_crossref.py crossref --id 25.00 --cs 3.53 --top 5
```

Run all verification tests:

```bash
python -m unittest discover -s tests -v
```

## Academic Archival & DOI Ready (Zenodo / Harvard Dataverse / Figshare)

- **Zenodo Permanent DOI (Active)**: Concept DOI (always resolves to latest version): [`10.5281/zenodo.25010078`](https://doi.org/10.5281/zenodo.25010078) ｜ Version `v1.2.1` DOI: [`10.5281/zenodo.25010079`](https://doi.org/10.5281/zenodo.25010079). Root `.zenodo.json` and `CITATION.cff` (`v1.2.1`) auto-mint new DataCite Version DOIs on every GitHub Release.
- **Harvard Dataverse / Figshare / AI Crawlers**: `metadata/croissant_metadata.json` conforms to MLCommons Croissant 1.0 (`schema.org/Dataset`) with SHA-256 file verification.

## Interactive Engineering References

- [AS568 & ISO 3601 O-Ring Size Guide](https://oxxring.com/pages/size-guide)
- [Interactive O-Ring Groove Design Calculator](https://oxxring.com/pages/o-ring-groove-design-calculator)
- [Elastomer Chemical Compatibility First-Pass Guide](https://oxxring.com/pages/chemical-compatibility)
- [AS568 O-Ring Catalog](https://oxxring.com/collections/as568-o-rings) ｜ [DIN / ISO 3601 Metric Catalog](https://oxxring.com/collections/din-iso-metric-o-rings)

## Engineering Disclaimer

Nominal dimensions and polymer-family screening notes in this repository are provided strictly as first-pass engineering aids under the MIT License. They do not replace official SAE AS568 / ISO 3601 standard documents, compound-specific technical data sheets (ASTM D395 / D471 / D1329), or assembly-level qualification testing.
