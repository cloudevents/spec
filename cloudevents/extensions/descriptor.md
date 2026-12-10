# Descriptor Reference

The `describedby` attribute lets an event producer link to information shared
by several events instead of repeating it in each event. An HTTP `GET` of the
URI returns a JSON object called a Descriptor document.

For example, a CloudEvent for a "pump" might look like this:

```yaml
{
  "specversion" : "1.0",
  "type" : "com.example.pump.offline",
  "source" : "https://example.com/pump7",
  "subject" : "123",
  "id" : "A234-1234-1234",
  "time" : "2018-04-05T17:31:00Z",
  "describedby": "https://registry.example.com/descriptors/pump7",
  "data" : "connection lost"
}
```

where the `describedby` attribute references a Descriptor document that
provides additional information related to the event. The referenced document
might look like:

```yaml
{
  "documentation": "https://registry.example.com/docs/pumpDocs.html",
  "endpoint": "https://registry.example.com/endpoints/pump-telemetry",
  "message": "https://registry.example.com/messagegroups/telemetry/messages/pump"
}
```

Without going into the details of what the Descriptor document's properties
mean, consumers of the event can now retrieve that additional information via
an HTTP `GET https://registry.example.com/descriptors/pump7` if
they wish without burdening all consumers with a potentially large event.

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
- Description: The URI of the Descriptor document for this event.
- Constraints:
  - REQUIRED
  - The producer MUST supply a non-empty absolute HTTP(S) URI without a
    fragment.
  - The URI MUST support retrieval of the Descriptor document by HTTP `GET`.
    A successful response serving the Descriptor document MUST use
    `Content-Type: application/json`.

This extension does not require a particular hosting implementation. For
example, a static HTTP server or an [xRegistry](https://xregistry.io)
server can serve the document.

## Descriptor Document

A Descriptor document MUST be a JSON object with zero or more properties.
Top-level property names MUST be non-empty strings and unique within the
object. A property value can be of any JSON type.

The format of the document MUST adhere to the following pseudo-JSON:

```yaml
{
  "<name>": <JSON value> *
}
```

Where `*` means zero or more instances of the preceding property definition.

### Descriptor Document Properties

This specification defines the following Descriptor document properties:

#### `documentation` Property

- Type: `URI`
- Description: References additional documentation related to the event. This
  specification places no restrictions on the format or media type of the
  referenced document.
- Constraints:
  - OPTIONAL
  - MUST be an absolute HTTP(S) URI.

Example:

```yaml
"documentation": "https://registry.example.com/docs/pumpDocs.html"
```

#### `endpoint` Property

- Type: `URI`
- Description: Identifies the metadata of an xRegistry
  [Endpoint Group][Endpoint Group], not the messaging endpoint address.
- Constraints:
  - OPTIONAL
  - MUST be an absolute HTTP(S) URI without a fragment.

Example:

```yaml
"endpoint": "https://registry.example.com/endpoints/pump-telemetry"
```

#### `message` Property

- Type: `URI`
- Description: Identifies an xRegistry [Message Definition] for the
  CloudEvent. The definition can describe both the event's context attributes
  and its `data` independently of the transport. The link does not select a
  protocol binding or override the event's context attributes.
- Constraints:
  - OPTIONAL
  - MUST be an absolute HTTP(S) URI without a fragment.

Example:

```yaml
"message": "https://registry.example.com/messagegroups/telemetry/messages/pump"
```

### Additional Descriptor Document Properties

Additional Descriptor document properties MAY be defined in this specification
by submitting a [Pull Request](https://github.com/cloudevents/spec/pulls) with
the proposed edits to this specification.

Event producers MAY define their own Descriptor document properties. How
consumers are made aware of those properties, their semantic meaning, and
valid values is out of scope of this specification. Properties used that are
not defined within this specification SHOULD be prefixed with a reverse DNS
naming scheme to avoid potential conflicts with other properties.

### Descriptor Document Guidance

Consumers SHOULD ignore properties they do not recognize, including nested
properties.

It is STRONGLY RECOMMENDED that the producer keep the Descriptor
properties and any linked representations needed to interpret the events
unchanged for as long as consumers are expected to process or replay those
events. It is also STRONGLY RECOMMENDED that the producer use a new
Descriptor document and URI if those inputs change during that period.

This specification makes no statement with respect to security or access
control related to the Descriptor document. How that is established or
communicated between the producer and consumers, if at all, is out of scope
of this specification.

[Endpoint Group]: https://github.com/xregistry/spec/blob/main/endpoint/spec.md
[Message Definition]: https://github.com/xregistry/spec/blob/main/message/spec.md#message-definitions
