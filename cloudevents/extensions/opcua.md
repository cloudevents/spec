# OPC UA

This extension maps [OPC UA](https://reference.opcfoundation.org/Core/Part1/v105/docs/)
[PubSub](https://reference.opcfoundation.org/Core/Part14/v105/docs/) data,
event and metadata messages to CloudEvents.

For JSON-Minimal action requests and responses, only the
[`opcuastatus`](#opcuastatus) rules in this extension apply. Actions do not
require a DataSetMessage.

## Notational Conventions

As with the main [CloudEvents specification](../spec.md), the key words "MUST",
"MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT",
"RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be interpreted as
described in [RFC 2119](https://tools.ietf.org/html/rfc2119).

However, the scope of these key words is limited to when this extension is used.
For example, an attribute being marked as "REQUIRED" does not mean it needs to
be in all CloudEvents, rather it needs to be included only when this extension
is being used.

## Mapping of REQUIRED Attributes

### id

MUST map to [Network Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.3#Table163)
field `MessageId`.

### source

MUST either map to [Application
Description](https://reference.opcfoundation.org/Core/Part4/v104/docs/7.1) field
`applicationUri` of the OPC UA server or to a customer configured identifier
like a unified namespace path.

### type

MUST map to [Data Set Message Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `MessageType`.

## Mapping of OPTIONAL Attributes

### datacontenttype

MUST be `application/json` for OPC UA PubSub JSON payload and MAY be appended with
`+gzip` when the payload is gzip compressed.

### dataschema

OPC UA provides type information as part of PubSub metadata messages, for non
OPC UA consumers or when different payload encoding like Avro is used, it is
REQUIRED to provide schema information (based on metadata information) in a
separate format like [JSON schema](https://json-schema.org/specification) or
[Avro schema](https://avro.apache.org/docs/1.11.1/specification/) or others. For
those cases the attribute references the schema and is used for versioning.

### subject

For metadata, event and data messages (type one of `ua-metadata`, `ua-keyframe`,
`ua-deltaframe`, `ua-event`), `subject` MUST map to either [Data Set Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `DataSetWriterId` or `DataSetWriterName`.

For event messages (type equals to `ua-event`) `subject` MUST be appended with
"/" and [Base Event Type](https://reference.opcfoundation.org/Core/Part5/v104/docs/6.4.2)
field `EventId`.

### time

MUST map to [Data Set Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `Timestamp`.

## Mapping for other extensions

For data and event messages (`ua-keyframe`, `ua-deltaframe`, `ua-event`),
`sequence`, `traceparent` and `recordedtime` are REQUIRED unless otherwise
specified by the [WoT mapping](#wot-mapping).

### sequence

Attribute as defined by [sequence extensions](./sequence.md) MUST map to [Data
Set Message Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `SequenceNumber`.

### traceparent

Attribute as defined by [distributed-tracing extension](./distributed-tracing.md)
to allow tracing from event publisher towards consumer.

### tracestate

Attribute as defined by [distributed-tracing extension](./distributed-tracing.md)
MAY be used to allow tracing from event publisher towards consumer.

### recordedtime

Attribute as defined by [recordedtime extension](./recordedtime.md) to
determine the latency between event publisher towards consumer.

## Attributes

### opcuametadatamajorversion

- Type: `Integer`
- Description: Links dataset message to the current version of the metadata.
Contains value from `MajorVersion` of [Data Set Message Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164) field `MetaDataVersion`.
- Constraints
  - OPTIONAL but MUST NOT be present if `dataschema` is used

### opcuametadataminorversion

- Type: `Integer`
- Description: Links dataset message to the current version of the metadata.
Contains value from `MinorVersion` of [Data Set Message
Header](https://reference.opcfoundation.org/Core/Part14/v105/docs/7.2.5.4#Table164)
field `MetaDataVersion`.
- Constraints
  - OPTIONAL but MUST NOT be present if `dataschema` is used

### opcuastatus

- Type: `String`
- Description: The overall [StatusCode][UA StatusCode] from the `Status`
  field of the [DataSetMessage][UA DataSetMessage] or
  [ActionResponse][UA ActionResponse]. A CloudEvents `Integer` cannot
  represent a StatusCode with _Bad_ severity.
- Constraints
  - The value MUST encode the full `UInt32` StatusCode, including the
    severity and `InfoBits`, as an unsigned decimal string from `0` to
    `4294967295`. It MUST contain only ASCII digits, without a sign,
    whitespace or leading zeros. Zero MUST be encoded as `0`.
  - For data and event messages, `opcuastatus` is REQUIRED for every nonzero
    `DataSetMessage.Status`, even when the severity is _Good_. If the status
    is zero, the attribute MAY be omitted. Its absence means zero.
  - A JSON-Minimal action response MUST carry `opcuastatus` with the value
    of `ActionResponse.Status`, even when that value is zero.
  - A JSON-Minimal action request MUST NOT carry `opcuastatus`.

## General Constraints

The following constraints apply to the DataSet mapping:

- OPC UA messages MUST use `binary-mode` of CloudEvents.
- OPC UA PubSub JSON messages MUST be encoded using non-reversible encoding as
the decoding information is contained in metadata messages or by schema
referenced via `dataschema` attribute.
- Payload of OPC UA PubSub JSON messages MUST NOT contain Network Message Header
and Data Set Header as that information is mapped into CloudEvents attributes.
- OPC UA PubSub JSON messages MUST contain exactly one dataset message.

## OPC UA Descriptor Profile

The Descriptor Reference extension's `describedby` attribute can point to
a Descriptor containing OPC UA stream metadata. When used for this purpose,
`describedby` MUST identify a fixed Descriptor version. The OPTIONAL `opcua`
property is an inline JSON object. Its members are OPTIONAL except as
specified by the [WoT mapping](#wot-mapping).

| Member of `opcua` | JSON representation | Meaning |
| --- | --- | --- |
| `opcuapublisherid` | String | The native [PublisherId][UA PublisherId], encoded as specified below. |
| `opcuadatasetwriterid` | Integer, `1` to `65535` | The native DataSetWriterId. |
| `opcuadatasetwritername` | Non-empty String | The configured DataSetWriterName. |
| `opcuadatasetname` | Non-empty String | The `Name` of the applicable DataSet metadata. |
| `opcuametadatamajorversion` | Integer, `0` to `4294967295` | The native MajorVersion. |
| `opcuametadataminorversion` | Integer, `0` to `4294967295` | The native MinorVersion. |

`opcuapublisherid` MUST use `<BuiltInType>:<value>` with the native
PublisherId type: `Byte`, `UInt16`, `UInt32`, `UInt64`, or `String`.
For an unsigned type, `<value>` is a nonzero decimal integer in that type's
range, without a sign or leading zeros. For `String`, `<value>` is the
unpadded base64url encoding of the non-empty PublisherId's UTF-8 bytes.

If both writer fields are present, they MUST identify the same DataSetWriter.
A Descriptor can supply metadata versions in place of the corresponding event
attributes. If both carry the same metadata version field, the values MUST
agree. If a metadata version in `opcua` exceeds the CloudEvents `Integer`
maximum of `2147483647`, the corresponding event attribute MUST be omitted.
For example, if `opcua` gives `opcuametadatamajorversion` as `2147483648`,
the event omits that attribute. The same applies to `opcuametadataminorversion`.
When `dataschema` is present, metadata versions can still appear in `opcua`
but MUST NOT appear as event attributes.

The [JSON Schema for `opcua`](opcua.schema.json) validates the shape of the
object when present. It does not check the PublisherId's native range or
decoded string, whether the writer fields identify the same DataSetWriter,
or whether the CloudEvent satisfies the combined mapping.

## WoT mapping

For data and event messages that also use the Web of Things (WoT) profile,
the WoT `type` and `subject` rules replace the OPC UA mappings above. The
native `EventId` for an event message MUST remain in the payload. The
Descriptor referenced by `describedby` MUST contain `opcuapublisherid` and
at least one of `opcuadatasetwriterid` and `opcuadatasetwritername` in `opcua`,
alongside the WoT selection. If `opcuadatasetwriterid` is absent, the writer
name MUST be unique across all WriterGroups for that PublisherId.

Two REQUIRED CloudEvents `String` attributes carry native DataSetMessage
header values:

| Attribute | Native value |
| --- | --- |
| `opcuamessagetype` | `MessageType`, such as `ua-keyframe`, `ua-deltaframe`, or `ua-event`. |
| `opcuasequence` | `SequenceNumber` as an unsigned decimal string from `0` to `4294967295`, without leading zeros except for `0`. |

`opcuasequence` replaces the native counter mapping to `sequence`. The
CloudEvents [Sequence extension](sequence.md) is OPTIONAL for this mapping.
If used, `sequence` expresses event order within `source` independently of
the native counter.

For JSON-Minimal data and event messages using this WoT mapping, `traceparent`
and `recordedtime` are each OPTIONAL. When used, the
[Distributed Tracing](distributed-tracing.md) and
[Recorded Time](recordedtime.md) extensions retain their own requirements.
In particular, `tracestate` MUST NOT be present without `traceparent`.

All other OPC UA mapping rules still apply. Evaluate conditions on the native
message type using `opcuamessagetype`, not `type`.

## Examples

### Metadata message

The metadata message helps Cloud applications to understand the semantics and
structure of dataset messages.

```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMetaData/publisher-on-ot-edge
Content Type: application/json; charset=utf-8

------------- User Properties ----------------

specversion: 1.0
type: ua-metadata
time: 2024-03-28T21:56:24Z
id: 1234-1234-1234
source: urn:factory:aggregationserver:opcua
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

The telemetry or data messages contain values of all OPC UA nodes that had
changed in a given period of time (`ua-deltaframe`) or contain values for all
OPC UA nodes that were monitored (`ua-keyframe`).
The complete list of monitored OPC UA nodes as well as the related type
information are defined in the metadata message. The attributes
`opcuametadatamajorversion` and `opcuametadataminorversion` are used to
reference the correct metadata message. The `ua-deltaframe` messages will be
used for hot and/or cold path processing and `ua-keyframe` messages can
additional be used to update last-known-value tables.


```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMessage/publisher-on-ot-edge
Content Type: application/json; charset=utf-8

------------- User Properties ----------------

specversion: 1.0
type: ua-deltaframe
time: 2024-03-28T21:56:42Z
id: 1235-1235-1235
source: urn:factory:aggregationserver:opcua
datacontenttype: application/json; charset=utf-8
subject: energy-consumption-asset
sequence: 7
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

Using CloudEvents and model the OPC UA PubSub header information as CloudEvent
attributes enables integration into various system (independent from used
protocols) and simplifies the payload structure.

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

The event message will contain a single event and the identifier of this event is
added to the `subject` to allow routing it into different systems without parsing
the payload. Events are routed for example in systems like Manufacturing Execution
Systems (MES), Supervisory Control and Data Acquisition systems (SCADA),
Alerting Systems or Operation Technology Operator Terminals (HMI Clients) and
also in hot and/or cold path processing. The attributes
`opcuametadatamajorversion` and `opcuametadataminorversion` are used to
reference the correct metadata message.

```text
------------------ PUBLISH -------------------

Topic Name: opcua/json/DataSetMessage/publisher-on-ot-edge
Content Type: application/json; charset=utf-8

------------- User Properties ----------------

specversion: 1.0
type: ua-event
time: 2024-03-28T21:57:01Z
id: 1236-1237-1238
source: urn:factory:aggregationserver:opcua
datacontenttype: application/json; charset=utf-8
subject: energy-consumption-asset/444321
sequence: 18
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

One major benefit of CloudEvents for OPC UA is that it is possible to support
other encoding and external schema, while keeping the same OPC UA information for
routing.

The example below uses Avro binary encoded payload, with the corresponding schema
referenced by `dataschema`. The `source` will be defined by an customer defined
hierarchical path.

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
sequence: 3141
traceparent: 22222f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00000011
recordedtime: 2024-03-28T23:59:59Z
       .... further attributes ...

------------------ payload -------------------

    ... application data
        (OPC UA PubSub Single DataSet Message as AVRO binary)...

-----------------------------------------------
```

### WoT and OPC UA telemetry message

This binary-mode JSON-Minimal keyframe uses a WoT event type, carries the
native message type and sequence counter as event attributes, and uses
`dataschema` to identify the payload schema. The overall DataSetMessage
status is _Uncertain_ (`0x40000000`). The example omits `traceparent` and
`recordedtime`.

```text
Topic Name: opcua/json/DataSetMessage/pump
Content Type: application/json

User Properties:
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
opcuastatus: 1073741824

Payload:
{"Speed":1500,"Pressure":4.5}
```

The referenced Descriptor supplies the WoT affordance selection and the
OPC UA Publisher and writer identities:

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

### JSON-Minimal action messages

An `ActionRequest` omits `opcuastatus`. The following examples show only the
CloudEvents attribute for the response in JSON notation:

| `ActionResponse.Status` | CloudEvents attribute |
| --- | --- |
| _Good_ (`0x00000000`) | `"opcuastatus": "0"` |
| _BadTimeout_ (`0x800A0000`) | `"opcuastatus": "2148139008"` |

[UA StatusCode]: https://reference.opcfoundation.org/specs/OPC-10000-4/v1.05.07/7.38.1
[UA DataSetMessage]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/7.2.5.4.1
[UA ActionResponse]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/7.2.5.6.3
[UA PublisherId]: https://reference.opcfoundation.org/specs/OPC-10000-14/v1.05.06/6.2.7.1
