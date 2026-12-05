# Savepoint project file guide

Use this page to distinguish tracked source from documentation, build outputs,
runtime data, and private work notes. The canonical source checkout is this
Git repository.

## Tracked project files

| Path | What it contains |
| --- | --- |
| `emulator_frontend/` | Official Python application and libretro host source. |
| `tests/` | Unit and synthetic integration tests; `fixtures/` contains test-only C cores. |
| `docs/` | Public setup, compatibility, validation, and website content. |
| `tools/build-docs-site.py` | Generates the static documentation site from the Markdown guides and roadmap. |
| `assets/` | Public website images and architecture diagrams. |
| `packaging/` | Build scripts, desktop launch metadata, platform setup, and dependency license texts. |
| `integrations/` | Optional external bridges/parsers and their distinct licenses. |
| `benchmarks/` | Benchmark scripts and results; not required to run the app. |
| `.github/workflows/` | CI and package workflows. |
| `README.md` | Public project overview and quick start. |
| `ROADMAP.md` | Planned work and known project gaps. |
| `HANDOFF.md` | Current, portable technical briefing for the next development session. |
| `PROJECT-FILES.md` | This map of what belongs where. |
| `LICENSE`, `THIRD-PARTY-NOTICES.md` | Savepoint license and third-party notices. |

Keep Python modules in their current package paths unless imports, tests,
packaging manifests, and workflow references are updated together.

## Documentation site maintenance

Edit the Markdown guides in `docs/` or the root `ROADMAP.md`, then regenerate
the static pages and search index before committing. The checked-in HTML under
`docs/guide/` is generated; do not edit it directly. The site is served from
`docs/` by GitHub Pages and works without a JavaScript rendering service.

```sh
python3 -m pip install -r tools/requirements-docs.txt
python3 tools/build-docs-site.py
python3 -m unittest discover -s tests -p test_docs_site.py -v
```

The documentation workflow checks generated pages and internal links. To
preview locally, run `python3 -m http.server 8000 --directory docs` and open
`http://localhost:8000/`.

## Local outputs and runtime data

- `dist/` is ignored build output: Windows packages, checksums, and some
  historical test/handoff artifacts. It is not official source and may contain
  stale information. Confirm a package's checksum before using it.
- The app's runtime data is normally under `~/.config/open-game-library/`.
  This includes user configuration, cores, system support data, saves, and
  privately selected test content/logs. **Do not move this directory** without
  a planned migration; the app expects these paths.
- `__pycache__/`, `.pytest_cache/`, build output, and Rust `target/` directories
  are generated caches/build products, not project source.

## Private journals and development context

Detailed private project notes are kept outside the public repository in the
other development sessions' private files. On this machine, convenient local copies are
stored in the ignored `.savepoint-private/journal/` directory:

- `Platform-Journey.md` — project timeline, architecture, platform/controller
  work, and validation status.
- `Console-Test-Log-and-Architecture.md` — console candidates, test outcomes,
  and component-level explanation.
- `../HANDOFF.md` — concise project continuation brief; this one is tracked
  so it follows the source to another machine.

The private copies are not pushed to GitHub or included in releases. Their
original session files are retained. Update the tracked handoff when project
status changes; keep private test details in the private reports.

## Safe organization rules

No source, package, game, firmware, save, or user configuration files were
moved as part of this guide. Keep `dist/` and runtime data in their current
locations. Reorganize code only when all imports, tests, build scripts, and
documentation links are updated and validated.
