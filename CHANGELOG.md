# Changelog

All notable changes to SME BACnetSim are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.8.1] - 2026-12-03

### Fixed
- The Windows executable, the Docker image, the wheel / sdist and the GitHub release now ship `LICENSE` and a new
  `THIRD-PARTY-NOTICES`: a summary of the third-party components (bacpypes3, sme-sim-common, FastAPI, uvicorn and
  their dependencies with license and home page, CPython, the PyInstaller bootloader exception, where to get the
  source of the Debian base image). The full license texts and copyright notices are in `THIRD-PARTY-LICENSES.txt`,
  generated at build time with `python -m sme_sim_common.third_party_licenses` (CPython's license included) and
  shipped inside the exe, in the Docker image (`/app`) and as a release asset (#57).

### Changed
- Copyright holder is now smartedge-tech.com (`LICENSE`, docs, README).
- `pyproject.toml` declares the license as an SPDX expression (`license = "MIT"`) with `license-files`;
  building needs setuptools 77 or later.
- Requires sme-sim-common 2.0.1 (pinned exactly): the web UI footer and the About dialog now show
  `© {year} smartedge-tech.com · MIT License · v{version}`, and the Windows executable carries the
  sme-sim-common license file (#59).

## [0.8.0] - 2026-12-02

### Breaking
- Requires sme-sim-common 2.0 and pins it exactly (`sme-sim-common[xlsx]==2.0.0`); the Windows exe and Linux
  archive bundle it. API changes that come with it:
  - `POST /api/simulation`: `running` must be a JSON boolean and `time_scale` a JSON number (`"false"`, `0`, `1`,
    `"5"` are 400).
  - A key given twice in a YAML or JSON config is an error with its line (400 on `PUT /api/config`, import and
    device config PUT; the file no longer loads at startup).
  - `PUT /api/config` with an empty, blank or comment-only text is 400 and the config is kept.
  - Importing a file of a type the simulator does not import (not Excel, EDE or a config file) is 400
    "unsupported file type".
  - Behavior PUT and config load reject unknown behavior parameters (with a did-you-mean hint), non-finite numbers,
    `sine.period <= 0` and `min > max`.
  - A `.json` config stays JSON when saved; a text that has no JSON form (NaN, infinity, non-string keys) is
    refused with 400.
- EDE import: a numeric cell (`present-value-default`, `min-present-value`, `max-present-value`, `hi-limit`,
  `low-limit`, `unit`, ...) that is not empty and cannot be read now fails the import with 400 naming the CSV
  file, row and column; it was silently dropped before (#47). A binary object's present value accepts only `0`,
  `1`, `true`, `false`, `on`, `off`, `active`, `inactive` or a number.

### Changed
- Saving keeps the config file's comments for every change, not only web UI edits: objects created or deleted
  from the BACnet side (CreateObject / DeleteObject), behavior / schedule / calendar / notification class edits,
  bulk point delete and its undo now merge into the current text, so only the changed lines differ (#42). Undoing
  a bulk point delete with nothing changed since restores the text byte for byte; undoing a device delete after
  other edits brings the device back with its comments.
- Excel / EDE import errors give the sheet (EDE: CSV file name), row and, where known, column of the bad cell in
  `error_details` (#44); build errors of device PUT, `PUT /api/config` and import give the line of the device /
  object in the config (#43).

### Fixed
- Importing an Excel export unchanged no longer marks the config as unsaved or writes default values into the
  file (#43).
- Starting with a `.json` config keeps its JSON text instead of turning it into YAML (#43).
- A device created after a delete no longer reuses the deleted device's ID while that delete can still be undone,
  so the undo no longer fails with 409 (#43).
- A build error's device / object prefix (`D1/AV2: `) is shown once instead of twice on device PUT, config PUT
  and import (#45).
- `.json` config: undoing a device delete (directly or after other edits) restores the device with its original
  key order (#46).
- Starting with a command line network override (`--ip`, `--bacnet-port`, `--foreign-bbmd`, `--foreign-ttl`) no
  longer marks the config as unsaved or makes Save rewrite the whole file without its comments: the override
  applies to the running stack only, and the file keeps its own network values (#51).
- Applying the network settings dialog keeps the comments inside the `network:` block: only the changed keys are
  rewritten, in the file and in the running config text (#52).
- Changing the BACnet port no longer leaves the previous port taken: a port that was still being bound (e.g. held
  by another program at start) is no longer grabbed after the rebind and held until the simulator exits (#54).
- A BACnet/IP port held by another program is now an error instead of a bind retried every second in the
  background: start exits with the address and the reason, and the network settings dialog, `PUT /api/config` and
  imports answer 400 and keep the running binding, the config and the file (#55). This includes another program
  that shares ports with SO_REUSEPORT (e.g. a second simulator on the same address and port on Linux / macOS).

## [0.7.2] - 2026-12-02

### Changed
- Saving the configuration keeps the file's comments, key order, quoting and flow / block style, and no longer
  writes out default values: a change from the web UI (object or device edit, behavior, schedule, delete, undo,
  paste, Excel / EDE import) is merged into the current text so only the changed lines differ (#40). Devices are
  matched by `device_id` and objects by `name`; pausing or changing the time scale does not mark the config as
  unsaved. A config file with CRLF line ends or a UTF-8 BOM keeps them when saved, also when the network settings
  are written back. Requires sme-sim-common 1.5.1 (`sme-sim-common[xlsx]>=1.5.1,<2`); the Windows exe and Linux
  archive bundle it. Known limit: undoing a device delete brings the device back without the comments it had.

### Fixed
- After an upgrade the browser no longer keeps using the cached `app.js` / `style.css` / UI translations: the
  page now loads them with `?v=<version>`, so a new version is fetched without a forced reload (#36).

### Internal
- CI runs once per pull request: push builds run only for `main` (#37), and a new push cancels the CI run still
  in progress for the same pull request (concurrency).

## [0.7.1] - 2026-12-02

### Fixed
- Pausing the simulation or changing the time scale is no longer undone by the next device delete, duplicate or
  undo when the config file has no `simulation:` block (sme-sim-common #17). Requires sme-sim-common 1.4.1
  (`sme-sim-common[xlsx]>=1.4.1,<2`); the Windows exe and Linux archive bundle it.

## [0.7.0] - 2026-12-02

### Changed
- Requires sme-sim-common 1.4 (`sme-sim-common[xlsx]>=1.4,<2`). The usability features added in 0.6.0 now use
  the shared sme-sim-common implementation instead of the copies in this product; the UI works as before except
  where noted below.
  - Unsaved changes: the marker in the header is sme-sim-common's (it shows *Not saved to file* when the simulator
    was started without a config file). The engine follows the common contract: every change of the unsaved state,
    a reload included, is pushed as `{"type": "dirty"}` on `/ws`.
  - Import result dialog, undo bar and the event log kind filter / CSV export are the sme-sim-common components
    (CSV export now prefixes cells starting with `=`, `+`, `-`, `@` with `'`, as the Excel export does).
  - Undo: `POST /api/undo/{token}` is the sme-sim-common route. An import answers an `undo` token itself (the web
    UI no longer reads the old configuration first). A device delete undo puts the device and its values back, but
    is refused (409) when the device ID was taken in the meantime instead of renumbering the device; its answer is
    `{"ok": true, "runtime_restored": true}` (no `kind` / `device_id` / `renumbered`). The bulk point delete undo
    answers as before plus `runtime_restored`.
  - Behavior editor: the sme-sim-common dialog. `GET /api/behaviors` answers `{"types": [...], "editable": true}`
    (was a plain list); the parameter schema is sme-sim-common's and specs are checked against it. The editor
    writes through `PUT /api/devices/{id}/points/{type:instance}/behavior`; the 0.6 path
    `PUT /api/devices/{id}/objects/{type:instance}/behavior` still works and is deprecated. A spec without `type`
    now removes the behavior (was a 400).

### Fixed
- Errors shown as a toast were added to the event log without their text.

## [0.6.1] - 2026-12-02

### Fixed
- Compatible with sme-sim-common 1.4: the shell's own unsaved-changes marker is turned off (`features: {dirty: false}`) so it does not duplicate the existing one; a test now accepts the structured `errors` that common 1.4 adds to failed YAML / JSON imports.

## [0.6.0] - 2026-12-01

### Fixed
- A CreateObject / DeleteObject from a BACnet client now marks the config unsaved, like an edit in the web UI, so
  Save persists it (before: the config was changed but the unsaved marker stayed off) (#25).
- The README and the cloning guide said Python 3.10+; the package requires Python 3.11+ (#25).

### Changed
- Quick start: `pip install sme-bacnet-sim` (PyPI) is the first install path; the source checkout follows (#25).
- The search box placeholder names what it matches (device name / ID, point name) (#25).
- Started without `-c` from the source tree or pip, the simulator now runs on `~/.sme-bacnet-sim/config.yaml`,
  created from the bundled demo config on the first run, like the Windows executable since 0.5.2: Save and the
  network dialog no longer write back to the bundled `configs/demo-building.yaml` (#20). The Docker image is
  unchanged (it passes `-c configs/demo-building.yaml`).

### Added
- Quick filter chips above the point table (#25): *In alarm* (Event_State not normal), *Out of service*,
  *Overridden* (commanded at a priority above 16), *Has behavior*; AND-combined with each other and the text
  filter. Bulk actions act only on the selected points that are shown.
- Event log (#25): a kind menu in the log bar header shows or hides event kinds; *Export CSV* downloads the
  events shown (time, level, kind, message), in the same format as the request log export.
- *Import result* dialog in the web UI (#24): a failed import (Excel, EDE, YAML / JSON) lists every error in a
  table (Sheet / Row / Column / Message, nothing applied) instead of the first five in a toast; an import with
  warnings lists all of them (before: the first five), and the undo bar appears when the dialog is closed.
  *Copy all* copies the list as plain text. An import without warnings keeps the short confirmation.
- Bulk actions on the selected points (#23): a bar above the point table writes one value, relinquishes, sets or clears Out_Of_Service or deletes all selected points with one request (new `POST /api/devices/{id}/objects/bulk`, also `behavior`); points an action does not fit are skipped and listed.
- Undo after deleting a device or points (#23): an *Undo* bar for 10 s restores the configuration and the values (a taken device ID gets the next free one). `DELETE /api/devices/{id}` and a bulk delete return an `undo` token for the new `POST /api/undo/{token}`. After an import the bar offers to restore the configuration from before it (30 s).
- Behavior editor in the web UI: click a point's Behavior cell to pick a type (or none), fill in its
  parameters or edit the mapping as YAML; it applies at once and counts as an unsaved change, so Save keeps
  it. New `PUT /api/devices/{id}/objects/{type:instance}/behavior` and `GET /api/behaviors` (the parameter
  schema the form is built from). The present value is kept when switching (#22).
- BACnet request log (#21): *View → Request log…* lists every request the simulator receives (source with SNET/SADR
  when routed, target device, service, object / property, written value and priority, result ACK / Error
  class:code / Reject / Abort; broadcasts that reach several devices are logged once). Filter by device, service
  and source, pause, clear, export the filtered entries as CSV. Ring buffer of 2000 on the server
  (`GET /api/requests?since=`, `DELETE /api/requests`); `/ws` pushes `{"type": "requests", ...}` at most once a
  second with at most 100 entries, so a client polling hundreds of points per second does not flood the UI. The
  snapshot has `requests` (`total`, `rate60`, `uptime`, `hints`).
- Status bar: requests received in the last 60 s (click opens the request log), and an info link to the new
  Troubleshooting page when no request has arrived 3 minutes after the start, with concrete causes where they
  can be detected (bound to loopback / 0.0.0.0, Docker bridge network, Who-Is from a UDP port other than the
  simulator's).
- Troubleshooting page (en / ja / zh): devices not found, different subnets, port in use, writes without effect,
  missing COV notifications; linked from the quick start and the README. *Help → Documentation* opens the
  documentation site.
- Unsaved-changes indicator (#20): the snapshot has `dirty` (the running config differs from the config file);
  the header shows an *Unsaved* marker (click to save), *Save configuration* is enabled only then, and closing or
  reloading the page with unsaved changes asks first. Only configuration changes count (device / object add,
  delete and edit, the config text, imports, behaviors, client writes kept in the config); simulated values and
  present-value writes do not. Command line overrides (`--ip`, `--bacnet-port`, `--foreign-*`) start dirty.
  `/ws` sends `{"type": "dirty", "dirty": false}` after a Save.

### Fixed
- Client writes that are kept in the config (schedule content and targets, calendar date list, notification-class
  recipient list) are now written by Save as well; before, only Export contained them.

## [0.5.3] - 2026-12-01

### Changed
- DeleteObject on a Loop is refused with `object-deletion-not-permitted`: loops are declared in the config only,
  like trend logs and schedules (it used to delete the loop).

### Documentation
- The `ramp` behavior (`target`, `rate`: moves toward the target by at most `rate` units per simulated second,
  from sme-sim-common) and the full list of expression functions (`tan int float bool sum` were missing).
- Quick start lists `--templates-dir`, `-v`, `--version` and the `validate` subcommand.
- README and docs home page start with a short Features section (en / ja / zh-CN).
- Docs checked against the code: `--ip` auto-detect uses the interface prefix length, `POST /api/config/save`
  without `-c` writes the default config file, `DELETE /api/devices/{id}`, `lsp` / `lsz` object types and life
  safety keys, SubscribeCOV is not available on the Accumulator, complete list of objects DeleteObject refuses.

## [0.5.2] - 2026-11-28

### Fixed
- Windows executable: started without `-c`, the config is now `~/.sme-bacnet-sim/config.yaml` (created from the
  bundled demo config on the first run). It used to be the demo config inside the temporary PyInstaller extraction
  directory, so every change saved from the web UI was lost when the exe exited. `-c FILE`, pip, source and Docker
  runs are unchanged.

## [0.5.1] - 2026-11-26

### Added
- Web UI: **Save as device template** button in the device header saves the selected device as a user device
  template (`POST /api/templates/from-device/{id}`), asking before it overwrites an existing one; the template is
  available in **Add device** at once. Documented under Behaviors & templates.

## [0.5.0] - 2026-11-25

BACnetSim is now built on [sme-sim-common](https://pypi.org/project/sme-sim-common/) 1.x, the shared base of the
SME simulator series (web shell, standard HTTP routes, behaviors, templates, Excel workbook and CLI helpers).
Configs, Excel point lists and EDE files from 0.4.0 load unchanged; Excel exports are cell-identical to 0.4.0.

### Changed (breaking)
- **Python 3.11 or later** is required (was 3.10). FastAPI, PyYAML, python-multipart and openpyxl now come with
  `sme-sim-common[xlsx]>=1.0,<2`.
- Excel point-list export moved to `GET /api/config/xlsx`; `GET /api/config/export?format=xlsx` now returns 400
  (`format=yaml|json|ede` are unchanged).
- `POST /api/devices` and `POST /api/devices/{id}/duplicate` return `{"ok": true, "name": <device id>, "device": {...}}`
  (duplicate returned `{"device_id", "name"}`).
- Event log entries (`/api/state`, `/ws`) carry `level` and `message` (was `text`); the BACnet category stays in `kind`.
- Error responses use the sme-sim-common body (`detail` plus `error`); Excel import row errors are listed in `errors`.

### Added
- CLI: `--http-port` for the web UI port (`--port` is still accepted), `--browser` to open the web UI in the
  default browser (still off by default; `--no-browser`), `--templates-dir` for user templates, `--version`, and
  `sme-bacnet-sim validate CONFIG` to check a config file without starting the simulator (exit code 2 on errors).
- HTTP API: `GET /api/version`, `POST /api/templates/reload`, `POST /api/templates/from-device/{id}` (save a device
  as a user template).

### Changed
- Web UI uses the shared sme-sim-common shell (menus, About / Help, event log, dialogs, light / dark theme); the
  brand blue accent, default port 8080 and the browser storage key are unchanged.
- *File → Import* sends every file type (YAML, JSON, Excel `.xlsx`, EDE `.csv` / `.zip`) to `POST /api/config/import`.
- Duplicating a device still uses the first free device ID after the source (skipping the router's device ID).
- Excel: the cell-limit warning uses the shared wording (`Devices row 3, column 'description': longer than 32767
  characters (Excel cell limit), left out`); with errors on several sheets, errors are listed sheet by sheet after
  all sheets are read.
- Docker image starts the web UI with `--http-port 8080`.
- Excel import: `Network` rows now override the running network / simulation settings key by key; keys that are
  not listed or have an empty value keep their running value (they used to fall back to the defaults) (#8).

### Fixed
- Device list subtitle (`device {id} · address …`) and the missing Japanese / Chinese label for BBMD mode in the network dialog.

## [0.4.0] - 2026-11-24

### Added
- BACnet network settings in the web UI (#6): *Edit → BACnet network…* (or a click on the status-bar address)
  picks the network adapter from the local IPv4 interfaces (or auto-detect) and sets the UDP port, IP-side / virtual
  network numbers, router device ID and normal / BBMD / foreign-device mode. Settings are validated (local address,
  free UDP port, network numbers, device IDs), applied without a restart (the BACnet stack rebinds) and the
  `network:` section is written back to the config file. API: `GET/PUT /api/network`.

### Changed
- The `start:` log line names the IP-side network number and the mode (`BBMD` / foreign device of a BBMD) (#7).
- Point table: names, values, units and command buttons wrap so the Command column (e.g. *Relinquish*) stays in
  view on ~1024 px windows in English (#7); `cubic-meters-per-hour` is shown as `m³/h`.
- Docker image installs `tzdata`; set `-e TZ=Asia/Tokyo` etc. for schedules and the UI clock (default UTC) (#7).
- `network.port` (1–65535) and `network.router.device_id` (0–4194302) are range-checked.

### Documentation
- Clients bound to a UDP port other than 47808 do not receive I-Am broadcasts: use the same port or
  `mode: bbmd` + foreign-device registration (#7). Docker `TZ` usage (#7).

## [0.3.0] - 2026-11-24

### Added
- `sme-bacnet-sim record` (#4): poll present-values into a replay CSV (RPM with RP fallback, `--interval` / `--duration` / `--count`, `--resume`) and `--trend-log` (ReadRange of Trend Log buffers); read-only like clone. See `docs/en/cloning.md`.

## [0.2.0] - 2026-11-24

### Added
- CSV time-series replay behavior (#3): `{type: replay, file: data/day.csv, column: oat, interpolate: linear|step, loop: true, offset: "06:00:00"}` plays a CSV column on the simulated clock (follows `time_scale`); one CSV can feed many points, parsed once. Timestamps: `HH:MM:SS`, seconds or ISO datetime. The point row shows the replay position. Example: `configs/replay-example.yaml`.
- Excel point-list import / export (#2): File → Import accepts `.xlsx`, File → Export → Excel point list and
  File → Download blank Excel template (`Devices` / `Points` / `StateTexts` / `Network` sheets). Import errors name
  the sheet, row and column; warnings go to the event log. New dependency: `openpyxl`. See `docs/en/excel.md`.
- `sme-bacnet-sim clone`: read-only clone of real BACnet devices into a simulator config (Who-Is / ReadProperty /
  ReadPropertyMultiple only), for offline tests (#1). See `docs/en/cloning.md`.
- `clone --foreign-bbmd HOST[:PORT]` / `--foreign-ttl`: register as a foreign device with a BBMD to clone devices on
  another subnet; without `--ip` the client binds to the interface that routes to the target (VPN / overlay routes).
- Multi-arch Docker image: `ghcr.io/smartedge-tech-dev/sme-bacnet-sim` is now published for `linux/amd64`,
  `linux/arm64` and `linux/arm/v7` (e.g. Moxa gateways).
- Offline image archives on each release: `sme-bacnet-sim-<ver>-linux-amd64.tar.gz`, `-linux-arm64.tar.gz`,
  `-linux-arm-v7.tar.gz`, for gateways without internet access (`docker load -i <file>.tar.gz`).

### Changed
- The Docker image is built in two stages so dependencies without a wheel for an architecture are compiled in
  the builder stage; the final image carries no compiler.

## [0.1.2] - 2026-11-24

### Fixed
- Event log: messages published around a reload (`pasted ...`, `duplicated ...`, `imported ...`) were shown
  twice in the UI. WebSocket events now carry a sequence number and a message already contained in a
  snapshot is not sent again.
- Calendar date lists and Schedule lists of object property references written by `WriteProperty`,
  `AddListElement` and `RemoveListElement` are now kept in the config (Save / Export). New schedule
  references re-target the schedule; references the schedule cannot write are rejected with
  `value-out-of-range`.
- Recipient lists (and the new list writes) of objects that come from a template are kept as an
  override entry, like alarm properties.
- `Weekly_Schedule`, `Exception_Schedule` and `Schedule_Default` written by a BACnet client are converted
  back to the config keys `weekly` / `exceptions` / `default` and kept for Save / Export. Content the
  config cannot reproduce is logged and not kept.
- Schedules that come from a template get an override entry that also carries `weekly` / `exceptions`,
  so persisted write targets of template schedules are valid.
- macOS / BSD: the interface netmask is read from `ifconfig` instead of falling back to /24.

### Changed
- CI now also runs on macOS.

## [0.1.1] - 2026-11-24

### Fixed
- Windows exe failed to start (`attempted relative import with no known parent package`): PyInstaller now
  starts from an absolute-import entry script.

## [0.1.0] - 2026-11-24

First public release.

> **Known issue:** the Windows exe of this release does not start. Use 0.1.1 or later.

### Added
- Many simulated devices on one UDP port: a built-in BACnet router (default device 4194000) with the
  devices on a virtual network (default 100), so one Who-Is discovers them all. Normal and BBMD modes,
  Foreign Device registration with an external BBMD (`network.foreign_device`, `--foreign-bbmd`).
- Realistic behaviors (room temperature, energy integration, lighting feedback, PV day curve with
  curtailment) and device templates; commandable outputs with a 16-level priority array, out-of-service,
  COV increments, Device and Network Port objects.
- Configuration in YAML / JSON, EDE export, editing a device as YAML in the browser, adding devices from
  templates, saving back to the config file.
- COV subscriptions; alarms with Notification Class and Event Enrollment objects.
- Schedule and Calendar objects, Trend Log, Accumulator, Pulse Converter and Loop.
- File and Program objects with Atomic Read/Write File services, Life Safety Point / Zone.
- Device management services, TextMessage, PrivateTransfer, AddListElement / RemoveListElement.
- Live web UI: values over WebSocket, trend chart per point, event log of BACnet and UI writes,
  property table, copy and paste of devices and objects; English, Japanese and Simplified Chinese.
- Distribution as a Windows exe and a Docker image (`ghcr.io/smartedge-tech-dev/sme-bacnet-sim`).

[Unreleased]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.8.1...HEAD
[0.8.1]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.7.2...v0.8.0
[0.7.2]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.6.1...v0.7.0
[0.6.1]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.5.3...v0.6.0
[0.5.3]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.5.2...v0.5.3
[0.5.2]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.5.1...v0.5.2
[0.5.1]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.2.0...v0.3.0
[0.2.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/smartedge-tech-dev/sme-bacnet-sim/releases/tag/v0.1.0
