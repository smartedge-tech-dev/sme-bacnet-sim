# Copy / paste and the property grid

- **Devices**: *Copy* in the device header (or right-click a device in the list, or Ctrl+C with no point selected),
  then *Paste* (header button, *Edit → Paste* or Ctrl+V) adds a duplicate with the next free device ID after the
  source and the name `Name (copy)`. The duplicate is written to the configuration like *Add device*.
- **Points**: select rows with Ctrl / Shift click, Ctrl+C (or *Edit → Copy*), select a device (the same or another
  one) and Ctrl+V. Each pasted object gets the next free instance of its type and, on a name clash, a
  `(copy)` suffix. References (`log_object`, schedule `targets` / exception `calendar`, `input_object`, loop
  `*_object`, `monitored_object`, `notification_class`, `alarm.notification_class`) are kept by name; a reference
  to an object pasted in the same batch follows the renamed copy. When a referenced name does not exist in the
  target device the object is not pasted and the reason is shown and written to the event log.
  Ctrl+C / Ctrl+V only act while no text field or dialog has the focus; the clipboard lives in the page memory.
- **Properties**: the ⚙ button on a row (or *Properties* in the device header for the device object) lists every
  property of the BACnet object, ordered by property identifier, with value, datatype and whether it can be
  written. Writes take the same path as a BACnet WriteProperty request (same checks, alarm properties written
  back to the configuration); a commandable Present_Value is written at a chosen priority or relinquished.
  Only basic types (real, double, unsigned, integer, boolean, enumerated, character string) can be edited;
  constructed values (arrays, lists, sequences) are shown as JSON and are read-only in the UI. Object_Identifier,
  Object_Type and Property_List are never written from the UI.

![Property inspector: read and write any property](../assets/screenshots/en/properties.png)

## Quick filters and the event log

- **Quick filters**: the chips above the point table show only the points *In alarm* (Event_State not normal),
  *Out of service*, *Overridden* (a commandable point commanded at a priority above 16, the relinquish default) or
  with a behavior (*Has behavior*). Active chips combine with each other and with the text filter on the left
  (device name / ID, point name). Bulk actions only act on the selected points that are shown.
- **Event log**: the kind menu in the log bar header hides or shows event kinds (`config`, `bacnet-write`,
  `alarm`, `error` ...); *Export CSV* downloads the events shown (time, level, kind, message; the last 200). Cells that start with `=`, `+`, `-` or `@` get a
  leading `'`, as in the Excel export.

## Bulk actions and undo

- **Bulk actions**: with one or more points selected (Ctrl / Shift click), a bar above the point table offers
  *Write* (the value in the box; commandable points at the priority chosen in the device header), *Relinquish*
  (that priority), *OOS on* / *OOS off* and *Delete*. It is one request (`POST /api/devices/{id}/objects/bulk`);
  points an action does not fit (a number written to a binary point, relinquish on a non-commandable point, a point
  referenced by a trend log / schedule / loop) are skipped and listed in a notice, the others are still done.
- **Undo**: after deleting a device or points an *Undo* bar stays for 10 seconds. Undo puts the configuration and
  the values (present value or priority array, out-of-service) back; if the device ID was taken in the meantime the
  undo is refused. After an import (YAML / JSON, Excel, EDE: every import replaces the
  devices) the bar offers to restore the configuration from before the import for 30 seconds. There is no
  multi-step undo. Undoing a device delete after other edits brings the device back with its comments (in a
  `.json` config with its key order); while a delete can still be undone, a new device does not get the deleted
  device's ID. Undoing a bulk point delete with nothing changed since restores the config text byte for byte.
