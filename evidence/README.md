# Evidence publication scope

The public project contains source code, reproducible commands, measured summary tables and eight approved test-scene stills. The participant chose to keep raw telemetry and system/IP logs private. No raw CSV/JSONL, audio, video, per-frame tracking data, operator conversation records or new process logs are included. Stage 1 artifacts already public remain in repository history.

[Experiment summaries](ros2_benchmarks/) link to the complete narrative reports, including all eight short-entry attempts and their limitations. Results apply to the tested scene, not general detection accuracy or certified safety.

[Runtime versions and model/library hashes](stage3_runtime_versions.json) identify the dependencies without redistributing vendor binaries. `publication_manifest.json` identifies selected public files with SHA-256 hashes; it excludes itself.

Use the [Quick Start](../docs/quick-start.md) to collect new benchmarks on your own board. Review tools in `src/` can evaluate newly collected private data; original raw run files are not shipped in this public edition. Additional original evidence can be shared separately by the participant if needed.
