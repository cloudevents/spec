# Descriptor Reference

The `describedby` attribute lets a Producer link to information shared by
several events instead of repeating it in each event. An HTTP `GET` of the
URL returns a JSON object called a Descriptor document.

The [examples](#examples) show Descriptor documents for pump telemetry
and asset identifiers.

## Notational Conventions

As with the main [CloudEvents specification](../spec.md), the key words "MUST",
"MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as
described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

However, the scope of these key words is limited to when this extension is
used. An attribute marked as "REQUIRED" needs to be included when the event
uses this extension.

## Attributes

### describedby

- Type: `URI`
- Description: The URL of the Descriptor document for this event.
- Constraints:
  - REQUIRED.
  - MUST be a non-empty absolute HTTP(S) URL without a fragment.
  - The URL MUST support retrieval of the Descriptor document by HTTP `GET`.
    A successful response serving the Descriptor document MUST use
    `Content-Type: application/json`.

The hosting implementation is a Publisher choice. A static HTTP server or an
[xRegistry](https://xregistry.io) server can serve the document.

## Descriptor document

A Descriptor document MUST be a JSON object. Its top-level property names
MUST be unique within the object. Extensions MAY reserve top-level property
names. An extension that reserves a name specifies the property's value
type and schema, including any nested structure, and defines any selection
rules. The schema can allow any JSON type. For example, an extension that
reserves `age` and defines it as an integer can use `"age": 18`.

Consumers SHOULD ignore properties they do not recognize, including
extension members within a profile's objects, unless the applicable
profile or deployment requires rejection. Each profile defines which
inputs it needs and how to handle unavailable or invalid inputs.

For a published Descriptor version, the Publisher MUST keep its properties
and linked representations stable for the intended use and replay and MUST
publish a new version when those inputs change.

## Descriptor properties

| Property | Definition |
| --- | --- |
| `schema` | [Payload schema](#schema) |
| `endpoint` | [Endpoint Group](#endpoint) |
| `identifiers` | [Entity aliases](#identifiers) |
| `opcua` | [OPC UA writer metadata](opcua.md#descriptor-property) |
| `thingdescription`, `thingmodel` | [Web of Things properties](wot.md#wot-descriptor-properties) |
| `usdasset` | [OpenUSD asset selection](openusd.md#asset-selection) |

### Schema

`schema` is an object. Its REQUIRED `url` MUST be an absolute,
fragment-free HTTP(S) URL of a schema document for the event's `data`.
The OPTIONAL `format` identifies the linked schema's format. When present,
it MUST be a non-empty, case-insensitive string and MUST use the
[xRegistry format identifier][Schema Formats] for formats defined there.
Examples include `JsonSchema/draft-07`, `Avro/1.9`, and `XSD/1.1`.
The profile or binding defines how it uses `schema` and `dataschema`.

### Endpoint

`endpoint` is an object. Its REQUIRED `url` MUST be an absolute,
fragment-free HTTP(S) URL of an xRegistry [Endpoint Group][Endpoint Group]'s
metadata.

### Identifiers

`identifiers` is a non-empty array of aliases for the described entity.
Each alias MUST be an object with exactly two string members:

| Member | Meaning |
| --- | --- |
| `scheme` | An [absolute URI][Absolute URI] identifying the identifier scheme. |
| `value` | The identifier in that scheme, represented as a string. |

Two identifiers match only if both strings match exactly. Consumers MUST
NOT normalize either string, including by changing case or percent-encoding.
Aliases do not replace the xRegistry `entityid` metadata when it is present
or change Descriptor selection through `describedby`. Consumers MUST NOT
use an alias to establish authorization or ownership.

## Examples

### Pump telemetry

The Descriptor points to the pump's Thing Description and the schema for
the reported data. `opcua` supplies the publisher and writer
identifiers for a stream that uses the combined WoT and OPC UA mapping.

```json
{
  "thingdescription": {
    "pump7": {
      "url": "https://devices.example/pump7/td.json",
      "affordanceselector": "/properties/processData"
    }
  },
  "schema": {
    "url": "https://schemas.example/pump-process-data/versions/3"
  },
  "opcua": {
    "opcuapublisherid": "UInt16:12",
    "opcuadatasetwriterid": 17
  }
}
```

### Asset identifiers

The Descriptor for Pump 7 gives its serial number and site asset tag. The
serial number retains its leading zeros.

```json
{
  "identifiers": [
    { "scheme": "https://manufacturer.example/id/serial", "value": "000147" },
    { "scheme": "https://site.example/id/asset-tag", "value": "Pump-7" }
  ]
}
```

[Endpoint Group]: https://github.com/xregistry/spec/blob/main/endpoint/spec.md
[Absolute URI]: https://www.rfc-editor.org/rfc/rfc3986#section-4.3
[Schema Formats]: https://github.com/xregistry/spec/blob/main/schema/spec.md#43-schema-formats
