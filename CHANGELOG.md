# Changelog

## 0.1.1 (2026-12-23)
- Both clients handle long builds: a change may answer with build status `running` (not a failure), and
  `202` answers of render, geometry and export are asked again after `Retry-After`.
- New: `build_timeout` (default 30 minutes), `State.building`, `Build.status` and `progress`;
  `wait_for_build` waits until the build has finished.
- Docs and skill: what to do with `running`; `wait_for_build`; removed the limits on features, pattern
  instances, path segments and build time, which the platform no longer has.

## 0.1.0 (2026-12-23)
First public release.

- Python and TypeScript clients for the REST and live-event API.
- Offline tests against a mock, and optional tests against the real platform.
- Eleven example parts, from a mounting plate to a planetary gear set.
- Ready prompts in English and Persian.
- A skill that teaches an agent to work with the platform.
