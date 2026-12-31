# BLASA master roadmap

This roadmap tracks the autonomous development plan. Database and production approval gates remain binding.

- [x] Repository baseline discovery started; existing branch/worktree and tool limitations recorded in [PROJECT_STATUS.md](PROJECT_STATUS.md).
- [ ] Phase 1: validate product screens, accessibility, responsiveness, and real-data/missing-data states.
- [ ] Phase 2: verify raw and processed GIS inputs against manifests; preserve provisional-boundary status.
- [x] Phase 3 safeguards: GIS output protection/provenance tests pass as part of the complete 40-test suite.
- [x] Phase 3.1: local GeoJSONL loader and deterministic candidate-analysis CLI implemented; synthetic plus actual local-file integration verified.
- [x] Phase 3.2: analytical geometry/radius tests, local real-data performance sample, and versioned Zod API contract completed. GIS suite 40/40 and contract tests 4/4 pass.
- [x] Phase 3.3: alternatives and measured constraints documented; no serving architecture selected for production.
- [x] Phase 3.4.1: local café-only FlatGeobuf/JSTS/proj4 feasibility prototype built; six real candidate/radius parity cases and synthetic edge cases pass. The production-serving decision remains open.
- [x] Phase 3.4.2: all five local artifact layers pass four-case parity, including separately checked road clipping; versioned artifact, cache, and failure semantics are documented. Production serving remains undecided and no endpoint was added.
- [x] Phase 3.5: Vercel Node packaging and local runtime feasibility reviewed. Function bundling is plausible by size, but the ignored artifact set has no Git deployment source; no route/config/storage was added. See the Phase 3.5 architecture report for the delivery blocker and next gate.
- [ ] Phase 4: complete static/read-only migration readiness review. **Migration execution remains separately gated.**
- [ ] Phase 5: migration validation and ingestion only after explicit operation-specific approval.
- [ ] Phase 6: expand reproducible spatial analysis, only from verified data and validated schema (Phase 3.1 is groundwork).
- [ ] Phase 7: secure, typed Vercel APIs.
- [ ] Phase 8: connect actual API/analysis outputs to the frontend without fabricated results.
- [ ] Phase 9: end-to-end QA and performance.
- [ ] Phase 10: deployment preparation; no production deployment without approval.
- [ ] Phase 11: portfolio documentation and demo.

## Working rule

At each milestone, inspect, implement the smallest safe change, run relevant checks, record evidence and limitations, then continue. Never mark work complete based on code presence alone. Preserve existing user changes and inaccessible directories.
