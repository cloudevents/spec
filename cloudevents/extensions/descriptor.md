# Descriptor Reference

The `describedby` attribute lets a Producer link to information shared by
several events instead of repeating it in each event. An HTTP `GET` of the
URL returns a JSON object called a Descriptor document.

The [pump telemetry example](#pump-telemetry-example) shows what the URL
can return.

## Notational Conventions

As with the main [CloudEvents specification](../spec.md), the key words "MUST",
"MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as
described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

However, the scope of these key words is limited to when this extension is
used. For example, an attribute being marked as "REQUIRED" does not mean
it needs to be in all CloudEvents, rather it needs to be included only
when this extension is being used.

## Attributes

### describedby

- Type: `URI`
- Description: The URL of the Descriptor document for this event.
- Constraints:
  - The Producer MUST include `describedby` when using this extension.
  - The Producer MUST supply a non-empty absolute HTTP(S) URL without a
    fragment.
  - The URL MUST support retrieval of the Descriptor document by HTTP `GET`.
    A successful response serving the Descriptor document MUST use
    `Content-Type: application/json`.

This extension does not require a particular hosting implementation. For
example, a static HTTP server or an [xRegistry](https://xregistry.io)
server can serve the document.

## Descriptor document

A Descriptor document MUST be a JSON object with zero or more properties.
Top-level property names MUST be non-empty strings and unique within the
object. A property value can be of any JSON type.

In the pseudo-JSON examples, `*` means zero or more and `+` means one or more.

```text
{
  "<name>": <JSON value> *
}
```

### Pump telemetry example

The Descriptor for Pump 7 links to metadata for its telemetry endpoint.
It also identifies the pump by its site asset tag and associates it with
the pump class in an equipment dictionary.

```json
{
  "endpoint": {
    "url": "https://registry.example/endpoints/pump-telemetry"
  },
  "identifiers": [
    { "scheme": "https://site.example/id/asset-tag", "value": "Pump-7" },
    {
      "scheme": "https://dictionary.example/equipment",
      "value": "https://dictionary.example/equipment/pump"
    }
  ]
}
```

### Additional properties

Other extensions MAY reserve top-level property names. The extension that
reserves a name defines the allowed values, including any nested
structure, and how Consumers select and interpret them.
Consumers SHOULD ignore properties they do not recognize, including nested
properties.

### Publication guidance

It is STRONGLY RECOMMENDED that the Publisher keep the Descriptor
properties and any linked representations needed to interpret the events
unchanged for as long as Consumers are expected to process or replay those
events. It is also STRONGLY RECOMMENDED that the Publisher use a new
Descriptor URL if those inputs change during that period.

## Descriptor properties

The following top-level properties are OPTIONAL. The
[pump telemetry example](#pump-telemetry-example) shows both.

| Property | Definition |
| --- | --- |
| `endpoint` | [Endpoint Group](#endpoint) |
| `identifiers` | [Entity and dictionary identifiers](#identifiers) |

### Endpoint

```text
{
  "url": "<Endpoint Group metadata URL>"
}
```

The `endpoint` object MUST contain only the `url` property. Its value MUST be
an absolute, fragment-free HTTP(S) URL of an xRegistry
[Endpoint Group][Endpoint Group]'s metadata, not the messaging endpoint address.

### Identifiers

`identifiers` associates the described entity with identifiers from other
systems. An entry can identify a concept in an external dictionary, such as
an [ECLASS IRDI] or an IRI for an equipment class. An equipment
class can apply to many assets, so a matching class identifier does not
identify a particular asset. An entry can also identify the entity itself,
for example by a site's asset tag.

```text
[
  { "scheme": "<identifier scheme URI>", "value": "<identifier>" } +
]
```

Each item in this non-empty array MUST be an object with exactly two
string properties:

| Property | Meaning |
| --- | --- |
| `scheme` | An [absolute URI][Absolute URI] identifying the identifier scheme. |
| `value` | The identifier in that scheme, as a string even when it contains only digits. |

Two identifiers match only if both strings match exactly. Consumers MUST
NOT normalize either string, including by changing case or percent-encoding.

[Endpoint Group]: https://github.com/xregistry/spec/blob/main/endpoint/spec.md
[Absolute URI]: https://www.rfc-editor.org/rfc/rfc3986#section-4.3
[ECLASS IRDI]: https://eclass.eu/support/technical-specification/structure-and-elements/irdi
