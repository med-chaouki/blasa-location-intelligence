# BLASA spatial artifact release preparation — dataset-v3

The versioned dataset release is published at [blasa-spatial-dataset-v3](https://github.com/med-chaouki/blasa-location-intelligence/releases/tag/blasa-spatial-dataset-v3). All eight expected assets are present. GitHub-reported SHA-256 digests match the prepared manifest, five FlatGeobuf artifacts, and attribution file.

## Proposed release

- Repository: `med-chaouki/blasa-location-intelligence`
- Proposed release tag: `blasa-spatial-dataset-v3`
- Dataset version in the generated manifest: `dataset-v3`
- Artifact schema version: `2`
- Analysis CRS: `EPSG:32629`
- Artifacts: cafés, education, offices/commercial, roads, and public transport
- The five FlatGeobuf files total 37,908,568 bytes. Release checksums are in `SHA256SUMS.txt`.

Upload these exact individual files as release assets after approval:

- `manifest.json` (prepared here; SHA-256 is pinned in `SHA256SUMS.txt`)
- `cafes.fgb`
- `education.fgb`
- `offices-commercial.fgb`
- `roads.fgb`
- `transport.fgb`
- `ATTRIBUTION.txt`
- `SHA256SUMS.txt`

The five `.fgb` files remain in the existing ignored `.local-artifacts/phase-3.4.2/dataset-v3/` source output. This preparation did not copy, regenerate, or modify those files.

## Integrity and provenance

The SHA-256 of the exact source `manifest.json` copied here is:

`2be19be3f065939a8aee802a760a2b002a7360c59a0dd338328fa09b698958b7`

Each FlatGeobuf checksum in `SHA256SUMS.txt` was recalculated from the local artifact and matched its corresponding manifest entry. The manifest preserves source-file checksums, source snapshot timestamps, record and geometry counts, exclusion counts, source/analysis CRS, generator checksum, and toolchain metadata.

`ATTRIBUTION.txt` includes © OpenStreetMap contributors and ODbL 1.0 links. The source extent and records remain provisional and incomplete; they are not an authoritative commune boundary, verified café register, or demand measure. Verify current ODbL publication obligations before release.

## Runtime pin and load design

The future server loader must pin both the proposed release tag and the manifest SHA-256 above in code. It must fetch only the fixed manifest and five fixed filenames, verify each declared size and SHA-256, and fail closed on missing or corrupt data. It must not resolve a mutable `latest` alias or accept a URL/path/version from a request. One module-scope load promise per function instance should share a cold download across concurrent requests; warm requests reuse the verified in-memory set. A missing or invalid release maps to `ANALYSIS_UNAVAILABLE`, never a zero-match result.
