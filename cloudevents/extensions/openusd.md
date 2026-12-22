# OpenUSD

An event reporting pump telemetry can link to the pump's
[OpenUSD](https://openusd.org/) asset so a Consumer can locate the pump in
a scene. The event's [`describedby`](#describedby) URL points to a Descriptor
with a `usdasset` property. A *prim* is an element in the OpenUSD scene, such
as the pump's scene object. If the Producer and Consumer agree to use
`geometry`, that entry identifies the `/Pump7` prim:

```json
{
  "usdasset": {
    "geometry": {
      "url": "https://assets.example/pump7.usda",
      "primpath": "/Pump7"
    }
  }
}
```

## Notational Conventions

As with the main [CloudEvents specification](../spec.md), the key words "MUST",
"MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as
described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

However, the scope of these key words is limited to when this extension is
used. For example, an attribute marked as "REQUIRED" needs to be included
when the event uses this extension and meets the stated conditions.

## Attributes

### describedby

The Descriptor Reference extension's `describedby` attribute is REQUIRED to
associate an event with an OpenUSD asset through this extension. It
identifies the Descriptor that supplies the asset references. Core
attributes retain their CloudEvents meanings.

## Asset selection

Without a valid Descriptor at `describedby`, this extension defines no
OpenUSD asset association for the event. Error handling is outside the scope
of this extension.

`usdasset` is a map of local names to asset reference objects. Each object
has a REQUIRED `url`, an absolute, fragment-free HTTP(S) URL of the
OpenUSD asset itself.

Producers and Consumers MAY agree outside this extension on which names in
`usdasset` to use for an event stream. A Producer MUST use the agreed name
for an asset reference it supplies under such an agreement. This extension
defines neither a default asset nor Consumer selection rules.

### primpath

- Type: String
- Description: The [absolute OpenUSD prim path][Prim Path] within the stage
  composed from the asset at `url`. The stage is the scene formed from
  the asset and its dependencies. The path associates the whole event
  with that prim and anchors any field mappings.
- Constraints:
  - OPTIONAL. Omission selects the asset as a whole.
  - The Producer MUST identify an existing prim in that stage when it
    provides `primpath`. Null, empty, root (`/`), relative, and property
    paths are invalid, as are paths containing variant selections.
  - An OpenUSD path that does not resolve in the stage identifies no prim.

### Field mappings

An asset reference can associate individual JSON payload fields with
descendants of the anchor prim. If `fieldmode` or `fieldmappings` is
present, `primpath` is REQUIRED. Only these two members define field
associations. The event-level association still comes from `primpath`.
Writing USD property values is outside the scope of this extension.

The OPTIONAL `fieldmappings` array contains objects with two REQUIRED
string members:

| Member | Meaning |
| --- | --- |
| `field` | A non-empty [RFC 6901 JSON Pointer][JSON Pointer] in string form, rooted at CloudEvents `data`. |
| `prim` | A relative OpenUSD prim path to an existing descendant of the anchor. Absolute paths, parent traversal (`..`), property paths, and paths containing variant selections are invalid. |

Duplicate `field` pointers are invalid. Array order does not affect the
mappings. When the event omits a field, its mapping has no effect. An
invalid mapping or an unresolved explicit prim target leaves the field
unmapped. Error reporting is application-specific.

The OPTIONAL string `fieldmode` accepts only `"byname"`. In this mode, each
top-level member of a JSON object in `data` maps to a direct child of the
anchor with the exact same name, if one exists. An explicit mapping for
that field takes precedence. When `fieldmode` is omitted, only explicit
mappings apply. Fields with neither kind of match stay unmapped.

Mapping an OpenUSD prim to a WoT affordance is outside the scope of this
extension. OpenUSD defines how asset dependencies are resolved.

The [OpenUSD JSON Schema](openusd.schema.json) validates the shape of the
`usdasset` property when present. It does not check OpenUSD's Unicode
identifier rules, whether prim paths resolve in the stage, or whether
distinct mappings use distinct `field` pointers.

## Examples

The following event reports Pump 7 telemetry in HTTP binary mode. Its
`ce-describedby` header identifies the Descriptor containing the asset
reference. The Producer and Consumer agree to use `geometry` for this
event stream.

```http
POST /events HTTP/1.1
Host: consumer.example
Content-Type: application/json
Content-Length: 43
ce-specversion: 1.0
ce-id: pump7-telemetry-47
ce-source: urn:example:asset:pump7
ce-type: com.example.pump.telemetry
ce-subject: pump7
ce-describedby: https://registry.example/descriptorgroups/streams/descriptors/pump7-geometry/versions/1

{"pressure":4.5,"speed":1200,"status":"ok"}
```

The `geometry` object in `usdasset` uses an xRegistry document-view URL for
the asset version and selects `/Pump7` in that asset. The stage contains
`/Pump7/Sensors/PressureGauge`, `/Pump7/pressure`,
and `/Pump7/speed`, but no `/Pump7/status`:

```json
{
  "usdasset": {
    "geometry": {
      "url": "https://assets.example/usdassetgroups/line1/usdassets/pump7/versions/2",
      "primpath": "/Pump7",
      "fieldmode": "byname",
      "fieldmappings": [
        { "field": "/pressure", "prim": "Sensors/PressureGauge" }
      ]
    }
  }
}
```

The explicit mapping takes precedence and associates `pressure` with
`/Pump7/Sensors/PressureGauge`. By-name matching associates `speed` with
`/Pump7/speed`. The `status` field stays unmapped. Without either field-mapping
member, the event would still describe `/Pump7` as a whole.

### One event, two assets

In this example, the Producer and Consumer agree to use both names below
to associate the same pump event with the plant layout and the detailed
assembly. Each `primpath` resolves in the stage composed from its own asset.

```json
{
  "usdasset": {
    "plant-layout": {
      "url": "https://assets.example/plant/layout-v4.usda",
      "primpath": "/Plant/Line1/Pump7"
    },
    "pump-assembly": {
      "url": "https://assets.example/pump7/assembly-v2.usda",
      "primpath": "/Pump7"
    }
  }
}
```

[Prim Path]: https://openusd.org/release/api/class_sdf_path.html
[JSON Pointer]: https://www.rfc-editor.org/rfc/rfc6901
