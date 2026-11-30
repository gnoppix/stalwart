# Gnoppix Mail

Open-source mail server (JMAP, IMAP4, SMTP, POP3, CalDAV, CardDAV, WebDAV,
ManageSieve) based on the Stalwart codebase, licensed fully under **AGPL-3.0-only**.

## Origin & licensing

This project started from Stalwart Server v1.1.1 and is kept in sync with
upstream through v1.2.1 (https://github.com/stalwartlabs/stalwart), which is
dual-licensed `AGPL-3.0-only OR LicenseRef-SEL`.

- All code retained here was taken under the **AGPL-3.0** option of that
  dual license. Copyright headers of Stalwart Labs LLC are preserved as the
  AGPL requires.
- Files carrying the **SEL-only** license (66 source files: license key
  validation, enterprise alerts/logo/config plumbing, SCIM provisioning,
  sharded/composite storage backends, live-telemetry exporters, AI spam
  verdict gating) were **removed** — see `.sel-quarantine/` (kept locally,
  not part of the build, not redistributable).
- Enterprise-gated code fragments inside dual-licensed files
  (`SPDX-SnippetBegin ... LicenseRef-SEL ... SPDX-SnippetEnd`) were stripped;
  the community fallback paths are now the only paths. The strip is
  reproducible via `strip_enterprise.py`.
- One vendored MIT snippet (systemd-journal writer in
  `crates/common/src/telemetry/tracers/journald.rs`, © 2018 Benjamin
  Saunders) is retained under its MIT license.

The resulting tree contains **no LicenseRef-SEL code** and is distributed
under AGPL-3.0-only.

## Building

```sh
cargo build --release            # default: rocksdb + keep coordination
# storage backends (subset of upstream, enterprise composites removed):
cargo build --release --no-default-features --features "sqlite,postgres,mysql,rocks,s3,redis,keep,foundationdb"
```

Binary: `target/release/gnoppix-mail`. Exchange (EWS, AS/HTTP, OAB, NSPI) is
part of the default features since v1.2.0; add `--features "… -exchange"` or
drop `exchange` from `crates/main/Cargo.toml` to build without it.

## Enterprise feature re-implementation roadmap (clean-room, AGPL)

These features exist in Stalwart Enterprise but were removed with the SEL
code. Re-implementing them here — own code, public API specs (RFC 9589
SCIM, RFC 7807, OpenTelemetry) — is the goal of this project:

1. **Multi-tenancy** — tenant-scoped accounts, permissions, quota, queue
   isolation. (Community single-tenant path works today.)
2. **SCIM 2.0 provisioning** — RFC 9589 server (users/groups CRUD, patch,
   bulk). Removed crate; rebuild against `directory` backends.
3. **Sharded & read-replica storage** — dispatch layer is in place
   (`store::dispatch`); add consistent-hash blob/lookup sharding + replica
   failover.
4. **Live telemetry** — OpenTelemetry/OTLP push + Prometheus long-range
   store on top of the existing `telemetry`/`trc` crates.
5. **Alerting** — threshold/anomaly rules emitting to notifiers
   (SMTP/webhook), reusing `smtp` + `utils::outbound`.
6. **AI spam verdicts** — pluggable local-LLM (Ollama / llama.cpp
   OpenAI-compatible) classifier gate for `spam-filter`, aligned with the
   Gnoppix local-first policy (no external API keys required).

## Relationship to Stalwart

- No enterprise license keys, no license server checks, no telemetry-to-vendor
  activation — none of that code ships here.
- Stalwart trademarks are not used; this is an independent Gnoppix project.
- We track upstream AGPL community improvements where they help.
