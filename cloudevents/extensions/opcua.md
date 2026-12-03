# OPC UA

This extension lets a Consumer route
[OPC UA](https://reference.opcfoundation.org/Core/Part1/v105/docs/)
[PubSub](https://reference.opcfoundation.org/Core/Part14/v105/docs/)
messages using CloudEvents attributes. A DataSetWriter publishes a
DataSetMessage that carries measurements or an event. The
[HTTP keyframe example](#http-keyframe) shows how `type` identifies a
keyframe and `subject` identifies its writer.

When Consumers need metadata shared by a stream, the Producer can use the
Descriptor Reference extension's `describedby` attribute to point to a
Descriptor. This **Processing Descriptor** supplies shared inputs. For example,
the `opcua` object can contain Publisher and DataSetWriter identifiers:

```json
{
  "opcua": {
    "opcuapublisherid": "UInt16:12",
    "opcuadatasetwriterid": 17
  }
}
```

Values such as the event ID and time stay with each event. The
[OPC UA Descriptor profile](#opc-ua-descriptor-profile) defines the shared
fields. The [combined WoT mapping](#wot-mapping) covers events that also
use the Web of Things (WoT) profile.

## Notational Conventions

As with the main [CloudEvents specification](../spec.md), the key words "MUST",
"MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as
described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

However, the scope of these key words is limited to when this extension is
used. For example, an attribute marked as "REQUIRED" needs to be included
when the event uses this extension and meets the stated conditions.

## Mapping of REQUIRED Attributes

### id

MUST map to [Network Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.3#Table163)
field `MessageId`.

### source

MAY map to [Application
Description](https://reference.opcfoundation.org/Core/Part4/v104/docs/7.1) field
`applicationUri` of the OPC UA server or to a customer-configured identifier
such as a unified namespace path.

### type

MAY map to the
[Data Set Message Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `MessageType`. For data and event messages without the WoT profile,
the Producer MUST use that native value as `type` when the DataSetMessage
`MessageType` field is absent from `data`. For a retained header, the
native content mask determines whether it carries that field.

A Producer using the WoT profile MUST instead follow its semantic
event-type rules and the [opcuamessagetype](#opcuamessagetype) requirements
for conveying the native message type. The [WoT mapping section](#wot-mapping)
specifies the combined mapping.

## Mapping of OPTIONAL Attributes

### datacontenttype

MUST be `application/json` for OPC UA PubSub JSON payloads and MAY be
appended with `+gzip` when the payload is gzip compressed.

### dataschema

PubSub metadata messages carry type information. For non-OPC UA Consumers
or alternate encodings such as Avro, `dataschema` is REQUIRED and MUST
identify the version of a schema based on that metadata.

The schema identified by `dataschema` MUST describe `data`, including the
NetworkMessage envelope if retained.

### subject

For metadata, data, and event messages, `subject` MAY map to either
[Data Set Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `DataSetWriterId` or `DataSetWriterName`.
A Producer using the WoT profile MUST instead follow its rules for `subject`.

When the OPC UA-specific mapping is used for a native OPC UA event message
(`MessageType` equals `ua-event`), `subject` MUST be appended with "/" and the
[Base Event Type](https://reference.opcfoundation.org/Core/Part5/v104/docs/6.4.2)
field `EventId`.

### time

MUST map to [Data Set Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `Timestamp`.

## Mapping for other extensions

The following well-known extension attributes apply to data and event
messages. The retained DataSetMessage `MessageType` field identifies the
native message type when present. Otherwise, `opcuamessagetype` identifies
it in the WoT mapping and `type` identifies it in the non-WoT mapping.

### sequence

Without WoT, `sequence`, if present, MUST map to the native DataSetMessage
[`SequenceNumber`][UA SequenceNumber]. The Publisher increments it per
DataSetWriter.
The Producer MUST scope `source` to the writer's ordering scope and format
`sequence` so lexical comparison preserves event order, for example by
padding the unsigned decimal value to ten digits. The Producer MUST NOT
use the counter if a reset, rollover or shared source prevents that ordering.

The [combined mapping](#wot-mapping) defines `sequence` for events using WoT.

### traceparent

The [Distributed Tracing extension](./distributed-tracing.md#traceparent)
defines `traceparent`.

### tracestate

The [Distributed Tracing extension](./distributed-tracing.md#tracestate)
defines `tracestate`.

### recordedtime

The [Recorded Time extension](./recordedtime.md#recordedtime) defines
`recordedtime`.

## Attributes

### opcuametadatamajorversion

- Type: `Integer`
- Description: Links dataset message to the current version of the metadata.
Contains value from `MajorVersion` of [Data Set Message Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164) field `MetaDataVersion`.
- Constraints
  - OPTIONAL, subject to the [metadata-version rules](#metadata-versions)

### opcuametadataminorversion

- Type: `Integer`
- Description: Links dataset message to the current version of the metadata.
Contains value from `MinorVersion` of [Data Set Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `MetaDataVersion`.
- Constraints
  - OPTIONAL, subject to the [metadata-version rules](#metadata-versions)

Both event attributes map unsigned [VersionTime][UA VersionTime] to
CloudEvents `Integer` (`0` to `2147483647`, inclusive). Producers MUST
preserve the value or report an encoding error, without truncation, wrap
or signed reinterpretation. Descriptor metadata and applicable native
payload representations can preserve the full native range.

### opcuastatus

- Type: `Integer`
- Description: Defines the overall status of the data set message, maps to
[Data Set Message Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164) field `Status`.
- Constraints
  - OPTIONAL
  - REQUIRED if status is not _Good_ and `data` omits the native `Status` field
  - MAY be omitted if status is _Good_ or `data` retains the native `Status`
    field.

CloudEvents `Integer` is limited to the signed 32-bit range. If the status
to be conveyed in `opcuastatus` cannot be represented, the Producer MUST
report an error rather than omit it, wrap the value, or report it as _Good_.

### opcuamessagetype

- Type: `String`
- Description: Carries the OPC UA PubSub DataSetMessage type when its
  `MessageType` field is absent from `data`.
- Constraints
  - OPTIONAL
  - In combination with the WoT profile, the value is REQUIRED for data and
    event messages when `data` omits the DataSetMessage `MessageType` field,
    including when other DataSetMessage header fields are retained.
  - The Producer MUST omit this attribute when `data` includes the
    DataSetMessage `MessageType`.
  - The Producer MUST map this attribute to the Data Set Message Header
    `MessageType`.
  - The value MUST be the native OPC UA message type, such as `ua-keyframe`,
    `ua-deltaframe` or `ua-event`.

### opcuasequence

- Type: `String`
- Description: Carries the native DataSetMessage sequence counter without
  assigning CloudEvents Sequence extension ordering semantics to it.
- Constraints
  - OPTIONAL
  - The Producer MUST use a canonical unsigned decimal representation in
    the range `0` to `4294967295`, inclusive, with no leading zero except
    for `0`, when supplying this attribute.
  - In combination with the WoT profile, REQUIRED for keyframe, deltaframe
    and event messages.
  - The Producer MUST map this attribute to the Data Set Message Header
    `SequenceNumber`. The
    [OPC UA JSON mapping][UA DataSetWriterName] defines this field as `UInt32`;
    the String representation retains the full range of that value.

## Publisher and Writer Metadata

The following names identify the OPC UA Publisher and DataSetWriter in the
`opcua` property of the Descriptor referenced by `describedby`. The native
envelope carries these values under their OPC UA field names.
The [combined WoT mapping](#wot-mapping) defines when the identities are
REQUIRED; in the OPC UA-only mapping these values are OPTIONAL.

| Name | Value |
| --- | --- |
| `opcuapublisherid` | The native PublisherId, represented as a string. |
| `opcuadatasetwriterid` | The native DataSetWriterId, represented as an integer. |
| `opcuadatasetwritername` | The configured DataSetWriterName, represented as a string. |

In a full [Part 14 NetworkMessage][UA NetworkMessage], the Consumer obtains the
PublisherId from the NetworkMessage header and the DataSetWriterId or
DataSetWriterName from its single DataSetMessage header. Those fields retain
their native names and encodings. The following representation rules apply to
their equivalents in the Descriptor.

`opcuapublisherid` MUST use `<BuiltInType>:<value>`. The type MUST be `Byte`,
`UInt16`, `UInt32`, `UInt64`, or `String`, as defined for the native
[PublisherId][UA PublisherId]. For an unsigned integer type, the value MUST be
the nonzero unsigned decimal representation within that type's range, without
a sign or leading zeros. For `String`, the value MUST be the unpadded base64url
encoding of the non-empty PublisherId's UTF-8 bytes. If the message encoding
does not preserve the PublisherId's type, the Producer obtains it from
configuration. If the type cannot be determined, the Producer MUST report an
error rather than assign one.

`opcuadatasetwriterid` MUST map to the native DataSetWriterId. It MUST be in
the range 1 to 65535, inclusive; [OPC UA reserves zero][UA DataSetWriterId]
as a null value.
`opcuadatasetwritername` MUST be non-empty and match the DataSetWriter's
configured name. For JSON message mapping, this is the
[`DataSetWriterName` field][UA DataSetWriterName] when present in the
DataSetMessage; otherwise the Producer obtains it from configuration.

If both writer values are supplied, they MUST identify the same DataSetWriter.
A writer name MUST uniquely identify the DataSetWriter within the PublisherId
scope.

When an identity is supplied in both the Descriptor and the native envelope,
the representations MUST identify the same native Publisher or DataSetWriter.
For example, the PublisherId represented as `UInt16:12` in a Descriptor is
encoded as `"12"` in a JSON NetworkMessage.

## General Constraints

- OPC UA messages MUST use CloudEvents binary mode.
- OPC UA PubSub JSON messages MUST be encoded using non-reversible encoding.
  Metadata messages or a schema referenced by `dataschema` supply the
  decoding information.
- A Producer MAY retain the full Part 14 NetworkMessage envelope in `data`.
  Otherwise, the payload MUST omit the NetworkMessage and DataSetMessage
  headers and supply their applicable information through the mappings in
  this extension.
- OPC UA PubSub JSON messages MUST contain exactly one DataSetMessage,
  even when a full NetworkMessage envelope is retained.

A Producer MUST supply the REQUIRED CloudEvents attributes and, when the
WoT mapping applies, the per-event `opcuasequence` even with a retained
envelope.
Native message type conveyance follows [type](#type) and
[opcuamessagetype](#opcuamessagetype), according to whether the WoT profile
is used and whether the DataSetMessage `MessageType` field is present.
Any duplicated native values MUST agree after applying the specified mappings.

## OPC UA Descriptor Profile

This profile defines Descriptor fields for OPC UA Part 14 Publisher,
DataSetWriter, DataSet and ConfigurationVersion metadata. A Processing
Descriptor is OPTIONAL. The native envelope and event can also carry inputs.

### Descriptor property

A message stream here is a configured flow from one Publisher and
DataSetWriter with a defined payload contract. A broker topic or a
CloudEvents `source` can carry several such streams.

Publishers MUST derive shared values from the native writer and metadata
configuration for the emitted message. When the rules Producers and
Consumers use for the event stream call for a Descriptor to supply writer
metadata, Publishers SHOULD store stream-constant values in the `opcua`
property. The property is a single JSON object that contains those values
inline and MUST omit `url`. When `opcua` supplies shared inputs, the
Descriptor URL MUST identify a fixed version so that replay selects the
same inputs.

If `opcua` is absent, the Descriptor supplies no writer metadata.
If present, its value MUST conform to the rules below.

### Shared Stream Metadata in a Descriptor

Each member in the following table is OPTIONAL in `opcua`. The binding
determines which values the event needs. JSON null is not a valid value for
any of the listed members.

| Member of `opcua` | JSON representation | Meaning and conditions |
| --- | --- | --- |
| `opcuapublisherid` | String | The stream's typed native PublisherId, under the rules in [Publisher and Writer Metadata](#publisher-and-writer-metadata). |
| `opcuadatasetwriterid` | Integer, `1` to `65535` | The stream's native DataSetWriterId, when used. |
| `opcuadatasetwritername` | Non-empty String | The stream's exact configured DataSetWriterName, when used. |
| `opcuadatasetname` | Non-empty String | The `Name` of the applicable DataSet metadata. |
| `opcuametadatamajorversion` | Integer, `0` to `4294967295` | The native MajorVersion, when `dataschema` is absent. |
| `opcuametadataminorversion` | Integer, `0` to `4294967295` | The native MinorVersion, when `dataschema` is absent. |

Ranges are inclusive. Publisher and writer fields MUST follow [Publisher
and Writer Metadata](#publisher-and-writer-metadata).

#### Metadata versions

The Publisher MUST represent each Descriptor metadata-version field as a
JSON integer in the full `VersionTime` (`UInt32`) range.

Metadata-version values retain their native [ConfigurationVersion][UA
ConfigurationVersion] meaning. The Publisher MUST apply Part 14's
MajorVersion and MinorVersion update rules independently of Descriptor
versioning.

When `dataschema` is present, Producers MUST NOT include metadata-version
values in CloudEvents context attributes or the `opcua` property. Native
fields retained in `data` are unaffected.

#### DataSet name

`opcuadatasetname` belongs only in Descriptor metadata. It MUST equal
`DataSetMetaDataType.Name` from the applicable
[DataSet metadata][UA DataSet Metadata] or its approved configuration.
It is descriptive and can recur across writers. It does not replace a
REQUIRED native identifier.

### Using shared inputs

For the listed values, an applicable Descriptor satisfies this extension's
presence requirements for the corresponding field, including those of the
combined WoT mapping. A Producer MAY omit the corresponding event attribute.

The [identity consistency rules](#publisher-and-writer-metadata) apply
across the Descriptor and native envelope. If an event attribute and the
Descriptor both supply a metadata version, their typed values MUST agree.

`describedby` identifies the Processing Descriptor that supplies native
metadata for an event. No Descriptor metadata is available if `describedby`
is invalid or the referenced Descriptor is unavailable or invalid. The
native payload can still be interpreted if the envelope and explicit event
attributes supply all the metadata it needs. This is independent of WoT
correlation.

The Descriptor Publisher MUST NOT change these values in a Descriptor Version
after any Producer is configured with its URL. A change requires a new
Descriptor Version and reconfigured Producers. The OPC UA identifiers
determine the writer identity. The Descriptor version identifies the
shared inputs. The Producer MUST apply
the WoT profile's `type` revision rules when the WoT payload contract changes.

Values that vary by occurrence remain in each event. In particular,
the Producer MUST supply `opcuamessagetype`, `opcuasequence`, `opcuastatus`,
`id`, and `time` on the event when their respective rules require them.
Tracing, recording time, and CloudEvents `sequence` values also come from
the event itself. Core attributes retain their CloudEvents placement and
meaning.

An OPC UA-only event can omit `describedby`. In that case the Producer
MUST supply all REQUIRED OPC UA values through the other applicable locations.
Producers SHOULD use Descriptor metadata only when the intended Consumers
support the agreed mapping.

JSON integers in this profile preserve the full native ranges. An alternate
serialization or generated schema MUST preserve those same values, or report
an encoding error. For example, an Avro schema needs a type wide enough to
preserve the full UInt32 range.

The [OPC UA JSON Schema](opcua.schema.json) checks the structure of `opcua`
when present. The representation, range, and event context rules above
also apply.

## WoT mapping

When a CloudEvent uses both this extension and the WoT profile, `describedby`
is REQUIRED by the WoT profile's Description Selection rules. The same
Descriptor supplies the WoT selection and any Descriptor-based OPC UA
metadata. For data and event messages, the following mappings take
precedence over the corresponding OPC UA-only mappings:

- The Producer MUST use the WoT `type` and `subject` mappings.
  The Producer MUST keep the native `EventId` in the OPC UA event payload.
  The Producer MUST convey the native message type under the
  [`opcuamessagetype`](#opcuamessagetype) rules.
- The Producer MUST supply the native PublisherId and at least one of
  DataSetWriterId and DataSetWriterName. For each REQUIRED value not carried
  in the native envelope, the Producer MUST supply it in the `opcua` property
  of the Descriptor referenced by `describedby`, under
  [Publisher and Writer Metadata](#publisher-and-writer-metadata).
- The Producer MUST use [`opcuasequence`](#opcuasequence) for the native
  `SequenceNumber`.
  If the Producer also supplies CloudEvents `sequence`, it MUST satisfy
  the [Sequence extension](sequence.md) independently. The Producer MUST
  obtain that value independently of `opcuasequence`.

All other applicable OPC UA requirements remain in effect.

## Examples

The OPC UA-only examples use writer name `energy-consumption-asset` in
`subject`.

### Metadata message

Cloud applications use the metadata message to interpret the structure and
meaning of DataSetMessages.

```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMetaData/publisher-on-ot-edge
Content Type: application/json; charset=utf-8

------------- User Properties ----------------

specversion: 1.0
type: ua-metadata
time: 2024-03-28T21:56:24Z
id: 1234-1234-1234
source: https://factory.example.com/aggregationserver/opcua/energy-consumption-asset
datacontenttype: application/json; charset=utf-8
subject: energy-consumption-asset
       .... further attributes ...

------------------ payload -------------------

{
    ... application data (OPC UA PubSub metadata) ...
    "ConfigurationVersion": {
      "MajorVersion": 672338910,
      "MinorVersion": 672341762
    }
    ...
}

-----------------------------------------------
```

### Telemetry message

A `ua-deltaframe` carries values for OPC UA nodes that changed during a
given interval. A `ua-keyframe` carries values for all monitored nodes.
The metadata message lists those nodes and their types. The
`opcuametadatamajorversion` and `opcuametadataminorversion` attributes
identify the corresponding metadata message. Consumers can process delta
frames on the hot path, the cold path, or both, and can use keyframes to
update last-known-value tables.

This example uses a writer-specific `source` for sequence ordering.

```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMessage/publisher-on-ot-edge
Content Type: application/json; charset=utf-8

------------- User Properties ----------------

specversion: 1.0
type: ua-deltaframe
time: 2024-03-28T21:56:42Z
id: 1235-1235-1235
source: https://factory.example.com/aggregationserver/opcua/energy-consumption-asset
datacontenttype: application/json; charset=utf-8
subject: energy-consumption-asset
sequence: 0000000007
traceparent: 4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00000011
recordedtime: 2024-03-28T21:56:43Z
opcuametadatamajorversion: 672338910
opcuametadataminorversion: 672341762
       .... further attributes ...

------------------ payload -------------------

{
    ... application data
        (OPC UA PubSub JSON single dataset Message)...
}

-----------------------------------------------
```

#### OPC UA PubSub JSON single dataset Message

Mapping OPC UA PubSub header fields to CloudEvents attributes simplifies
the payload and lets systems use the same attributes across protocols.

```text
{
    "IsRunning": {
        "Value": true,
        "SourceTimestamp": "2024-03-29T07:31:19.555Z"
    },
    "EnergyConsumption": {
        "Value": 31
        "SourceTimestamp": "2024-03-29T07:31:37.546Z",
        "StatusCode": {
            "Code":1073741824,
            "Symbol":"Uncertain"
        }
    },
    "EnergyPeak": {
        "Value": 54
        "SourceTimestamp": "2024-03-29T07:31:06.978Z"
    },
    "EnergyLow": {
        "Value": 22
        "SourceTimestamp": "2024-03-29T07:31:17.582Z"
    }
}

```

### Event message

The message carries one event. The Producer adds its identifier to
`subject` so systems can route it without parsing the payload. Recipients
include manufacturing execution systems (MES), supervisory control and
data acquisition (SCADA) systems, alerting systems, and operator terminals
(HMI clients). Routing can serve hot-path and cold-path processing. The
`opcuametadatamajorversion` and `opcuametadataminorversion` attributes
identify the corresponding metadata message.

```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMessage/publisher-on-ot-edge
Content Type: application/json; charset=utf-8

------------- User Properties ----------------

specversion: 1.0
type: ua-event
time: 2024-03-28T21:57:01Z
id: 1236-1237-1238
source: https://factory.example.com/aggregationserver/opcua/energy-consumption-asset
datacontenttype: application/json; charset=utf-8
subject: energy-consumption-asset/444321
sequence: 0000000018
traceparent: caffef3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00000011
recordedtime: 2024-03-28T21:57:01Z
opcuametadatamajorversion: 672338910
opcuametadataminorversion: 672341762
       .... further attributes ...

------------------ payload -------------------

{
    ... application data
        (OPC UA PubSub JSON Single Event Message)...
}

-----------------------------------------------
```

### Telemetry message with different Encoding

CloudEvents carries the same OPC UA routing information when the payload
uses a different encoding and an external schema. Here the payload uses
Avro binary encoding, `dataschema` identifies its schema, and `source` is
a customer-configured hierarchical path.

```text
------------------ PUBLISH -------------------

Topic Name: bottling-company/amsterdam/FillingArea1/FillingLine9/Cell1/Conveyor
Content Type: application/avro

------------- User Properties ----------------

specversion: 1.0
type: ua-keyframe
time: 2024-03-28T23:59:59Z
id: 6235-7235-8235
source: bottling-company/amsterdam/FillingArea1/FillingLine9/Cell1/Conveyor
datacontenttype: application/avro
subject: energy-consumption-asset
dataschema: http://example.com/schemas/energy-consumption-asset/v1.8
sequence: 0000003141
traceparent: 22222f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00000011
recordedtime: 2024-03-28T23:59:59Z
       .... further attributes ...

------------------ payload -------------------

    ... application data
        (OPC UA PubSub Single DataSet Message as AVRO binary)...

-----------------------------------------------
```

### HTTP keyframe

This request uses CloudEvents binary mode. The Consumer already has the
OPC UA metadata for this stream.

```http
POST /events HTTP/1.1
Host: consumer.example
Content-Type: application/json
Content-Length: 16
ce-specversion: 1.0
ce-id: pump7-sample-1
ce-source: urn:example:pump7
ce-type: ua-keyframe
ce-subject: pump7-process
ce-time: 2026-10-29T12:00:00Z

{"Pressure":4.5}
```

### WoT and OPC UA telemetry message

This binary-mode keyframe uses the WoT event type. Its Descriptor selects
the pump's `processData` property and supplies publisher and writer metadata.
The event carries `dataschema`, the native OPC UA message type, and the
sequence. This example uses writer ID `17` within publisher `UInt16:12`.

```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMessage/pump
Content Type: application/json

------------- User Properties ----------------

specversion: 1.0
id: ua-message-25460
source: urn:example:actor:telemetry-service
type: com.example.models.tm.pump.properties.processData.v1
subject: pump7
time: 2026-10-29T12:00:00Z
describedby: https://registry.example/descriptorgroups/streams/descriptors/pump7-telemetry/versions/1
dataschema: https://schemas.example/pump-process-data/versions/3
opcuamessagetype: ua-keyframe
opcuasequence: 4294967295

------------------ payload -------------------

{
  "Speed": 1500,
  "Pressure": 4.5
}

-----------------------------------------------
```

The referenced Descriptor version contains these properties:

```json
{
  "thingdescription": {
    "pump7": {
      "url": "https://devices.example/pump7/td.json",
      "affordanceselector": "/properties/processData"
    }
  },
  "opcua": {
    "opcuapublisherid": "UInt16:12",
    "opcuadatasetwriterid": 17
  }
}
```

The Consumer selects `/properties/processData` from the linked TD, uses
`dataschema` to locate the payload schema, and reads the native identity
from `opcua`. The event's `subject` is available for filtering.

#### WoT telemetry with a retained NetworkMessage envelope

This event retains the full Part 14 NetworkMessage envelope. Its PublisherId
and DataSetWriterId satisfy the identity requirements. Part 14 JSON encodes
the configured PublisherId `UInt16:12` as the string `"12"`.

`describedby` selects the Descriptor from the WoT profile's pump telemetry
example for the Thing and affordance. `dataschema` identifies the envelope's
schema. The event type uses revision `v2` because retaining the envelope
changes the payload contract.

```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMessage/pump
Content Type: application/json

------------- User Properties ----------------

specversion: 1.0
id: ua-message-25461
source: mqtt://site/line/cell/device/sensor
type: com.example.models.tm.pump.properties.processData.v2
describedby: https://devices.example/pump7/descriptors/process-data.json
time: 2026-10-29T12:00:01Z
dataschema: https://schemas.example/pump-process-data-envelope/versions/1
opcuasequence: 0

------------------ payload -------------------

{
  "MessageId": "ua-message-25461",
  "MessageType": "ua-data",
  "PublisherId": "12",
  "Messages": [
    {
      "DataSetWriterId": 17,
      "MessageType": "ua-keyframe",
      "SequenceNumber": 0,
      "Timestamp": "2026-10-29T12:00:01Z",
      "Payload": {
        "Speed": 1500,
        "Pressure": 4.5
      }
    }
  ]
}

-----------------------------------------------
```

The rollover from `4294967295` to `0` is carried in `opcuasequence`. The
retained DataSetMessage header supplies the native `MessageType`.

## Descriptor Retrieval Security

Writer metadata does not establish trust in the Descriptor, authenticate
the Publisher, or authorize access to the TD.

[UA DataSetWriterName]: https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table185
[UA NetworkMessage]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/7.2.5.3
[UA DataSetWriterId]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/6.2.4.1
[UA PublisherId]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/6.2.7.1
[UA SequenceNumber]: https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.3
[UA DataSet Metadata]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/6.2.3.2.3
[UA VersionTime]: https://reference.opcfoundation.org/specs/OPC-10000-4/v1.05.07/7.43
[UA ConfigurationVersion]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/6.2.3.2.6
