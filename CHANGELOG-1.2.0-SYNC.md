# gnoppix-mail 1.2.0 sync — what was done, file by file

Date: 2026-11-23. Target tree: `/home/amu/Gnoppix/gnoppix-mail`.
Source: upstream `https://github.com/stalwartlabs/stalwart`, tags `v1.1.1` (merge
base) and `v1.2.0`. The local `stalwart` checkout was not used.

Staging: `/home/amu/Gnoppix/.stmerge/`
- `up111/`, `up120/`     `git archive` of the two upstream tags
- `repro111/`, `repro120/` those trees after the fork's `strip_enterprise.py`
- `fork111/`             the gnoppix-mail tree as it was before this sync
- `out120/`              merge result; identical to the shipped tree for every
                         file this record classifies (the only later repo-side
                         additions are `CHANGELOG.md` and this file)
- `scripts/`             merge_upstream.py, resolve_conflicts.py, postprocess.py,
                         feature_check.py, brand_audit.py, gen_changelog.py
- `backup-gnoppix-mail-1.1.1.tar.gz` (62 MB, 2090 files) — pre-sync snapshot
- `apply-report.txt`, `check1.log`, `check2.log`, `test4.log`, `build1.log`

## Method

1. Clone upstream, archive `v1.1.1` and `v1.2.0`.
2. Run the fork's `strip_enterprise.py` over the 1.2.0 tree (2301 files rewritten,
   second run rewrote 0 = stable). This is what makes a 3-way merge possible:
   base and "theirs" are both in the fork's stripped shape.
3. `merge_upstream.py`: per-path three-way text merge
   (`git merge-file -p -L gnoppix-mail -L upstream-1.1.1 -L upstream-1.2.0`)
   with rules: fork untouched -> take upstream; upstream untouched -> keep fork;
   both changed -> merge; upstream-new -> add; fork-deleted -> stay deleted;
   SEL-only upstream paths are never copied (66 guarded).
4. `resolve_conflicts.py`: 27 conflict regions in 17 files, each with explicit
   merged text (no marker left anywhere in the tree).
5. `postprocess.py`: apply fork branding/identifier conventions and rebuild the
   Cargo.lock entries. Then `rsync -a --delete` into the repo, excluding
   `webui/`, `target/`, `.ignore`, `.sel-quarantine/`.

## Manifests and feature plumbing

| change | detail |
|---|---|
| version | 37 `Cargo.toml` files `1.1.1` -> `1.2.0`; `Cargo.lock` main package `gnoppix-mail 1.2.0`, `scim`/`scim-proto` entries dropped, no `1.1.x` crate versions left |
| new workspace members | `crates/exchange-proto`, `crates/exchange`, `crates/fdb` (in `members` and `default-members`) |
| `crates/main/Cargo.toml` | `default = ["rocks", "keep", "exchange"]` (was `["rocks", "keep"]`), new `exchange = ["http/exchange", "services/exchange"]` feature |
| `enterprise` feature | removed from `common`, `http`, `store`, `services`, `pop3`, `managesieve` Cargo.toml (conflict resolutions) and the `enterprise = [...]` block deleted from `crates/exchange/Cargo.toml` — without that deletion cargo failed with "failed to select a version for `common`" |
| new feature plumbing kept | `common/exchange = ["store/exchange"]`, `store/exchange = []`, `http` dep `exchange = { path = "../exchange", optional = true }`, `services/exchange = ["dep:exchange", "common/exchange"]` |
| FoundationDB | upstream renamed the store feature `foundationdb` -> `foundation` and added `foundationdb-c` for the libfdb_c client; `Dockerfile.fdb` (obsolete separate libfdb_c build) deleted |
| build feature strings | `Dockerfile`, `Dockerfile.build`, `.github/workflows/ci.yml` now use `-p gnoppix-mail --no-default-features --features "sqlite postgres mysql rocks foundationdb s3 redis keep azure nats exchange"` |
| `install.sh` | `--fdb` component handling dropped (upstream no longer ships a separate FDB artifact), download message and artifact names say `gnoppix-mail`, base URL stays `media.gnoppix.org/gnoppix-mail/latest` |
| `SCIM` | stays out: `crates/scim`, `crates/scim-proto` are not workspace members (SEL-only upstream); reserved URL prefix `"scim"` in `crates/common/src/manager/app_client.rs` and `application/scim+json` in the media-type catalogue are harmless leftovers |

## Fork branding / identifier edits applied after the merge

| file | change |
|---|---|
| `crates/common/src/config/server/listener.rs` | new upstream 1.2 `recovery_mode_addr()` adopted; its env vars renamed `STALWART_RECOVERY_MODE_BIND/PORT` -> `GNOPPIX_MAIL_RECOVERY_MODE_BIND/PORT` (4 occurrences incl. error messages) |
| `crates/http/src/api/mod.rs` | upstream 1.2 `unauthorized()` adopted (lazy `resource_metadata`, `AuthChallenge::Basic` handling); Bearer realm `"Stalwart Server"` -> `"Gnoppix Mail"` |
| `crates/registry/src/schema/structs_impl.rs` | default tracer log prefix `"stalwart.log"` -> `"gnoppix-mail.log"` (2 sites) |
| `crates/jmap-proto/src/request/capability.rs` | `implementation: "GnoppixMail v1.1.1"` -> `"GnoppixMail v1.2.0"` |
| `install.sh` | `"Downloading stalwart for ..."` -> `"Downloading gnoppix-mail for ..."` |
| `CHANGELOG.md` | upstream 1.2.0 section adopted; its env-var names rewritten to the fork prefix (`GNOPPIX_MAIL_UPDATE_ROLE_PERMISSIONS`, `GNOPPIX_MAIL_RECOVERY_MODE_BIND`, `GNOPPIX_MAIL_HTTPS_PORT`, `GNOPPIX_MAIL_PUBLIC_URL`) so the upgrade instructions match this binary |
| `README.md` | "started from v1.1.1 and kept in sync with upstream through v1.2.0"; binary is `target/release/gnoppix-mail`; Exchange noted as a default feature; `foundationdb` added to the example feature list |

Left deliberately unchanged (wire / interop identifiers, matching the existing fork
convention): `PROD_ID`, IMAP `ID` name+vendor strings, `Stalwart Keep` message
strings, thread name `stalwart-log`, `urn:stalwart:jmap`, `stalwart-app.json`,
`stalwart_required_scopes`, localStorage keys, and the Exchange crate identifiers
`ORG_DN = "Stalwart"`, the `/o=Stalwart/ou=Exchange2016Mailboxes/...` MAPI template
paths and the GUID-seed strings ("Stalwart Exchange ... mailbox GUID",
`INFO_VERSION "Stalwart.1"`, `UNMAPPED_PROVIDER "Stalwart Rules"`,
`FORWARDER_ID_CONTEXT`) — renaming those would break MAPI lookups and change
derived mailbox GUIDs.

## Verification (commands run, actual results)

| command | result |
|---|---|
| `python3 .stmerge/scripts/feature_check.py .` | OK, no dangling intra-workspace feature references (after deleting the `exchange` crate's `enterprise` feature) |
| `cargo check --workspace` | exit 0, 0 errors, 37 crates including `exchange`, `exchange-proto`, `fdb`, 9m51s; only warnings, the 4 `unexpected cfg enterprise` sites are identical to the ones your 1.1.1 tree already had |
| `cargo build -j 4 -p gnoppix-mail` (debug) | exit 0, 10m38s, `target/debug/gnoppix-mail` (1.09 GB) |
| `./target/debug/gnoppix-mail --version` | `1.2.0` |
| `./target/debug/gnoppix-mail --help` | `Gnoppix Mail v1.2.0`, usage shows `gnoppix-mail` |
| runtime smoke (`-c config.json` with `{"@type":"RocksDb","path":"rocks"}`) | process ran to the 25 s timeout without error, store directory created, `⚠️ Startup failed` never printed for the working config; a bad/empty config produced the expected clean error, proving the registry/store/schema path runs |
| `cargo test -j 4 -p registry -p types -p utils -p sieve-rs -p exchange-proto -p exchange -p jmap_proto -p imap_proto -p dav-proto -p smtp-proto --lib` | exit 0, 10 suites, 0 failures, 0 tests — the tree contains no `#[test]` attributes at all (same in upstream 1.1.1 and 1.2.0; their suite is the private `stalwart_tests` harness) |
| `cargo test --workspace` | killed mid-compile (507 crates) by memory pressure on this box; superseded by the per-crate run above |
| schema stamps | `resources/schema/*.json.gz` sha256 sidecars verified against the files (base64url sha256), files identical to upstream 1.2; `DATABASE_SCHEMA_VERSION_BASE` still `7` with `DATABASE_SCHEMA_OSS_FLAG` -> existing 1.1.x stores open without a schema migration |

## Not touched by this sync

- `webui/` — still the fork's 2.1.0 tree (`gnoppix-mail-webui`), incl. its own
  `.sel-quarantine/`; upstream 1.2 recommends webui 2.1.1 for the new
  `x:MailRule`, `x:BlockedSender`, `x:SafeSender`, `x:CalendarSettings`,
  `x:Exchange` objects. Separate sync.
- `.sel-quarantine/` — left as the 1.1.1-era record. Note 4 SEL-only files did
  change upstream (`crates/scim/src/context.rs`, `crates/common/src/enterprise/mod.rs`,
  `crates/jmap/src/registry/mapping/archived_item.rs`,
  `crates/store/src/backend/composite/sharded_blob.rs`), so those copies are stale.
- `resources/html-templates/` (`ui.js`, `ui.css`, `login.html.min`,
  `calendar-rsvp.html.min`, `ui.hash`) — byte-identical upstream 1.1.1 vs 1.2.0,
  so your branded versions stay in place.
- `LICENSES/`, `SECURITY*`, `CONTRIBUTING.md`, `AGENTS.md` (protected file, writes
  denied), `api/v1/openapi.yml` branding (`title: Gnoppix Mail Management API` intact).

## Totals

| category | files |
|---|---|
| added (new from upstream 1.2) | 711 |
| updated (took upstream 1.2 change (no local edit at stake)) | 247 |
| merged_clean (3-way merged, upstream change + fork edit combined) | 42 |
| conflict_resolved (3-way merged with conflicts resolved by hand) | 17 |
| local_carried (fork edit preserved (upstream did not touch the file)) | 51 |
| fork_only (gnoppix-mail-only file (no upstream counterpart)) | 4 |
| removed (deleted by this sync) | 2 |
| identical (unchanged by anyone) | 1358 |
| total files in the merged tree (server part) | 2430 |

## Line-level diffstat (the 304 files that exist on both sides and changed)

`diff -ur fork111 out120`, grouped by crate; the 711 added files are whole new
files (counted in the `added` list above, not in this line count) and the 51
carried-over fork edits produce no diff at all.

| group | files | + | - |
|---|---|---|---|
| crates/registry | 13 | 5551 | 109 |
| crates/store | 29 | 1477 | 970 |
| crates/jmap | 37 | 1029 | 1373 |
| crates/dav | 16 | 411 | 1284 |
| crates/common | 34 | 770 | 285 |
| crates/email | 9 | 445 | 192 |
| Cargo.lock | 1 | 452 | 169 |
| crates/services | 13 | 438 | 121 |
| crates/smtp | 14 | 338 | 92 |
| crates/imap | 17 | 352 | 180 |
| crates/sieve | 22 | 337 | 126 |
| crates/http | 11 | 321 | 78 |
| crates/groupware | 11 | 290 | 82 |
| crates/jmap-proto | 12 | 245 | 72 |
| CHANGELOG.md | 1 | 160 | 5 |
| crates/calcard | 6 | 98 | 24 |
| crates/imap-proto | 7 | 54 | 27 |
| crates/managesieve | 5 | 50 | 25 |
| crates/trc | 6 | 45 | 21 |
| crates/utils | 3 | 54 | 8 |
| crates/pop3 | 3 | 40 | 19 |
| crates/dav-proto | 4 | 40 | 10 |
| Dockerfile.build | 1 | 4 | 59 |
| .github (workflows) | 1 | 5 | 20 |
| crates/http-proto | 2 | 21 | 3 |
| crates/smtp-proto | 3 | 22 | 5 |
| remaining 18 groups (install.sh +5 -14, README.md +7 -5, crates/directory 3 files +7 -3, Cargo.toml +5 -4, crates/main 2 files +6 -3, crates/nlp 2 files +5 -1, resources 2 files +2 -2, crates/spam-filter, Dockerfile, crates/smtp-report each +2 -2, docker-bake.hcl +1 -2, crates/telemetry, crates/jmap-tools, crates/text-extract, crates/types, crates/coordinator, crates/s3, crates/crypto each +1 -1) | 23 | 51 | 47 |
| **TOTAL** | **304** | **13100** | **5406** |

`crates/registry` is the biggest single jump because `schema/structs_impl.rs` is
generated code for the new 1.2 settings objects (`x:MailRule`, `x:BlockedSender`,
`x:SafeSender`, `x:CalendarSettings`, `x:Exchange`, `exchange` cache sizes).

## Manual decisions recorded during the merge

- upstream deleted in 1.2, fork has local edits: Dockerfile.fdb
- fork deleted this upstream file, decide: UPGRADING/v0_04.md
- fork deleted this upstream file, decide: UPGRADING/v0_05.md
- fork deleted this upstream file, decide: UPGRADING/v0_06.md
- fork deleted this upstream file, decide: UPGRADING/v0_07.md
- fork deleted this upstream file, decide: UPGRADING/v0_08.md
- fork deleted this upstream file, decide: UPGRADING/v0_09.md
- fork deleted this upstream file, decide: UPGRADING/v0_10.md
- fork deleted this upstream file, decide: UPGRADING/v0_11.md
- fork deleted this upstream file, decide: UPGRADING/v0_12.md
- fork deleted this upstream file, decide: UPGRADING/v0_13.md
- fork deleted this upstream file, decide: UPGRADING/v0_14.md
- fork deleted this upstream file, decide: UPGRADING/v0_15.md
- fork deleted this upstream file, decide: UPGRADING/v0_16.md
- fork deleted this upstream file, decide: crates/scim-proto/Cargo.toml
- fork deleted this upstream file, decide: crates/scim/Cargo.toml

## Conflict regions per file (17 files, 27 regions)

- `.github/workflows/ci.yml` — 3 region(s)
- `Cargo.lock` — 2 region(s)
- `Cargo.toml` — 2 region(s)
- `Dockerfile` — 1 region(s)
- `Dockerfile.build` — 3 region(s)
- `README.md` — 1 region(s)
- `crates/common/Cargo.toml` — 1 region(s)
- `crates/common/src/config/server/listener.rs` — 1 region(s)
- `crates/http/Cargo.toml` — 2 region(s)
- `crates/http/src/api/mod.rs` — 1 region(s)
- `crates/main/Cargo.toml` — 3 region(s)
- `crates/managesieve/Cargo.toml` — 1 region(s)
- `crates/pop3/Cargo.toml` — 1 region(s)
- `crates/services/Cargo.toml` — 1 region(s)
- `crates/smtp/Cargo.toml` — 1 region(s)
- `crates/store/Cargo.toml` — 1 region(s)
- `install.sh` — 2 region(s)

## What each conflict region became

| file | region | decision |
|---|---|---|
| `Cargo.toml` | 1, 2 | workspace `members` and `default-members`: added `crates/exchange-proto` + `crates/exchange`, did **not** add upstream's `crates/scim-proto` / `crates/scim` (SCIM is SEL-only in this fork) |
| `crates/main/Cargo.toml` | 1 | upstream `license = "AGPL-3.0-only"` + `version = "1.2.0"` adopted (fork was already AGPL-only) |
| `crates/main/Cargo.toml` | 2 | `default = ["rocks", "keep", "exchange"]` — fork list plus upstream's new `exchange`, upstream's commented-out `enterprise` variant dropped |
| `crates/main/Cargo.toml` | 3 | kept upstream's new `exchange = ["http/exchange", "services/exchange"]`, deleted upstream's `enterprise = [...]` |
| `crates/common/Cargo.toml` | 1 | kept `exchange = ["store/exchange"]`, deleted `enterprise = [...]` |
| `crates/http/Cargo.toml` | 1 | kept upstream's new optional dependency `exchange = { path = "../exchange", optional = true }`, kept the fork's removal of the `scim` dependency |
| `crates/http/Cargo.toml` | 2 | deleted upstream's `enterprise = [...]` feature line |
| `crates/store/Cargo.toml` | 1 | kept `exchange = []`, deleted `enterprise = [...]` |
| `crates/services/Cargo.toml` | 1 | kept `exchange = ["dep:exchange", "common/exchange"]`, deleted `enterprise = [...]` |
| `crates/pop3/Cargo.toml` | 1 | deleted upstream's `enterprise` feature line |
| `crates/managesieve/Cargo.toml` | 1 | deleted upstream's `enterprise` feature line |
| `crates/smtp/Cargo.toml` | 1 | upstream `license = "AGPL-3.0-only"` + `version = "1.2.0"` adopted, fork description kept |
| `crates/common/src/config/server/listener.rs` | 1 | took upstream 1.2's new `recovery_mode_addr()` (replaces the old `recovery_mode_port()`), then renamed its env vars to `GNOPPIX_MAIL_RECOVERY_MODE_BIND` / `GNOPPIX_MAIL_RECOVERY_MODE_PORT` |
| `crates/http/src/api/mod.rs` | 1 | took upstream 1.2's new `unauthorized()` (lazily resolved `resource_metadata`, `AuthChallenge::Basic` branch), Bearer realm changed to `"Gnoppix Mail"` |
| `Cargo.lock` | 1, 2 | took upstream 1.2's lock wholesale, then: dropped `scim` and `scim-proto` packages, dropped the fork's stale 1.1.1 `gnoppix-mail` block, renamed upstream's `stalwart` package to `gnoppix-mail` 1.2.0 and removed `"scim"` dep lines from every dependency list |
| `Dockerfile` | 1 | `cargo chef cook` + `cargo build` lines: `-p gnoppix-mail`, features `"sqlite postgres mysql rocks foundationdb s3 redis keep azure nats exchange"` (no `enterprise`) |
| `Dockerfile.build` | 1 | cook line uses `-p gnoppix-mail` with the same feature list |
| `Dockerfile.build` | 2 | the whole "Build FoundationDB version" stage (libfdb_c download + arch switch) removed, matching upstream 1.2 |
| `Dockerfile.build` | 3 | `cargo zigbuild ... -p gnoppix-mail` + `mv .../release/gnoppix-mail /app/artifact/gnoppix-mail` |
| `.github/workflows/ci.yml` | 1, 2, 3 | all three build invocations → `-p gnoppix-mail` with the fork feature list, artifacts renamed `gnoppix-mail` / `gnoppix-mail.exe`, upstream's commented-out FoundationDB Edition job block dropped |
| `install.sh` | 1 | dropped the `--fdb` component selection (no separate FDB artifact in 1.2), kept the fork's `gnoppix-mail` component name |
| `install.sh` | 2 | single artifact path `gnoppix-mail-${arch}.tar.gz` from `media.gnoppix.org/gnoppix-mail/latest` |
| `README.md` | 1 | kept the fork's README (upstream's origin/licensing wording not merged in) |

### added: 711 files

- **crates/exchange-proto** (313)
  - `crates/exchange-proto/Cargo.toml`
  - `crates/exchange-proto/src/autodiscover/headers.rs`
  - `crates/exchange-proto/src/autodiscover/mobilesync.rs`
  - `crates/exchange-proto/src/autodiscover/mod.rs`
  - `crates/exchange-proto/src/autodiscover/pox/mod.rs`
  - `crates/exchange-proto/src/autodiscover/pox/model.rs`
  - `crates/exchange-proto/src/autodiscover/pox/write.rs`
  - `crates/exchange-proto/src/autodiscover/settings.rs`
  - `crates/exchange-proto/src/autodiscover/soap/mod.rs`
  - `crates/exchange-proto/src/autodiscover/soap/parse.rs`
  - `crates/exchange-proto/src/autodiscover/soap/write.rs`
  - `crates/exchange-proto/src/autodiscover/v2.rs`
  - `crates/exchange-proto/src/common/base64.rs`
  - `crates/exchange-proto/src/common/guid.rs`
  - `crates/exchange-proto/src/common/mod.rs`
  - `crates/exchange-proto/src/common/reader.rs`
  - `crates/exchange-proto/src/common/time.rs`
  - `crates/exchange-proto/src/common/token.rs`
  - `crates/exchange-proto/src/common/utf16.rs`
  - `crates/exchange-proto/src/common/writer.rs`
  - `crates/exchange-proto/src/common/xml.rs`
  - `crates/exchange-proto/src/convert/address.rs`
  - `crates/exchange-proto/src/convert/blob/goid.rs`
  - `crates/exchange-proto/src/convert/blob/mod.rs`
  - `crates/exchange-proto/src/convert/blob/recur/mod.rs`
  - `crates/exchange-proto/src/convert/blob/recur/rrule.rs`
  - `crates/exchange-proto/src/convert/blob/recur/task.rs`
  - `crates/exchange-proto/src/convert/blob/tz/mod.rs`
  - `crates/exchange-proto/src/convert/blob/tz/windows.rs`
  - `crates/exchange-proto/src/convert/category.rs`
  - `crates/exchange-proto/src/convert/context.rs`
  - `crates/exchange-proto/src/convert/conversation.rs`
  - `crates/exchange-proto/src/convert/ical/alarm.rs`
  - `crates/exchange-proto/src/convert/ical/attendees.rs`
  - `crates/exchange-proto/src/convert/ical/eas.rs`
  - `crates/exchange-proto/src/convert/ical/eas/event.rs`
  - `crates/exchange-proto/src/convert/ical/eas/event/change.rs`
  - `crates/exchange-proto/src/convert/ical/eas/meeting.rs`
  - `crates/exchange-proto/src/convert/ical/eas/recur.rs`
  - `crates/exchange-proto/src/convert/ical/eas/todo.rs`
  - `crates/exchange-proto/src/convert/ical/forward.rs`
  - `crates/exchange-proto/src/convert/ical/itip.rs`
  - `crates/exchange-proto/src/convert/ical/meeting.rs`
  - `crates/exchange-proto/src/convert/ical/mod.rs`
  - `crates/exchange-proto/src/convert/ical/occurrences.rs`
  - `crates/exchange-proto/src/convert/ical/participation.rs`
  - `crates/exchange-proto/src/convert/ical/patch.rs`
  - `crates/exchange-proto/src/convert/ical/props.rs`
  - `crates/exchange-proto/src/convert/ical/series.rs`
  - `crates/exchange-proto/src/convert/ical/signal.rs`
  - `crates/exchange-proto/src/convert/ical/task/complete.rs`
  - `crates/exchange-proto/src/convert/ical/task/mod.rs`
  - `crates/exchange-proto/src/convert/ical/task/patch.rs`
  - `crates/exchange-proto/src/convert/ical/task/to_message.rs`
  - `crates/exchange-proto/src/convert/ical/to_message.rs`
  - `crates/exchange-proto/src/convert/mime/body.rs`
  - `crates/exchange-proto/src/convert/mime/export.rs`
  - `crates/exchange-proto/src/convert/mime/fingerprint.rs`
  - `crates/exchange-proto/src/convert/mime/import.rs`
  - `crates/exchange-proto/src/convert/mime/mdn.rs`
  - `crates/exchange-proto/src/convert/mime/media_type.rs`
  - `crates/exchange-proto/src/convert/mime/mod.rs`
  - `crates/exchange-proto/src/convert/mime/smime.rs`
  - `crates/exchange-proto/src/convert/mod.rs`
  - `crates/exchange-proto/src/convert/model.rs`
  - `crates/exchange-proto/src/convert/roaming.rs`
  - `crates/exchange-proto/src/convert/rtf/encode.rs`
  - `crates/exchange-proto/src/convert/rtf/lzfu.rs`
  - `crates/exchange-proto/src/convert/rtf/mod.rs`
  - `crates/exchange-proto/src/convert/rtf/text.rs`
  - `crates/exchange-proto/src/convert/tags.rs`
  - `crates/exchange-proto/src/convert/tnef/message.rs`
  - `crates/exchange-proto/src/convert/tnef/mod.rs`
  - `crates/exchange-proto/src/convert/tnef/props.rs`
  - `crates/exchange-proto/src/convert/vcard/distlist.rs`
  - `crates/exchange-proto/src/convert/vcard/eas.rs`
  - `crates/exchange-proto/src/convert/vcard/mod.rs`
  - `crates/exchange-proto/src/convert/vcard/patch.rs`
  - `crates/exchange-proto/src/convert/vcard/props.rs`
  - `crates/exchange-proto/src/convert/vcard/related.rs`
  - `crates/exchange-proto/src/convert/vcard/sink.rs`
  - `crates/exchange-proto/src/convert/vcard/to_message.rs`
  - `crates/exchange-proto/src/convert/work_hours.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/base.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/calendar.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/contact.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/email.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/mod.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/note.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/rights.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/sms.rs`
  - `crates/exchange-proto/src/eas/commands/appdata/task.rs`
  - `crates/exchange-proto/src/eas/commands/find.rs`
  - `crates/exchange-proto/src/eas/commands/folder.rs`
  - `crates/exchange-proto/src/eas/commands/get_item_estimate.rs`
  - `crates/exchange-proto/src/eas/commands/item_operations.rs`
  - `crates/exchange-proto/src/eas/commands/meeting_response.rs`
  - `crates/exchange-proto/src/eas/commands/mod.rs`
  - `crates/exchange-proto/src/eas/commands/move_items.rs`
  - `crates/exchange-proto/src/eas/commands/ping.rs`
  - `crates/exchange-proto/src/eas/commands/provision.rs`
  - `crates/exchange-proto/src/eas/commands/resolve_recipients.rs`
  - `crates/exchange-proto/src/eas/commands/search.rs`
  - `crates/exchange-proto/src/eas/commands/send_mail.rs`
  - `crates/exchange-proto/src/eas/commands/settings.rs`
  - `crates/exchange-proto/src/eas/commands/sync/mod.rs`
  - `crates/exchange-proto/src/eas/commands/sync/options.rs`
  - `crates/exchange-proto/src/eas/commands/sync/response.rs`
  - `crates/exchange-proto/src/eas/commands/validate_cert.rs`
  - `crates/exchange-proto/src/eas/http.rs`
  - `crates/exchange-proto/src/eas/mod.rs`
  - `crates/exchange-proto/src/eas/multipart.rs`
  - `crates/exchange-proto/src/eas/status.rs`
  - `crates/exchange-proto/src/eas/tokens.rs`
  - `crates/exchange-proto/src/eas/tokens/table.rs`
  - `crates/exchange-proto/src/eas/types.rs`
  - `crates/exchange-proto/src/eas/wbxml/decoder.rs`
  - `crates/exchange-proto/src/eas/wbxml/dom.rs`
  - `crates/exchange-proto/src/eas/wbxml/encoder.rs`
  - `crates/exchange-proto/src/eas/wbxml/mod.rs`
  - `crates/exchange-proto/src/eas/wbxml/segments.rs`
  - `crates/exchange-proto/src/ews/bulk.rs`
  - `crates/exchange-proto/src/ews/calendar.rs`
  - `crates/exchange-proto/src/ews/calendar/rule.rs`
  - `crates/exchange-proto/src/ews/calendar/write.rs`
  - `crates/exchange-proto/src/ews/contact.rs`
  - `crates/exchange-proto/src/ews/contact/write.rs`
  - `crates/exchange-proto/src/ews/envelope.rs`
  - `crates/exchange-proto/src/ews/fault.rs`
  - `crates/exchange-proto/src/ews/header.rs`
  - `crates/exchange-proto/src/ews/html.rs`
  - `crates/exchange-proto/src/ews/html/budget.rs`
  - `crates/exchange-proto/src/ews/item_edit.rs`
  - `crates/exchange-proto/src/ews/mod.rs`
  - `crates/exchange-proto/src/ews/operation/mod.rs`
  - `crates/exchange-proto/src/ews/operation/table.rs`
  - `crates/exchange-proto/src/ews/parser.rs`
  - `crates/exchange-proto/src/ews/persona/contact.rs`
  - `crates/exchange-proto/src/ews/persona/mod.rs`
  - `crates/exchange-proto/src/ews/requests/attachment.rs`
  - `crates/exchange-proto/src/ews/requests/availability.rs`
  - `crates/exchange-proto/src/ews/requests/bulk.rs`
  - `crates/exchange-proto/src/ews/requests/config.rs`
  - `crates/exchange-proto/src/ews/requests/conversation.rs`
  - `crates/exchange-proto/src/ews/requests/delegate.rs`
  - `crates/exchange-proto/src/ews/requests/dispatch.rs`
  - `crates/exchange-proto/src/ews/requests/find.rs`
  - `crates/exchange-proto/src/ews/requests/folder.rs`
  - `crates/exchange-proto/src/ews/requests/item.rs`
  - `crates/exchange-proto/src/ews/requests/mailtips.rs`
  - `crates/exchange-proto/src/ews/requests/mod.rs`
  - `crates/exchange-proto/src/ews/requests/notification.rs`
  - `crates/exchange-proto/src/ews/requests/oof.rs`
  - `crates/exchange-proto/src/ews/requests/people.rs`
  - `crates/exchange-proto/src/ews/requests/prelude.rs`
  - `crates/exchange-proto/src/ews/requests/reminder.rs`
  - `crates/exchange-proto/src/ews/requests/resolve.rs`
  - `crates/exchange-proto/src/ews/requests/rules.rs`
  - `crates/exchange-proto/src/ews/requests/search.rs`
  - `crates/exchange-proto/src/ews/requests/sync.rs`
  - `crates/exchange-proto/src/ews/requests/target.rs`
  - `crates/exchange-proto/src/ews/responses/attachment.rs`
  - `crates/exchange-proto/src/ews/responses/availability.rs`
  - `crates/exchange-proto/src/ews/responses/config.rs`
  - `crates/exchange-proto/src/ews/responses/conversation.rs`
  - `crates/exchange-proto/src/ews/responses/delegate.rs`
  - `crates/exchange-proto/src/ews/responses/folder.rs`
  - `crates/exchange-proto/src/ews/responses/item.rs`
  - `crates/exchange-proto/src/ews/responses/mailtips.rs`
  - `crates/exchange-proto/src/ews/responses/mod.rs`
  - `crates/exchange-proto/src/ews/responses/notification.rs`
  - `crates/exchange-proto/src/ews/responses/oof.rs`
  - `crates/exchange-proto/src/ews/responses/people.rs`
  - `crates/exchange-proto/src/ews/responses/reminder.rs`
  - `crates/exchange-proto/src/ews/responses/resolve.rs`
  - `crates/exchange-proto/src/ews/responses/rules.rs`
  - `crates/exchange-proto/src/ews/responses/sync.rs`
  - `crates/exchange-proto/src/ews/schema/enums.rs`
  - `crates/exchange-proto/src/ews/schema/field_uri.rs`
  - `crates/exchange-proto/src/ews/schema/folder_name.rs`
  - `crates/exchange-proto/src/ews/schema/mod.rs`
  - `crates/exchange-proto/src/ews/schema/prop_set.rs`
  - `crates/exchange-proto/src/ews/schema/prop_type.rs`
  - `crates/exchange-proto/src/ews/schema/response_code.rs`
  - `crates/exchange-proto/src/ews/schema/version.rs`
  - `crates/exchange-proto/src/ews/task.rs`
  - `crates/exchange-proto/src/ews/task/write.rs`
  - `crates/exchange-proto/src/ews/types/address.rs`
  - `crates/exchange-proto/src/ews/types/availability.rs`
  - `crates/exchange-proto/src/ews/types/bulk.rs`
  - `crates/exchange-proto/src/ews/types/change.rs`
  - `crates/exchange-proto/src/ews/types/common.rs`
  - `crates/exchange-proto/src/ews/types/config.rs`
  - `crates/exchange-proto/src/ews/types/conversation.rs`
  - `crates/exchange-proto/src/ews/types/delegate.rs`
  - `crates/exchange-proto/src/ews/types/folder.rs`
  - `crates/exchange-proto/src/ews/types/generated.rs`
  - `crates/exchange-proto/src/ews/types/ids.rs`
  - `crates/exchange-proto/src/ews/types/item/attachment.rs`
  - `crates/exchange-proto/src/ews/types/item/calendar.rs`
  - `crates/exchange-proto/src/ews/types/item/contact.rs`
  - `crates/exchange-proto/src/ews/types/item/mod.rs`
  - `crates/exchange-proto/src/ews/types/item/response.rs`
  - `crates/exchange-proto/src/ews/types/item/task.rs`
  - `crates/exchange-proto/src/ews/types/mailtip.rs`
  - `crates/exchange-proto/src/ews/types/mod.rs`
  - `crates/exchange-proto/src/ews/types/oof.rs`
  - `crates/exchange-proto/src/ews/types/path.rs`
  - `crates/exchange-proto/src/ews/types/persona.rs`
  - `crates/exchange-proto/src/ews/types/recurrence.rs`
  - `crates/exchange-proto/src/ews/types/reminder.rs`
  - `crates/exchange-proto/src/ews/types/response_extra.rs`
  - `crates/exchange-proto/src/ews/types/restriction.rs`
  - `crates/exchange-proto/src/ews/types/rule.rs`
  - `crates/exchange-proto/src/ews/types/search.rs`
  - `crates/exchange-proto/src/ews/types/shape.rs`
  - `crates/exchange-proto/src/ews/types/subscription.rs`
  - `crates/exchange-proto/src/ews/types/timezone.rs`
  - `crates/exchange-proto/src/ews/types/value.rs`
  - `crates/exchange-proto/src/ews/types/view.rs`
  - `crates/exchange-proto/src/ews/types/xprop.rs`
  - `crates/exchange-proto/src/ews/version.rs`
  - `crates/exchange-proto/src/ics/flags.rs`
  - `crates/exchange-proto/src/ics/fx/copy.rs`
  - `crates/exchange-proto/src/ics/fx/decoder.rs`
  - `crates/exchange-proto/src/ics/fx/encoder.rs`
  - `crates/exchange-proto/src/ics/fx/marker.rs`
  - `crates/exchange-proto/src/ics/fx/mod.rs`
  - `crates/exchange-proto/src/ics/globset.rs`
  - `crates/exchange-proto/src/ics/idset.rs`
  - `crates/exchange-proto/src/ics/mod.rs`
  - `crates/exchange-proto/src/ics/pcl.rs`
  - `crates/exchange-proto/src/ics/state.rs`
  - `crates/exchange-proto/src/ids/eas.rs`
  - `crates/exchange-proto/src/ids/eid.rs`
  - `crates/exchange-proto/src/ids/entryid.rs`
  - `crates/exchange-proto/src/ids/essdn.rs`
  - `crates/exchange-proto/src/ids/ews.rs`
  - `crates/exchange-proto/src/ids/mid.rs`
  - `crates/exchange-proto/src/ids/mod.rs`
  - `crates/exchange-proto/src/ids/token.rs`
  - `crates/exchange-proto/src/ids/xid.rs`
  - `crates/exchange-proto/src/lib.rs`
  - `crates/exchange-proto/src/mapi/aux_buffer.rs`
  - `crates/exchange-proto/src/mapi/ec.rs`
  - `crates/exchange-proto/src/mapi/emsmdb.rs`
  - `crates/exchange-proto/src/mapi/error.rs`
  - `crates/exchange-proto/src/mapi/http.rs`
  - `crates/exchange-proto/src/mapi/junk_rule.rs`
  - `crates/exchange-proto/src/mapi/lzxpress.rs`
  - `crates/exchange-proto/src/mapi/mod.rs`
  - `crates/exchange-proto/src/mapi/notify.rs`
  - `crates/exchange-proto/src/mapi/nspi/abk.rs`
  - `crates/exchange-proto/src/mapi/nspi/arrays.rs`
  - `crates/exchange-proto/src/mapi/nspi/error.rs`
  - `crates/exchange-proto/src/mapi/nspi/minid.rs`
  - `crates/exchange-proto/src/mapi/nspi/mod.rs`
  - `crates/exchange-proto/src/mapi/nspi/stat.rs`
  - `crates/exchange-proto/src/mapi/nspi/tags.rs`
  - `crates/exchange-proto/src/mapi/nspi/verbs.rs`
  - `crates/exchange-proto/src/mapi/prop/canonical.rs`
  - `crates/exchange-proto/src/mapi/prop/code_page.rs`
  - `crates/exchange-proto/src/mapi/prop/codec.rs`
  - `crates/exchange-proto/src/mapi/prop/mod.rs`
  - `crates/exchange-proto/src/mapi/prop/name.rs`
  - `crates/exchange-proto/src/mapi/prop/owned.rs`
  - `crates/exchange-proto/src/mapi/prop/row.rs`
  - `crates/exchange-proto/src/mapi/prop/seed.rs`
  - `crates/exchange-proto/src/mapi/prop/seed_table.rs`
  - `crates/exchange-proto/src/mapi/prop/tag.rs`
  - `crates/exchange-proto/src/mapi/prop/tagged.rs`
  - `crates/exchange-proto/src/mapi/prop/tags.rs`
  - `crates/exchange-proto/src/mapi/prop/value.rs`
  - `crates/exchange-proto/src/mapi/recipient.rs`
  - `crates/exchange-proto/src/mapi/restriction.rs`
  - `crates/exchange-proto/src/mapi/rop/buffer.rs`
  - `crates/exchange-proto/src/mapi/rop/error.rs`
  - `crates/exchange-proto/src/mapi/rop/header.rs`
  - `crates/exchange-proto/src/mapi/rop/ids.rs`
  - `crates/exchange-proto/src/mapi/rop/mod.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/dispatch.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/ics.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/manual.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/mod.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/props.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/store.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/stubs.rs`
  - `crates/exchange-proto/src/mapi/rop/requests/tables.rs`
  - `crates/exchange-proto/src/mapi/rop/responses/ics.rs`
  - `crates/exchange-proto/src/mapi/rop/responses/manual.rs`
  - `crates/exchange-proto/src/mapi/rop/responses/mod.rs`
  - `crates/exchange-proto/src/mapi/rop/responses/props.rs`
  - `crates/exchange-proto/src/mapi/rop/responses/store.rs`
  - `crates/exchange-proto/src/mapi/rop/responses/tables.rs`
  - `crates/exchange-proto/src/mapi/rop/views.rs`
  - `crates/exchange-proto/src/mapi/rop/writer.rs`
  - `crates/exchange-proto/src/mapi/rpc_ext.rs`
  - `crates/exchange-proto/src/mapi/rule.rs`
  - `crates/exchange-proto/src/mapi/rule_logic.rs`
  - `crates/exchange-proto/src/mapi/rule_logic/message.rs`
  - `crates/exchange-proto/src/mapi/rule_logic/people.rs`
  - `crates/exchange-proto/src/mapi/sort.rs`
  - `crates/exchange-proto/src/mapi/stream.rs`
  - `crates/exchange-proto/src/oab/lzx.rs`
  - `crates/exchange-proto/src/oab/manifest.rs`
  - `crates/exchange-proto/src/oab/mod.rs`
  - `crates/exchange-proto/src/oab/path.rs`
  - `crates/exchange-proto/src/oab/writer.rs`
  - `crates/exchange-proto/src/rules/mod.rs`
  - `crates/exchange-proto/src/xml/mod.rs`
  - `crates/exchange-proto/src/xml/tokenizer.rs`
  - `crates/exchange-proto/src/xml/value.rs`
  - `crates/exchange-proto/src/xml/writer.rs`

- **crates/exchange** (246)
  - `crates/exchange/Cargo.toml`
  - `crates/exchange/src/autodiscover/json.rs`
  - `crates/exchange/src/autodiscover/mod.rs`
  - `crates/exchange/src/autodiscover/pox.rs`
  - `crates/exchange/src/autodiscover/soap.rs`
  - `crates/exchange/src/cache.rs`
  - `crates/exchange/src/contact_group.rs`
  - `crates/exchange/src/eas/compose.rs`
  - `crates/exchange/src/eas/context.rs`
  - `crates/exchange/src/eas/convert/body.rs`
  - `crates/exchange/src/eas/convert/compose.rs`
  - `crates/exchange/src/eas/convert/email.rs`
  - `crates/exchange/src/eas/convert/event.rs`
  - `crates/exchange/src/eas/convert/flag.rs`
  - `crates/exchange/src/eas/convert/mod.rs`
  - `crates/exchange/src/eas/device.rs`
  - `crates/exchange/src/eas/directory.rs`
  - `crates/exchange/src/eas/find.rs`
  - `crates/exchange/src/eas/folder_id.rs`
  - `crates/exchange/src/eas/folder_sync.rs`
  - `crates/exchange/src/eas/folder_write.rs`
  - `crates/exchange/src/eas/get_item_estimate.rs`
  - `crates/exchange/src/eas/groupware_search.rs`
  - `crates/exchange/src/eas/item_operations.rs`
  - `crates/exchange/src/eas/mail_search.rs`
  - `crates/exchange/src/eas/meeting_response.rs`
  - `crates/exchange/src/eas/mod.rs`
  - `crates/exchange/src/eas/move_items.rs`
  - `crates/exchange/src/eas/oof.rs`
  - `crates/exchange/src/eas/ping.rs`
  - `crates/exchange/src/eas/provision.rs`
  - `crates/exchange/src/eas/resolve_recipients.rs`
  - `crates/exchange/src/eas/response.rs`
  - `crates/exchange/src/eas/search.rs`
  - `crates/exchange/src/eas/settings.rs`
  - `crates/exchange/src/eas/sync/changes.rs`
  - `crates/exchange/src/eas/sync/email.rs`
  - `crates/exchange/src/eas/sync/estimate.rs`
  - `crates/exchange/src/eas/sync/groupware.rs`
  - `crates/exchange/src/eas/sync/groupware_write.rs`
  - `crates/exchange/src/eas/sync/meetings.rs`
  - `crates/exchange/src/eas/sync/mod.rs`
  - `crates/exchange/src/eas/sync/note_write.rs`
  - `crates/exchange/src/eas/sync/state.rs`
  - `crates/exchange/src/eas/wait.rs`
  - `crates/exchange/src/ews/availability.rs`
  - `crates/exchange/src/ews/availability/suggest.rs`
  - `crates/exchange/src/ews/calendar/find.rs`
  - `crates/exchange/src/ews/calendar/instance.rs`
  - `crates/exchange/src/ews/calendar/invitation.rs`
  - `crates/exchange/src/ews/calendar/mod.rs`
  - `crates/exchange/src/ews/calendar/sent.rs`
  - `crates/exchange/src/ews/calendar/view.rs`
  - `crates/exchange/src/ews/calendar/write.rs`
  - `crates/exchange/src/ews/config/fai.rs`
  - `crates/exchange/src/ews/config/mod.rs`
  - `crates/exchange/src/ews/config/streams.rs`
  - `crates/exchange/src/ews/contact/find.rs`
  - `crates/exchange/src/ews/contact/group.rs`
  - `crates/exchange/src/ews/contact/list.rs`
  - `crates/exchange/src/ews/contact/mod.rs`
  - `crates/exchange/src/ews/contact/resolve.rs`
  - `crates/exchange/src/ews/contact/sync.rs`
  - `crates/exchange/src/ews/contact/write.rs`
  - `crates/exchange/src/ews/context.rs`
  - `crates/exchange/src/ews/convert_id.rs`
  - `crates/exchange/src/ews/delegate.rs`
  - `crates/exchange/src/ews/delegate/folders.rs`
  - `crates/exchange/src/ews/delegate/rule.rs`
  - `crates/exchange/src/ews/directory.rs`
  - `crates/exchange/src/ews/filter.rs`
  - `crates/exchange/src/ews/folder/copy.rs`
  - `crates/exchange/src/ews/folder/get.rs`
  - `crates/exchange/src/ews/folder/mod.rs`
  - `crates/exchange/src/ews/folder/props.rs`
  - `crates/exchange/src/ews/folder/sync.rs`
  - `crates/exchange/src/ews/folder/write.rs`
  - `crates/exchange/src/ews/groupware.rs`
  - `crates/exchange/src/ews/groupware/find.rs`
  - `crates/exchange/src/ews/groupware/items.rs`
  - `crates/exchange/src/ews/groupware/write.rs`
  - `crates/exchange/src/ews/impersonation.rs`
  - `crates/exchange/src/ews/item/attach.rs`
  - `crates/exchange/src/ews/item/attachment.rs`
  - `crates/exchange/src/ews/item/bulk/associated.rs`
  - `crates/exchange/src/ews/item/bulk/email.rs`
  - `crates/exchange/src/ews/item/bulk/export.rs`
  - `crates/exchange/src/ews/item/bulk/mod.rs`
  - `crates/exchange/src/ews/item/bulk/native.rs`
  - `crates/exchange/src/ews/item/bulk/upload.rs`
  - `crates/exchange/src/ews/item/content.rs`
  - `crates/exchange/src/ews/item/conversation/find.rs`
  - `crates/exchange/src/ews/item/conversation/items.rs`
  - `crates/exchange/src/ews/item/conversation/mod.rs`
  - `crates/exchange/src/ews/item/create.rs`
  - `crates/exchange/src/ews/item/edit.rs`
  - `crates/exchange/src/ews/item/fields.rs`
  - `crates/exchange/src/ews/item/find.rs`
  - `crates/exchange/src/ews/item/get.rs`
  - `crates/exchange/src/ews/item/mod.rs`
  - `crates/exchange/src/ews/item/props.rs`
  - `crates/exchange/src/ews/item/recipients.rs`
  - `crates/exchange/src/ews/item/render.rs`
  - `crates/exchange/src/ews/item/send.rs`
  - `crates/exchange/src/ews/item/sync.rs`
  - `crates/exchange/src/ews/item/transfer.rs`
  - `crates/exchange/src/ews/item/update.rs`
  - `crates/exchange/src/ews/item/write.rs`
  - `crates/exchange/src/ews/mod.rs`
  - `crates/exchange/src/ews/notify/groupware_log.rs`
  - `crates/exchange/src/ews/notify/mod.rs`
  - `crates/exchange/src/ews/notify/scan.rs`
  - `crates/exchange/src/ews/notify/stream.rs`
  - `crates/exchange/src/ews/notify/subscription.rs`
  - `crates/exchange/src/ews/oof.rs`
  - `crates/exchange/src/ews/people.rs`
  - `crates/exchange/src/ews/reminder.rs`
  - `crates/exchange/src/ews/reply.rs`
  - `crates/exchange/src/ews/rules.rs`
  - `crates/exchange/src/ews/search.rs`
  - `crates/exchange/src/ews/service.rs`
  - `crates/exchange/src/ews/target.rs`
  - `crates/exchange/src/ews/task/find.rs`
  - `crates/exchange/src/ews/task/mod.rs`
  - `crates/exchange/src/ews/task/write.rs`
  - `crates/exchange/src/ews/timezone.rs`
  - `crates/exchange/src/folders/access.rs`
  - `crates/exchange/src/folders/build.rs`
  - `crates/exchange/src/folders/copy.rs`
  - `crates/exchange/src/folders/mod.rs`
  - `crates/exchange/src/folders/rights.rs`
  - `crates/exchange/src/folders/tree.rs`
  - `crates/exchange/src/folders/write/acl.rs`
  - `crates/exchange/src/folders/write/groupware.rs`
  - `crates/exchange/src/folders/write/mailbox.rs`
  - `crates/exchange/src/folders/write/mod.rs`
  - `crates/exchange/src/folders/write/virtual_folder.rs`
  - `crates/exchange/src/groupware_move.rs`
  - `crates/exchange/src/groupware_write.rs`
  - `crates/exchange/src/groupware_write/card.rs`
  - `crates/exchange/src/groupware_write/event.rs`
  - `crates/exchange/src/groupware_write/event_edit.rs`
  - `crates/exchange/src/groupware_write/meeting.rs`
  - `crates/exchange/src/identity.rs`
  - `crates/exchange/src/junk.rs`
  - `crates/exchange/src/lib.rs`
  - `crates/exchange/src/mail.rs`
  - `crates/exchange/src/mail/category.rs`
  - `crates/exchange/src/mail_copy.rs`
  - `crates/exchange/src/mapi/emsmdb/access.rs`
  - `crates/exchange/src/mapi/emsmdb/cache.rs`
  - `crates/exchange/src/mapi/emsmdb/copy.rs`
  - `crates/exchange/src/mapi/emsmdb/execute.rs`
  - `crates/exchange/src/mapi/emsmdb/folder.rs`
  - `crates/exchange/src/mapi/emsmdb/folder_permissions.rs`
  - `crates/exchange/src/mapi/emsmdb/folder_store.rs`
  - `crates/exchange/src/mapi/emsmdb/folder_write.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/content.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/destination.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/hierarchy.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/import.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/import_fai.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/import_groupware.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/mod.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/plan.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/source.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/source/folder.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/stream.rs`
  - `crates/exchange/src/mapi/emsmdb/ics/upload.rs`
  - `crates/exchange/src/mapi/emsmdb/logon.rs`
  - `crates/exchange/src/mapi/emsmdb/message/attach_row.rs`
  - `crates/exchange/src/mapi/emsmdb/message/distlist.rs`
  - `crates/exchange/src/mapi/emsmdb/message/early_reply.rs`
  - `crates/exchange/src/mapi/emsmdb/message/edit.rs`
  - `crates/exchange/src/mapi/emsmdb/message/fai.rs`
  - `crates/exchange/src/mapi/emsmdb/message/groupware_import.rs`
  - `crates/exchange/src/mapi/emsmdb/message/groupware_move.rs`
  - `crates/exchange/src/mapi/emsmdb/message/groupware_save.rs`
  - `crates/exchange/src/mapi/emsmdb/message/import.rs`
  - `crates/exchange/src/mapi/emsmdb/message/load.rs`
  - `crates/exchange/src/mapi/emsmdb/message/meeting_copy.rs`
  - `crates/exchange/src/mapi/emsmdb/message/meeting_decline.rs`
  - `crates/exchange/src/mapi/emsmdb/message/mod.rs`
  - `crates/exchange/src/mapi/emsmdb/message/object_row.rs`
  - `crates/exchange/src/mapi/emsmdb/message/recipient_row.rs`
  - `crates/exchange/src/mapi/emsmdb/message/save.rs`
  - `crates/exchange/src/mapi/emsmdb/message/status.rs`
  - `crates/exchange/src/mapi/emsmdb/message/submit.rs`
  - `crates/exchange/src/mapi/emsmdb/message/write.rs`
  - `crates/exchange/src/mapi/emsmdb/mod.rs`
  - `crates/exchange/src/mapi/emsmdb/named.rs`
  - `crates/exchange/src/mapi/emsmdb/notify/events.rs`
  - `crates/exchange/src/mapi/emsmdb/notify/mod.rs`
  - `crates/exchange/src/mapi/emsmdb/notify/rows.rs`
  - `crates/exchange/src/mapi/emsmdb/props.rs`
  - `crates/exchange/src/mapi/emsmdb/read_flags.rs`
  - `crates/exchange/src/mapi/emsmdb/resolve.rs`
  - `crates/exchange/src/mapi/emsmdb/rules.rs`
  - `crates/exchange/src/mapi/emsmdb/search.rs`
  - `crates/exchange/src/mapi/emsmdb/staged.rs`
  - `crates/exchange/src/mapi/emsmdb/state.rs`
  - `crates/exchange/src/mapi/emsmdb/store.rs`
  - `crates/exchange/src/mapi/emsmdb/stream.rs`
  - `crates/exchange/src/mapi/emsmdb/stream_write.rs`
  - `crates/exchange/src/mapi/emsmdb/table/body.rs`
  - `crates/exchange/src/mapi/emsmdb/table/category.rs`
  - `crates/exchange/src/mapi/emsmdb/table/collapse.rs`
  - `crates/exchange/src/mapi/emsmdb/table/contents.rs`
  - `crates/exchange/src/mapi/emsmdb/table/filter.rs`
  - `crates/exchange/src/mapi/emsmdb/table/mod.rs`
  - `crates/exchange/src/mapi/emsmdb/table/permissions.rs`
  - `crates/exchange/src/mapi/emsmdb/table/rops.rs`
  - `crates/exchange/src/mapi/emsmdb/table/search.rs`
  - `crates/exchange/src/mapi/http.rs`
  - `crates/exchange/src/mapi/ids.rs`
  - `crates/exchange/src/mapi/mod.rs`
  - `crates/exchange/src/mapi/nspi/book.rs`
  - `crates/exchange/src/mapi/nspi/mod.rs`
  - `crates/exchange/src/mapi/nspi/page.rs`
  - `crates/exchange/src/mapi/nspi/props.rs`
  - `crates/exchange/src/mapi/nspi/scan.rs`
  - `crates/exchange/src/mapi/nspi/table.rs`
  - `crates/exchange/src/mapi/nspi/templates.rs`
  - `crates/exchange/src/mapi/session.rs`
  - `crates/exchange/src/mapi/text.rs`
  - `crates/exchange/src/oab/generate.rs`
  - `crates/exchange/src/oab/mod.rs`
  - `crates/exchange/src/oab/row.rs`
  - `crates/exchange/src/push.rs`
  - `crates/exchange/src/receipt.rs`
  - `crates/exchange/src/request.rs`
  - `crates/exchange/src/rules/map.rs`
  - `crates/exchange/src/rules/mod.rs`
  - `crates/exchange/src/rules/sidecar.rs`
  - `crates/exchange/src/session.rs`
  - `crates/exchange/src/store/account.rs`
  - `crates/exchange/src/store/alias.rs`
  - `crates/exchange/src/store/category.rs`
  - `crates/exchange/src/store/cleanup.rs`
  - `crates/exchange/src/store/eas.rs`
  - `crates/exchange/src/store/folder.rs`
  - `crates/exchange/src/store/mod.rs`
  - `crates/exchange/src/store/named.rs`
  - `crates/exchange/src/store/object.rs`
  - `crates/exchange/src/submit.rs`
  - `crates/exchange/src/vacation.rs`

- **crates/fdb** (110)
  - `crates/fdb/Cargo.toml`
  - `crates/fdb/NOTICE`
  - `crates/fdb/build.rs`
  - `crates/fdb/src/api/config.rs`
  - `crates/fdb/src/api/database.rs`
  - `crates/fdb/src/api/error.rs`
  - `crates/fdb/src/api/mod.rs`
  - `crates/fdb/src/api/page.rs`
  - `crates/fdb/src/api/range.rs`
  - `crates/fdb/src/api/read.rs`
  - `crates/fdb/src/api/transaction.rs`
  - `crates/fdb/src/api/version.rs`
  - `crates/fdb/src/client/balance.rs`
  - `crates/fdb/src/client/clock.rs`
  - `crates/fdb/src/client/cluster_file.rs`
  - `crates/fdb/src/client/commit.rs`
  - `crates/fdb/src/client/commit_buffer.rs`
  - `crates/fdb/src/client/commit_buffer/merge.rs`
  - `crates/fdb/src/client/commit_buffer/write_index.rs`
  - `crates/fdb/src/client/coordinator.rs`
  - `crates/fdb/src/client/cursor.rs`
  - `crates/fdb/src/client/dispatch.rs`
  - `crates/fdb/src/client/endpoint.rs`
  - `crates/fdb/src/client/expiry.rs`
  - `crates/fdb/src/client/grv.rs`
  - `crates/fdb/src/client/grv/timer.rs`
  - `crates/fdb/src/client/grv/timer/kqueue.rs`
  - `crates/fdb/src/client/grv/timer/resolution.rs`
  - `crates/fdb/src/client/grv/timer/timerfd.rs`
  - `crates/fdb/src/client/lagging.rs`
  - `crates/fdb/src/client/location.rs`
  - `crates/fdb/src/client/lookup.rs`
  - `crates/fdb/src/client/mod.rs`
  - `crates/fdb/src/client/proxies.rs`
  - `crates/fdb/src/client/read_version.rs`
  - `crates/fdb/src/client/retry.rs`
  - `crates/fdb/src/client/server.rs`
  - `crates/fdb/src/client/storage.rs`
  - `crates/fdb/src/client/transaction.rs`
  - `crates/fdb/src/codec/kv.rs`
  - `crates/fdb/src/codec/mod.rs`
  - `crates/fdb/src/codec/read.rs`
  - `crates/fdb/src/codec/transform.rs`
  - `crates/fdb/src/codec/uid.rs`
  - `crates/fdb/src/codec/write.rs`
  - `crates/fdb/src/lib.rs`
  - `crates/fdb/src/tls/config.rs`
  - `crates/fdb/src/tls/error.rs`
  - `crates/fdb/src/tls/material.rs`
  - `crates/fdb/src/tls/mod.rs`
  - `crates/fdb/src/tls/rules.rs`
  - `crates/fdb/src/tls/verifier.rs`
  - `crates/fdb/src/transport/burst.rs`
  - `crates/fdb/src/transport/config.rs`
  - `crates/fdb/src/transport/control.rs`
  - `crates/fdb/src/transport/error.rs`
  - `crates/fdb/src/transport/floor.rs`
  - `crates/fdb/src/transport/frame.rs`
  - `crates/fdb/src/transport/gate.rs`
  - `crates/fdb/src/transport/health.rs`
  - `crates/fdb/src/transport/keeper.rs`
  - `crates/fdb/src/transport/mod.rs`
  - `crates/fdb/src/transport/network.rs`
  - `crates/fdb/src/transport/peer.rs`
  - `crates/fdb/src/transport/protocol.rs`
  - `crates/fdb/src/transport/reader.rs`
  - `crates/fdb/src/transport/request.rs`
  - `crates/fdb/src/transport/rng.rs`
  - `crates/fdb/src/transport/slots.rs`
  - `crates/fdb/src/transport/writer.rs`
  - `crates/fdb/src/wire/api.rs`
  - `crates/fdb/src/wire/decode/client_dbinfo.rs`
  - `crates/fdb/src/wire/decode/commit_id.rs`
  - `crates/fdb/src/wire/decode/commit_proxy_interface.rs`
  - `crates/fdb/src/wire/decode/endpoint.rs`
  - `crates/fdb/src/wire/decode/get_key_reply.rs`
  - `crates/fdb/src/wire/decode/get_key_server_locations_reply.rs`
  - `crates/fdb/src/wire/decode/get_key_values_reply.rs`
  - `crates/fdb/src/wire/decode/get_key_values_stream_reply.rs`
  - `crates/fdb/src/wire/decode/get_read_version_reply.rs`
  - `crates/fdb/src/wire/decode/get_value_reply.rs`
  - `crates/fdb/src/wire/decode/grv_proxy_interface.rs`
  - `crates/fdb/src/wire/decode/ip_address.rs`
  - `crates/fdb/src/wire/decode/key_range.rs`
  - `crates/fdb/src/wire/decode/key_selector.rs`
  - `crates/fdb/src/wire/decode/locality.rs`
  - `crates/fdb/src/wire/decode/locality_entry.rs`
  - `crates/fdb/src/wire/decode/mod.rs`
  - `crates/fdb/src/wire/decode/network_address.rs`
  - `crates/fdb/src/wire/decode/network_address_list.rs`
  - `crates/fdb/src/wire/decode/protocol_info_reply.rs`
  - `crates/fdb/src/wire/decode/reply_error.rs`
  - `crates/fdb/src/wire/decode/request_stream.rs`
  - `crates/fdb/src/wire/decode/shard_locations.rs`
  - `crates/fdb/src/wire/decode/storage_server_interface.rs`
  - `crates/fdb/src/wire/decode/void.rs`
  - `crates/fdb/src/wire/layout/acknowledgement_reply.rs`
  - `crates/fdb/src/wire/layout/commit_transaction_request.rs`
  - `crates/fdb/src/wire/layout/get_key_request.rs`
  - `crates/fdb/src/wire/layout/get_key_server_locations_request.rs`
  - `crates/fdb/src/wire/layout/get_key_values_request.rs`
  - `crates/fdb/src/wire/layout/get_key_values_stream_request.rs`
  - `crates/fdb/src/wire/layout/get_read_version_request.rs`
  - `crates/fdb/src/wire/layout/get_value_request.rs`
  - `crates/fdb/src/wire/layout/mod.rs`
  - `crates/fdb/src/wire/layout/open_database_coord_request.rs`
  - `crates/fdb/src/wire/layout/ping_request.rs`
  - `crates/fdb/src/wire/layout/protocol_info_request.rs`
  - `crates/fdb/src/wire/mod.rs`
  - `crates/fdb/src/wire/vt.rs`

- **crates/store** (10)
  - `crates/store/src/backend/foundationdb/known.rs`
  - `crates/store/src/backend/foundationdb_c/assembly.rs`
  - `crates/store/src/backend/foundationdb_c/blob.rs`
  - `crates/store/src/backend/foundationdb_c/main.rs`
  - `crates/store/src/backend/foundationdb_c/mod.rs`
  - `crates/store/src/backend/foundationdb_c/preread.rs`
  - `crates/store/src/backend/foundationdb_c/read.rs`
  - `crates/store/src/backend/foundationdb_c/window.rs`
  - `crates/store/src/backend/foundationdb_c/write.rs`
  - `crates/store/src/backend/foundationdb_config.rs`

- **crates/email** (9)
  - `crates/email/src/message/mdn.rs`
  - `crates/email/src/message/query/filter.rs`
  - `crates/email/src/message/query/mod.rs`
  - `crates/email/src/message/query/text.rs`
  - `crates/email/src/sieve/addrbook.rs`
  - `crates/email/src/sieve/rules/decode.rs`
  - `crates/email/src/sieve/rules/emit.rs`
  - `crates/email/src/sieve/rules/managed.rs`
  - `crates/email/src/sieve/rules/mod.rs`

- **crates/groupware** (6)
  - `crates/groupware/src/calendar/booking.rs`
  - `crates/groupware/src/calendar/working_hours/ical.rs`
  - `crates/groupware/src/calendar/working_hours/mod.rs`
  - `crates/groupware/src/calendar/write.rs`
  - `crates/groupware/src/contact/write.rs`
  - `crates/groupware/src/scheduling/busy_status.rs`

- **crates/jmap** (6)
  - `crates/jmap/src/mdn/mod.rs`
  - `crates/jmap/src/mdn/parse.rs`
  - `crates/jmap/src/mdn/send.rs`
  - `crates/jmap/src/registry/mapping/calendar_settings.rs`
  - `crates/jmap/src/registry/mapping/mail_rule.rs`
  - `crates/jmap/src/registry/mapping/sender_list.rs`

- **crates/common** (4)
  - `crates/common/src/cache/exchange.rs`
  - `crates/common/src/cache/exchange_sessions.rs`
  - `crates/common/src/config/exchange.rs`
  - `crates/common/src/storage/create_lock.rs`

- **crates/jmap-proto** (2)
  - `crates/jmap-proto/src/method/mdn.rs`
  - `crates/jmap-proto/src/object/mdn.rs`

- **crates/dav** (1)
  - `crates/dav/src/calendar/availability.rs`

- **crates/registry** (1)
  - `crates/registry/src/types/localtime.rs`

- **crates/sieve** (1)
  - `crates/sieve/src/bytecode/view.rs`

- **crates/smtp** (1)
  - `crates/smtp/src/reporting/mdn.rs`

- **crates/smtp-proto** (1)
  - `crates/smtp-proto/src/xtext.rs`

### updated: 247 files

- **crates/jmap** (33)
  - `crates/jmap/src/api/auth.rs`
  - `crates/jmap/src/api/event_source.rs`
  - `crates/jmap/src/api/request.rs`
  - `crates/jmap/src/api/session.rs`
  - `crates/jmap/src/calendar_event/set.rs`
  - `crates/jmap/src/calendar_event/validate.rs`
  - `crates/jmap/src/changes/get.rs`
  - `crates/jmap/src/contact/parse.rs`
  - `crates/jmap/src/contact/set.rs`
  - `crates/jmap/src/email/copy.rs`
  - `crates/jmap/src/email/import.rs`
  - `crates/jmap/src/email/query.rs`
  - `crates/jmap/src/email/query/filter.rs`
  - `crates/jmap/src/email/query/window.rs`
  - `crates/jmap/src/email/set.rs`
  - `crates/jmap/src/identity/set.rs`
  - `crates/jmap/src/lib.rs`
  - `crates/jmap/src/mailbox/set.rs`
  - `crates/jmap/src/principal/availability.rs`
  - `crates/jmap/src/principal/get.rs`
  - `crates/jmap/src/principal/query.rs`
  - `crates/jmap/src/registry/get.rs`
  - `crates/jmap/src/registry/mapping/index_queue.rs`
  - `crates/jmap/src/registry/mapping/log.rs`
  - `crates/jmap/src/registry/mapping/mod.rs`
  - `crates/jmap/src/registry/query.rs`
  - `crates/jmap/src/registry/set.rs`
  - `crates/jmap/src/sieve/set.rs`
  - `crates/jmap/src/submission/set.rs`
  - `crates/jmap/src/vacation/get.rs`
  - `crates/jmap/src/vacation/set.rs`
  - `crates/jmap/src/websocket/stream.rs`
  - `crates/jmap/src/websocket/upgrade.rs`

- **crates/common** (27)
  - `crates/common/src/auth/access_token.rs`
  - `crates/common/src/auth/mod.rs`
  - `crates/common/src/auth/oauth/client.rs`
  - `crates/common/src/auth/oauth/grant.rs`
  - `crates/common/src/auth/oauth/registration.rs`
  - `crates/common/src/auth/oauth/scope.rs`
  - `crates/common/src/auth/permissions.rs`
  - `crates/common/src/auth/rate_limit.rs`
  - `crates/common/src/cache/directory.rs`
  - `crates/common/src/cache/invalidate.rs`
  - `crates/common/src/cache/mod.rs`
  - `crates/common/src/cache/principals.rs`
  - `crates/common/src/cache/reload.rs`
  - `crates/common/src/config/groupware.rs`
  - `crates/common/src/config/inner.rs`
  - `crates/common/src/config/mailstore/capabilities.rs`
  - `crates/common/src/config/mod.rs`
  - `crates/common/src/config/smtp/auth.rs`
  - `crates/common/src/ipc.rs`
  - `crates/common/src/network/acme/account.rs`
  - `crates/common/src/network/dns/records.rs`
  - `crates/common/src/network/mod.rs`
  - `crates/common/src/network/mta.rs`
  - `crates/common/src/network/security.rs`
  - `crates/common/src/scripts/functions/array.rs`
  - `crates/common/src/storage/mod.rs`
  - `crates/common/src/telemetry/tracers/log.rs`

- **crates/store** (26)
  - `crates/store/src/backend/elastic/mod.rs`
  - `crates/store/src/backend/elastic/search.rs`
  - `crates/store/src/backend/foundationdb/assembly.rs`
  - `crates/store/src/backend/foundationdb/blob.rs`
  - `crates/store/src/backend/foundationdb/main.rs`
  - `crates/store/src/backend/foundationdb/mod.rs`
  - `crates/store/src/backend/foundationdb/preread.rs`
  - `crates/store/src/backend/foundationdb/read.rs`
  - `crates/store/src/backend/foundationdb/window.rs`
  - `crates/store/src/backend/foundationdb/write.rs`
  - `crates/store/src/backend/mod.rs`
  - `crates/store/src/backend/mysql/write.rs`
  - `crates/store/src/backend/postgres/connect.rs`
  - `crates/store/src/backend/postgres/main.rs`
  - `crates/store/src/backend/postgres/mod.rs`
  - `crates/store/src/build/blob.rs`
  - `crates/store/src/build/data.rs`
  - `crates/store/src/build/search.rs`
  - `crates/store/src/build/swap.rs`
  - `crates/store/src/query/log.rs`
  - `crates/store/src/registry/bootstrap.rs`
  - `crates/store/src/registry/get.rs`
  - `crates/store/src/registry/write.rs`
  - `crates/store/src/write/key.rs`
  - `crates/store/src/write/metadata.rs`
  - `crates/store/src/write/serialize.rs`

- **crates/sieve** (20)
  - `crates/sieve/src/bytecode/mod.rs`
  - `crates/sieve/src/bytecode/ops.rs`
  - `crates/sieve/src/compiler/emit.rs`
  - `crates/sieve/src/compiler/grammar/actions/action_vacation.rs`
  - `crates/sieve/src/compiler/grammar/mod.rs`
  - `crates/sieve/src/compiler/grammar/tests/test_date.rs`
  - `crates/sieve/src/compiler/grammar/tests/test_envelope.rs`
  - `crates/sieve/src/lib.rs`
  - `crates/sieve/src/runtime/actions/action_mime.rs`
  - `crates/sieve/src/runtime/actions/action_notify.rs`
  - `crates/sieve/src/runtime/actions/action_redirect.rs`
  - `crates/sieve/src/runtime/actions/action_vacation.rs`
  - `crates/sieve/src/runtime/context.rs`
  - `crates/sieve/src/runtime/expression.rs`
  - `crates/sieve/src/runtime/handler.rs`
  - `crates/sieve/src/runtime/tests/matching.rs`
  - `crates/sieve/src/runtime/tests/test_address.rs`
  - `crates/sieve/src/runtime/tests/test_date.rs`
  - `crates/sieve/src/runtime/tests/test_extlists.rs`
  - `crates/sieve/src/runtime/tests/test_header.rs`

- **crates/imap** (16)
  - `crates/imap/src/core/client.rs`
  - `crates/imap/src/core/mod.rs`
  - `crates/imap/src/core/session.rs`
  - `crates/imap/src/core/view.rs`
  - `crates/imap/src/op/append.rs`
  - `crates/imap/src/op/copy_move.rs`
  - `crates/imap/src/op/create.rs`
  - `crates/imap/src/op/fetch/mod.rs`
  - `crates/imap/src/op/idle.rs`
  - `crates/imap/src/op/noop.rs`
  - `crates/imap/src/op/rename.rs`
  - `crates/imap/src/op/search.rs`
  - `crates/imap/src/op/select.rs`
  - `crates/imap/src/op/store.rs`
  - `crates/imap/src/op/thread.rs`
  - `crates/imap/src/op/uidbatches.rs`

- **crates/dav** (14)
  - `crates/dav/src/calendar/copy_move.rs`
  - `crates/dav/src/calendar/delete.rs`
  - `crates/dav/src/calendar/freebusy.rs`
  - `crates/dav/src/calendar/mod.rs`
  - `crates/dav/src/calendar/proppatch.rs`
  - `crates/dav/src/calendar/scheduling.rs`
  - `crates/dav/src/calendar/update.rs`
  - `crates/dav/src/card/delete.rs`
  - `crates/dav/src/card/mod.rs`
  - `crates/dav/src/card/update.rs`
  - `crates/dav/src/common/create.rs`
  - `crates/dav/src/common/propfind/item.rs`
  - `crates/dav/src/principal/propfind.rs`
  - `crates/dav/src/request.rs`

- **crates/services** (12)
  - `crates/services/src/broadcast/backlog.rs`
  - `crates/services/src/broadcast/subscriber.rs`
  - `crates/services/src/index_queue/index.rs`
  - `crates/services/src/index_queue/manager.rs`
  - `crates/services/src/index_queue/mod.rs`
  - `crates/services/src/state_manager/http.rs`
  - `crates/services/src/state_manager/mod.rs`
  - `crates/services/src/state_manager/push.rs`
  - `crates/services/src/task_manager/tasks/destroy_account.rs`
  - `crates/services/src/task_manager/tasks/dkim.rs`
  - `crates/services/src/task_manager/tasks/maintenance.rs`
  - `crates/services/src/task_manager/tasks/restore_item.rs`

- **crates/registry** (11)
  - `crates/registry/src/jmap/patch.rs`
  - `crates/registry/src/schema/enums.rs`
  - `crates/registry/src/schema/enums_impl.rs`
  - `crates/registry/src/schema/prelude.rs`
  - `crates/registry/src/schema/properties.rs`
  - `crates/registry/src/schema/properties_impl.rs`
  - `crates/registry/src/schema/structs.rs`
  - `crates/registry/src/types/index.rs`
  - `crates/registry/src/types/map.rs`
  - `crates/registry/src/types/mod.rs`
  - `crates/registry/src/utils/dkim.rs`

- **crates/smtp** (11)
  - `crates/smtp/src/core/mod.rs`
  - `crates/smtp/src/inbound/dkim.rs`
  - `crates/smtp/src/inbound/ehlo.rs`
  - `crates/smtp/src/inbound/rcpt.rs`
  - `crates/smtp/src/inbound/session.rs`
  - `crates/smtp/src/outbound/local.rs`
  - `crates/smtp/src/outbound/session.rs`
  - `crates/smtp/src/queue/dsn.rs`
  - `crates/smtp/src/queue/mod.rs`
  - `crates/smtp/src/queue/spool.rs`
  - `crates/smtp/src/reporting/mod.rs`

- **crates/jmap-proto** (10)
  - `crates/jmap-proto/src/error/request.rs`
  - `crates/jmap-proto/src/error/set.rs`
  - `crates/jmap-proto/src/method/mod.rs`
  - `crates/jmap-proto/src/object/mod.rs`
  - `crates/jmap-proto/src/references/resolve.rs`
  - `crates/jmap-proto/src/request/method.rs`
  - `crates/jmap-proto/src/request/mod.rs`
  - `crates/jmap-proto/src/request/parser.rs`
  - `crates/jmap-proto/src/request/websocket.rs`
  - `crates/jmap-proto/src/response/mod.rs`

- **crates/groupware** (9)
  - `crates/groupware/src/cache/mod.rs`
  - `crates/groupware/src/calendar/availability.rs`
  - `crates/groupware/src/calendar/mod.rs`
  - `crates/groupware/src/contact/mod.rs`
  - `crates/groupware/src/scheduling/event_update.rs`
  - `crates/groupware/src/scheduling/inbound.rs`
  - `crates/groupware/src/scheduling/itip.rs`
  - `crates/groupware/src/scheduling/mod.rs`
  - `crates/groupware/src/scheduling/organizer.rs`

- **crates/http** (9)
  - `crates/http/src/api/diagnose.rs`
  - `crates/http/src/auth/authenticate.rs`
  - `crates/http/src/auth/oauth/auth.rs`
  - `crates/http/src/auth/oauth/registration.rs`
  - `crates/http/src/auth/permissions.rs`
  - `crates/http/src/form/mod.rs`
  - `crates/http/src/lib.rs`
  - `crates/http/src/request.rs`
  - `crates/http/src/stream.rs`

- **crates/email** (7)
  - `crates/email/src/cache/mod.rs`
  - `crates/email/src/mailbox/manage.rs`
  - `crates/email/src/message/delivery.rs`
  - `crates/email/src/message/ingest.rs`
  - `crates/email/src/message/mod.rs`
  - `crates/email/src/message/sortkeys.rs`
  - `crates/email/src/sieve/mod.rs`

- **crates/imap-proto** (7)
  - `crates/imap-proto/Cargo.toml`
  - `crates/imap-proto/src/parser/append.rs`
  - `crates/imap-proto/src/parser/fetch.rs`
  - `crates/imap-proto/src/parser/mod.rs`
  - `crates/imap-proto/src/parser/search.rs`
  - `crates/imap-proto/src/parser/store.rs`
  - `crates/imap-proto/src/protocol/select.rs`

- **crates/calcard** (5)
  - `crates/calcard/src/common/timezone.rs`
  - `crates/calcard/src/icalendar/timezone.rs`
  - `crates/calcard/src/jscontact/export/convert.rs`
  - `crates/calcard/src/jscontact/import/convert.rs`
  - `crates/calcard/src/jscontact/import/entry.rs`

- **crates/managesieve** (4)
  - `crates/managesieve/src/core/client.rs`
  - `crates/managesieve/src/core/session.rs`
  - `crates/managesieve/src/op/putscript.rs`
  - `crates/managesieve/src/op/renamescript.rs`

- **crates/trc** (4)
  - `crates/trc/src/atomics/bitset.rs`
  - `crates/trc/src/event/conv.rs`
  - `crates/trc/src/event/enums.rs`
  - `crates/trc/src/ipc/bitset.rs`

- **resources** (4)
  - `resources/schema/schema.json.gz`
  - `resources/schema/schema.json.sha256`
  - `resources/schema/schema_oss.json.gz`
  - `resources/schema/schema_oss.json.sha256`

- **crates/dav-proto** (3)
  - `crates/dav-proto/src/parser/property.rs`
  - `crates/dav-proto/src/responses/property.rs`
  - `crates/dav-proto/src/schema/property.rs`

- **crates/directory** (2)
  - `crates/directory/src/core/config.rs`
  - `crates/directory/src/core/secret.rs`

- **crates/nlp** (2)
  - `crates/nlp/Cargo.toml`
  - `crates/nlp/src/tokenizers/word.rs`

- **crates/pop3** (2)
  - `crates/pop3/src/client.rs`
  - `crates/pop3/src/session.rs`

- **crates/smtp-proto** (2)
  - `crates/smtp-proto/src/lib.rs`
  - `crates/smtp-proto/src/request/parser.rs`

- **crates/utils** (2)
  - `crates/utils/src/lib.rs`
  - `crates/utils/src/template.rs`

- **crates/http-proto** (1)
  - `crates/http-proto/src/request.rs`

- **crates/main** (1)
  - `crates/main/src/main.rs`

- **crates/text-extract** (1)
  - `crates/text-extract/Cargo.toml`

- **crates/types** (1)
  - `crates/types/Cargo.toml`

- **docker-bake.hcl** (1)
  - `docker-bake.hcl`

### merged_clean: 42 files

- **crates/common** (5)
  - `crates/common/src/auth/authentication.rs`
  - `crates/common/src/config/mailstore/scripts.rs`
  - `crates/common/src/config/telemetry.rs`
  - `crates/common/src/lib.rs`
  - `crates/common/src/manager/boot.rs`

- **crates/jmap** (4)
  - `crates/jmap/Cargo.toml`
  - `crates/jmap/src/registry/mapping/bootstrap.rs`
  - `crates/jmap/src/registry/mapping/domain.rs`
  - `crates/jmap/src/registry/mapping/principal.rs`

- **crates/dav** (2)
  - `crates/dav/Cargo.toml`
  - `crates/dav/src/principal/propsearch.rs`

- **crates/email** (2)
  - `crates/email/Cargo.toml`
  - `crates/email/src/sieve/ingest.rs`

- **crates/groupware** (2)
  - `crates/groupware/Cargo.toml`
  - `crates/groupware/src/calendar/itip.rs`

- **crates/jmap-proto** (2)
  - `crates/jmap-proto/Cargo.toml`
  - `crates/jmap-proto/src/request/capability.rs`

- **crates/registry** (2)
  - `crates/registry/Cargo.toml`
  - `crates/registry/src/schema/structs_impl.rs`

- **crates/sieve** (2)
  - `crates/sieve/Cargo.toml`
  - `crates/sieve/src/runtime/mod.rs`

- **crates/smtp** (2)
  - `crates/smtp/src/inbound/data.rs`
  - `crates/smtp/src/inbound/spawn.rs`

- **crates/store** (2)
  - `crates/store/src/build/registry.rs`
  - `crates/store/src/registry/local.rs`

- **crates/trc** (2)
  - `crates/trc/Cargo.toml`
  - `crates/trc/src/event/enums_impl.rs`

- **CHANGELOG.md** (1)
  - `CHANGELOG.md`

- **crates/calcard** (1)
  - `crates/calcard/Cargo.toml`

- **crates/coordinator** (1)
  - `crates/coordinator/Cargo.toml`

- **crates/crypto** (1)
  - `crates/crypto/Cargo.toml`

- **crates/dav-proto** (1)
  - `crates/dav-proto/Cargo.toml`

- **crates/directory** (1)
  - `crates/directory/Cargo.toml`

- **crates/http-proto** (1)
  - `crates/http-proto/Cargo.toml`

- **crates/imap** (1)
  - `crates/imap/Cargo.toml`

- **crates/jmap-tools** (1)
  - `crates/jmap-tools/Cargo.toml`

- **crates/s3** (1)
  - `crates/s3/Cargo.toml`

- **crates/smtp-proto** (1)
  - `crates/smtp-proto/Cargo.toml`

- **crates/smtp-report** (1)
  - `crates/smtp-report/Cargo.toml`

- **crates/spam-filter** (1)
  - `crates/spam-filter/Cargo.toml`

- **crates/telemetry** (1)
  - `crates/telemetry/Cargo.toml`

- **crates/utils** (1)
  - `crates/utils/Cargo.toml`

### conflict_resolved: 17 files

- **crates/common** (2)
  - `crates/common/Cargo.toml`
  - `crates/common/src/config/server/listener.rs`

- **crates/http** (2)
  - `crates/http/Cargo.toml`
  - `crates/http/src/api/mod.rs`

- **.github** (1)
  - `.github/workflows/ci.yml`

- **Cargo.lock** (1)
  - `Cargo.lock`

- **Cargo.toml** (1)
  - `Cargo.toml`

- **Dockerfile** (1)
  - `Dockerfile`

- **Dockerfile.build** (1)
  - `Dockerfile.build`

- **README.md** (1)
  - `README.md`

- **crates/main** (1)
  - `crates/main/Cargo.toml`

- **crates/managesieve** (1)
  - `crates/managesieve/Cargo.toml`

- **crates/pop3** (1)
  - `crates/pop3/Cargo.toml`

- **crates/services** (1)
  - `crates/services/Cargo.toml`

- **crates/smtp** (1)
  - `crates/smtp/Cargo.toml`

- **crates/store** (1)
  - `crates/store/Cargo.toml`

- **install.sh** (1)
  - `install.sh`

### removed: 2 files

- **Dockerfile.fdb** (1)
  - `Dockerfile.fdb`
    Upstream 1.2 builds the FoundationDB client natively (`foundationdb` feature,
    `foundationdb-c` for libfdb_c) and dropped the separate FDB artifact build;
    nothing in `ci.yml` or `docker-bake.hcl` referenced this file.
- **crates/jmap** (1)
  - `crates/jmap/src/email/query/text.rs`
    Deleted by upstream in 1.2 (its sha256 in the fork was identical to the
    stripped-upstream-1.1.1 base, i.e. the fork had no local edits in it) and no
    `query::text` reference exists anywhere in the 1.2 tree — `cargo check
    --workspace` confirms no dangling imports.

### fork_only: 4 files

- **resources** (3)
  - `resources/apparmor.d/gnoppix-mail`
  - `resources/systemd/gnoppix-mail.service`
  - `resources/systemd/gnoppix.mail.plist`

- **strip_enterprise.py** (1)
  - `strip_enterprise.py`

### local_carried: 51 files

- **crates/common** (12)
  - `crates/common/src/cache/swap/blob.rs`
  - `crates/common/src/cache/swap/redis.rs`
  - `crates/common/src/config/network.rs`
  - `crates/common/src/manager/application.rs`
  - `crates/common/src/manager/console.rs`
  - `crates/common/src/manager/defaults.rs`
  - `crates/common/src/manager/mod.rs`
  - `crates/common/src/manager/restore.rs`
  - `crates/common/src/manager/schema.rs`
  - `crates/common/src/network/acme/http.rs`
  - `crates/common/src/scripts/plugins/llm_prompt.rs`
  - `crates/common/src/storage/metadata/cleanup.rs`

- **resources** (9)
  - `resources/html-templates/calendar-rsvp.html.min`
  - `resources/html-templates/calendar-rsvp.html.min.gz`
  - `resources/html-templates/login.html.min`
  - `resources/html-templates/login.html.min.gz`
  - `resources/html-templates/ui.css`
  - `resources/html-templates/ui.css.min.gz`
  - `resources/html-templates/ui.hash`
  - `resources/html-templates/ui.js`
  - `resources/html-templates/ui.js.min.gz`

- **crates/dav** (3)
  - `crates/dav/src/common/acl.rs`
  - `crates/dav/src/common/dead/containers.rs`
  - `crates/dav/src/common/propfind/mod.rs`

- **crates/imap** (3)
  - `crates/imap/src/lib.rs`
  - `crates/imap/src/op/acl.rs`
  - `crates/imap/src/op/logout.rs`

- **crates/jmap** (3)
  - `crates/jmap/src/api/acl.rs`
  - `crates/jmap/src/registry/mapping/cluster.rs`
  - `crates/jmap/src/registry/mapping/oauth_client.rs`

- **crates/managesieve** (3)
  - `crates/managesieve/src/lib.rs`
  - `crates/managesieve/src/op/capability.rs`
  - `crates/managesieve/src/op/logout.rs`

- **crates/pop3** (3)
  - `crates/pop3/src/lib.rs`
  - `crates/pop3/src/op/delete.rs`
  - `crates/pop3/src/protocol/response.rs`

- **crates/coordinator** (2)
  - `crates/coordinator/src/backend/keep/mod.rs`
  - `crates/coordinator/src/bootstrap.rs`

- **crates/directory** (2)
  - `crates/directory/src/backend/ldap/config.rs`
  - `crates/directory/src/backend/oidc/config.rs`

- **.gitignore** (1)
  - `.gitignore`

- **AGENTS.md** (1)
  - `AGENTS.md`

- **CONTRIBUTING.md** (1)
  - `CONTRIBUTING.md`

- **SECURITY.md** (1)
  - `SECURITY.md`

- **api** (1)
  - `api/v1/openapi.yml`

- **crates/crypto** (1)
  - `crates/crypto/src/pgp/encrypt.rs`

- **crates/main** (1)
  - `crates/main/src/cpu.rs`

- **crates/smtp** (1)
  - `crates/smtp/src/reporting/analysis.rs`

- **crates/store** (1)
  - `crates/store/src/dispatch/blob.rs`

- **crates/telemetry** (1)
  - `crates/telemetry/src/transport/sender.rs`

- **crates/utils** (1)
  - `crates/utils/src/http.rs`

### identical (unchanged): 1358 files — not listed individually.
