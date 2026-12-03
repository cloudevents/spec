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
  - REQUIRED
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

```yaml
{
  "<name>": <JSON value> *
}
```

### Pump telemetry example

The Descriptor for Pump 7 links to metadata for its telemetry endpoint.
It also identifies the pump by its site asset tag.

```yaml
{
  "endpoint": "https://registry.example/endpoints/pump-telemetry",
  "identifiers": [
    {
      "type": "https://site.example/id/asset-tag",
      "value": "Pump-7"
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

For example, another extension could define a `documentation` property
that links to documentation for the event stream:

```yaml
{
  "documentation": "https://docs.example/events"
}
```

### Publication guidance

It is STRONGLY RECOMMENDED that the Publisher keep the Descriptor
properties and any linked representations needed to interpret the events
unchanged for as long as Consumers are expected to process or replay those
events. It is also STRONGLY RECOMMENDED that the Publisher use a new
Descriptor URL if those inputs change during that period.

## Descriptor properties

This specification defines the following Descriptor properties:

| Property | Definition |
| --- | --- |
| `endpoint` | [Endpoint Group](#endpoint) |
| `identifiers` | [Identifiers from other systems](#identifiers) |

### Endpoint

`endpoint` MUST be a JSON string containing an absolute HTTP(S) URI
without a fragment. It identifies the metadata of an xRegistry
[Endpoint Group][Endpoint Group], not the messaging endpoint address.

```yaml
"endpoint": "https://registry.example/endpoints/pump-telemetry"
```

### Identifiers

`identifiers` carries identifiers whose `type` defines what the `value`
identifies and the scope in which it is assigned. A value can identify
an asset in an external system, a resource managed by a service, or a
classifier from a dictionary or vocabulary.
See [ECLASS][ECLASS IRDI], the [IEC Common Data Dictionary][IEC 61360-4],
and [ISO 5598][ISO 5598 vocabulary]. A classifier can apply to many
assets, so a matching classifier does not identify a particular asset.

```yaml
[
  {
    "type": "<identifier type URI>",
    "value": "<identifier>"
  } +
]
```

Each item in this non-empty array MUST be an object with exactly two
string properties:

| Property | Meaning |
| --- | --- |
| `type` | An [absolute URI][Absolute URI] that identifies the type defining the meaning and scope of `value`. |
| `value` | The identifier in the scope defined by `type`, as a string even when it contains only digits. |

Two identifiers match only if both strings match exactly. Consumers MUST
NOT normalize either string, including by changing case or percent-encoding.

The array keeps each value with its type. It can carry multiple values
of the same type without defining a top-level property for each type.
A dedicated property is useful when the extension itself defines
what the value means or how Consumers use it.

[Endpoint Group]: https://github.com/xregistry/spec/blob/main/endpoint/spec.md
[Absolute URI]: https://www.rfc-editor.org/rfc/rfc3986#section-4.3
[ECLASS IRDI]: https://eclass.eu/support/technical-specification/structure-and-elements/irdi
[IEC 61360-4]: https://webstore.iec.ch/en/publication/19713
[ISO 5598 vocabulary]: https://www.iso.org/standard/67985.html
