# Instructions for AI agents and LLMs

Repository for **gnoppix-mail**, an AGPL-3.0-only mail server forked from
Stalwart v1.1.1. Agent working conventions for this repo:

- Concise terminal output; implementation over discussion; KISS/DRY.
- Engineering decisions based on facts, debug logs, and reproducible tool
  output — never guess-and-patch.
- Do not re-run heavy `cargo build --release` (LTO, ~20 min) during iterative
  work; use `cargo check -p <crate>` for fast validation and build release
  once at the end.
- SEL-licensed upstream code is quarantined in `.sel-quarantine/` (server-side
  + webui). Never copy code back from there; never redistribute it.
- Wire-compatible identifiers must NOT be renamed:
  `urn:stalwart:jmap`, `stalwart_required_scopes`, `stalwart-app.json`
  manifest name, OAuth context strings, `encodify::base32::STALWART`,
  localStorage keys (`stalwart-auth`/`stalwart-ui`/`stalwart-oauth-*`).
  These are protocol/storage constants shared with deployed webui3.zip and
  existing client sessions.
- Enterprise features are re-implemented clean-room only (see README roadmap);
  never vendor them back.
- No GitHub issues/PRs against upstream stalwartlabs repos; this fork is
  developed independently.
