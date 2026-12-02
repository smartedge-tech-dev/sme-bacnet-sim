# Quick start

With Python 3.11+ (Windows / Linux), from PyPI:

```powershell
pip install sme-bacnet-sim
sme-bacnet-sim
```

Without `-c` it runs on `~/.sme-bacnet-sim/config.yaml`, created from the bundled demo config on the first run.
From a source checkout instead:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m sme_bacnet_sim --config configs/demo-building.yaml
```

![Live point values and trend chart](../assets/screenshots/en/overview.png)

Open http://127.0.0.1:8080/ . Options:

| Option | Meaning |
|---|---|
| `-c, --config FILE` | YAML/JSON config (defaults to `~/.sme-bacnet-sim/config.yaml`, created from the bundled `configs/demo-building.yaml` on the first run, so Save and network changes never modify the bundled demo; the Docker image runs with `-c configs/demo-building.yaml`) |
| `--ip 192.168.1.10/24` | NIC address for BACnet/IP (default: auto-detect, with the interface's prefix length; /24 if it cannot be found) |
| `--bacnet-port 47808` | BACnet/IP UDP port |
| `--foreign-bbmd 192.168.2.1[:47808]` | Register as a foreign device with this BBMD (overrides config) |
| `--foreign-ttl 300` | Foreign device Time-to-Live in seconds (overrides config) |
| `--host 0.0.0.0 --http-port 8080` | Web UI bind address (default localhost only) |
| `--browser` | Open the web UI in a browser on start (not opened by default; `--no-browser` is the default) |
| `--templates-dir DIR` | User device template directory (default: `$SME_BACNET_SIM_TEMPLATES` or `~/.sme-bacnet-sim/templates`) |
| `-v, --verbose` | Debug logging |
| `--version` | Print the version and exit |
| `validate CONFIG` (subcommand) | Check a config file without starting the simulator (exit code 2 on errors) |

## Connecting a BACnet client

The client sees the router (`device 4194000`) at `<ip>:47808` and the simulated devices at addresses such as
`100:1`, `100:2` (network 100, MAC 1, 2…) routed through it. In Yabe: *Add device → BACnet/IP over UDP*,
then *Who-Is*.

> **Same PC caveat:** on Windows, a client on the same machine may not receive broadcast replies
> (Who-Is/I-Am) — unicast works. Run the client on another machine, bind the simulator to a different NIC
> than the client, or set `network.mode: bbmd` and register the client as a foreign device.

> **Client on another UDP port:** Who-Is / I-Am broadcasts go to the simulator's port (47808 by default). A client
> bound to another port (e.g. 47809) does not receive the I-Am broadcasts and finds no devices. Either use the same
> port on both sides, or set `network.mode: bbmd` and register the client as a foreign device with the simulator
> (`<simulator ip>:47808`); the I-Am replies are then forwarded to the client.

> More causes and fixes (firewall, network adapter, Docker, port in use, writes, COV): [Troubleshooting](troubleshooting.md). *View → Request log…* shows every request the simulator receives.

## Network settings in the web UI

*Edit → BACnet network…* (or a click on the BACnet/IP address in the status bar) changes the network adapter
(listed by name and address/prefix, or *Auto-detect*), the UDP port, the IP-side and virtual network numbers, the
router device ID and the mode (normal / BBMD / foreign device with BBMD address and TTL). *Apply* checks the settings
(an address of this computer, a free UDP port, different network numbers, unique device IDs), rebinds BACnet/IP
without restarting and writes the `network:` section back to the config file (only the changed keys are
rewritten, so comments inside `network:`, other sections and unsaved edits are left as they are). Command-line options such as `--ip` / `--bacnet-port` still
win at the next start. Clients have to discover the devices again after a change.
Not supported: switching off Read-Property-Multiple or segmentation support (always on).

**Unsaved changes**: configuration changes (devices and objects added, deleted or edited, the config text, imports, behaviors, client writes that are kept in the config such as schedule content) show an *Unsaved* marker in the header and enable *Save configuration*; clicking the marker saves. Closing or reloading the page with unsaved changes asks first. Simulated values and present-value writes are runtime state and do not count. *Apply* in the network dialog writes its section itself, so a saved config stays saved.

**Saving keeps the file's layout**: *Save* merges every configuration change into the current text of the config file (web UI edits, behaviors, schedules / calendars / notification classes, deletes and their undo, paste, Excel / EDE imports, objects a BACnet client creates or deletes with CreateObject / DeleteObject), so comments, key order, quoting and flow / block style stay and only the changed lines differ; default values are not written out. A `.json` config stays JSON (a config with no JSON form, e.g. NaN, infinity or non-string keys, is refused with 400). CRLF line ends and a UTF-8 BOM are kept, also when the network dialog writes its section. Pausing or changing the time scale is not a configuration change, and importing an unchanged Excel export leaves the config saved. Command-line network overrides such as `--ip` / `--bacnet-port` apply to the running stack only: they do not mark the config unsaved, and Save keeps the file's own network values. Started without a config file, the header marker reads *Not saved to file*.

![BACnet network settings, applied without a restart](../assets/screenshots/en/network.png)

## Docker

```bash
docker run --rm --network host -e TZ=Asia/Tokyo ghcr.io/smartedge-tech-dev/sme-bacnet-sim:<ver>
```

`--network host` (Linux) is needed for Who-Is / I-Am broadcasts. Without `TZ` the container clock is UTC, and
schedules and the clock in the UI follow it (the image includes tzdata).
