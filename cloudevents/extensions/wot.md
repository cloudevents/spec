# Web of Things

A Consumer can use a pump's [Web of Things][TD] (WoT) Thing Description
(TD) to identify the source and context of an event. The Descriptor
Reference extension's `describedby` attribute points to a Descriptor that
links to a TD and can identify an interaction in it, called an *affordance*.

The [pump telemetry example](#pump-telemetry-example) shows how a Descriptor
selects the `processData` property of Pump 7.

## Notational Conventions

As with the main [CloudEvents specification](../spec.md), the key words "MUST",
"MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as
described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

However, the scope of these key words is limited to when this profile is
used. For example, an attribute marked as "REQUIRED" needs to be included
when the event uses this profile and meets the stated conditions.

## Description Selection

`describedby` is REQUIRED on events that use this profile. It identifies
the Descriptor that supplies the event's Descriptor properties. The event
stream rules can name an entry in `thingdescription`. If the rules do not
name an entry, `thingdescription` MUST contain exactly one entry.

A Consumer can retrieve the TD from the entry's `url` and use its
[affordance selector](#affordanceselector), if present, to identify the
affordance. The Publisher MUST make the selected TD available before
events are published and SHOULD link to a specific TD version.

## WoT Descriptor properties

`thingdescription` is a map of names to objects that link to TDs.
A [Thing Model][TM] (TM) defines a reusable model for Things;
`thingmodel` is a map of names to objects that link to TMs. Names are
local to each map and match exactly. Each object has a REQUIRED `url`, an
absolute, fragment-free HTTP(S) URL of the resolved document itself.
For example, a Publisher linking to a document in xRegistry supplies the
document-view URL.

### affordanceselector

An object in `thingdescription` MAY include `affordanceselector` to select
an affordance. Omission selects the whole Thing. In `thingmodel`, this
member selects a model declaration.

When present, the member MUST be a plain [RFC 6901][JSON Pointer] string
of the form `/properties/<name>`, `/actions/<name>`, or `/events/<name>`.
It MUST identify an existing affordance or declaration in the linked
document. The selector uses RFC 6901 string-form decoding, not URI fragment
decoding. Null, empty, root, and more deeply nested selectors are invalid.
The Publisher MUST place any annotations defined for the event stream
beside the selector. The rules for the stream define each annotation's
scope, type, and when it can be omitted.

### Event binding

A `thingmodel` object MAY contain `type` to associate an event contract
with a TM or one of its declarations. An object matches only if its `type`
equals the decoded event `type` exactly. If the rules for the event stream
specify a name, only the named object can match. Otherwise, the binding
identifies a TM only when exactly one object matches. A Consumer can report
a missing, ambiguous, or invalid binding or an unavailable TM. The concrete
TD path and the TM declaration path can differ; derivation uses the model
declaration.

### planurl

An object in `thingdescription` or `thingmodel` MAY include `planurl`, an
absolute, fragment-free HTTP(S) URL for the WoT projection plan that
produced the WoT view at `url`. The rules for the event stream define the
plan's format. A Consumer can check whether the plan produced the linked
WoT view. The resolved WoT view remains valid when this OPTIONAL provenance
is unavailable.

The [WoT JSON Schema](wot.schema.json) validates the shapes of these
properties when present. It does not check the linked document or selector
target.

## Mapping Core Context Attributes

### source

[`source`](../spec.md#source) identifies the event's originating context
and follows Core's URI-reference rules. The WoT example uses the reporting
telemetry service as `source`.

### subject

[`subject`](../spec.md#subject) is OPTIONAL and retains its Core meaning.
For example, a Producer can supply `pump7` to support filtering. WoT
retrieval and correlation use the Descriptor selected by `describedby`.

### type

Core [`type`](../spec.md#type) identifies the event contract: the payload
representation, members, types, and semantics. These come from the rules
Producers and Consumers use for the event stream or from the protocol
binding. Things can share a type when they share a contract. The
dot-separated type supports code generation.

The type MUST contain one or more segments separated by single dots. Each
segment MUST start with an ASCII letter or underscore; the rest can contain
only ASCII letters, digits, and underscores. Generators still handle
language keywords. The last segment MUST be the contract revision `vN`,
with positive decimal `N` and no leading zeros.

A Producer MAY configure the complete type. Otherwise, it derives the type
from a governing TM and, for an affordance event, the corresponding
model-affordance path. When composition or derivation leaves the mapping
ambiguous, the publication configuration MUST select it explicitly.
A Producer MUST NOT infer the mapping solely from matching names or select
a TM link by position.

The Producer MUST follow these steps when deriving the type from an
eligible HTTPS TM identifier:

1. The Producer MUST use an identifier with an ASCII DNS hostname
   without empty labels or a trailing root dot. The identifier cannot
   contain user information, a port, a query, or a fragment.
2. The Producer MUST lowercase the hostname, reverse its labels, and
   join them with dots.
3. The Producer MUST append the TM identifier's path, replacing each `/`
   with `.`.
4. The Producer MUST append the model-affordance JSON Pointer path for
   an affordance event. The Producer MUST decode its [RFC 6901][JSON Pointer]
   token escaping before replacing each `/` with `.`.
5. The Producer MUST append the event-contract revision as the final segment.

For example, TM `https://models.example.com/tm/pump` and model affordance
`/properties/processData` with event-contract revision 1 produce:

```text
com.example.models.tm.pump.properties.processData.v1
```

The Producer MUST omit the affordance path from the TM-derived type for
a whole-Thing event. The rules for the event stream define how the
Producer aggregates interaction data into the payload.

Producers MUST use the same revision for the same event
contract. A Producer MUST use a new revision when the contract changes,
including when a member is added or removed, a member's type or meaning
changes, or the payload envelope changes. This applies even to
backward-compatible changes. A Producer MUST NOT reuse a revision for a
different contract with the same base type.

For example, adding a `quality` member to
`com.example.models.tm.pump.properties.processData.v1` requires
`com.example.models.tm.pump.properties.processData.v2`, even if Consumers
can ignore the new member. Changing a value or omitting or including an
OPTIONAL member preserves the revision. Changes to `describedby`, a TD
URL, the selected schema, or `subject` require a new revision only if they
change the payload contract.

The Producer MUST configure a valid complete type when the derivation is
unavailable, produces an invalid symbol, or collides with a different
event contract in the Producer's type namespace. For example,
`/tm/pump.v1` and `/tm/pump/v1` produce the same suffix.

### dataschema and datacontenttype

Core [`dataschema`](../spec.md#dataschema) and
[`datacontenttype`](../spec.md#datacontenttype) describe the schema and
media type of `data`. The rules for the event stream or the protocol
binding determine whether an external payload schema is REQUIRED.

A Consumer can use `dataschema` for payload validation when present, or the
Descriptor's `schema.url` when `dataschema` is absent and `schema` is
present. The Consumer can check Descriptor selectors independently of the
schema source.

Producers and Descriptor publishers SHOULD supply one schema source or
identify the same schema in both. Producers SHOULD omit `dataschema`
when the Descriptor supplies the schema.

A Consumer can report a missing REQUIRED schema or a validation problem,
such as an invalid schema property, an invalid selector, an unavailable
schema, or an unsupported format.

The schema supplied for payload validation MUST describe the actual
payload, including its encoding and envelope. For example, a TD URL belongs
in `dataschema` only when it identifies the schema for `data` itself. The
rules for the event stream or the protocol binding map an affordance's
DataSchema to the wire payload and can require a specific schema version
independently of the TD version.

## Pump telemetry example

This event reports a reading from the `processData` property of Pump 7:

```json
{
  "specversion": "1.0",
  "id": "sample-4711",
  "source": "urn:example:actor:telemetry-service",
  "type": "com.example.models.tm.pump.properties.processData.v1",
  "subject": "pump7",
  "describedby": "https://devices.example/pump7/descriptors/process-data.json",
  "datacontenttype": "application/json",
  "data": {
    "Speed": 1500,
    "Pressure": 4.5
  }
}
```

An HTTP `GET` of `describedby` returns the following Descriptor. A Consumer
can retrieve the only TD at `url` and use `affordanceselector` to identify
the property in it. The `schema` property links to the schema for the object
in `data`.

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
  }
}
```

## Whole-Thing example

To report the pump's aggregate state, the Producer uses
`com.example.models.tm.pump.v1` as `type` and points `describedby` to a
Descriptor whose TD object omits `affordanceselector`. The `schema` property
links to the schema for the aggregate object, including both `processData`
and `running`.

```json
{
  "thingdescription": {
    "pump7": {
      "url": "https://devices.example/pump7/td.json"
    }
  },
  "schema": {
    "url": "https://schemas.example/pump-state/versions/3"
  }
}
```

## Relationship to Other Extensions

An event that also uses the [OPC UA extension](opcua.md) MUST follow
its combined WoT mapping for native message types, sequence counters, and
writer identities.

## Security Considerations

Producer-supplied context attributes alone do not authenticate the
Producer or any linked document. Trust in a document does not establish
trust in or grant access to its model lineage or dependencies.
Correlating an event with an affordance does not authorize invoking it.

[TD]: https://www.w3.org/TR/wot-thing-description11/
[TM]: https://www.w3.org/TR/wot-thing-description11/#thing-model
[JSON Pointer]: https://www.rfc-editor.org/rfc/rfc6901
