# Descriptor Reference

Events can stay small when they link to additional information instead of
carrying it in every message. The Descriptor Reference extension adds
`describedby`, a single URL for information beyond what the event carries.
An HTTP `GET` at that URL returns a JSON document called a Descriptor.

For example, a maintenance event can set `describedby` to
`https://maintenance.example/pump7/versions/1`. The returned Descriptor links
to the inspection service's [xRegistry Endpoint Group][Endpoint Group]:

```json
{
  "entries": {
    "inspection": {
      "class": "endpoint",
      "url": "https://maintenance.example/endpoints/inspection"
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
used. For example, an attribute being marked as "REQUIRED" does not mean
it needs to be in all CloudEvents, rather it needs to be included only when
this extension is being used.

In pseudo-JSON examples, `?` marks an OPTIONAL member and `...` stands for
additional members. Whitespace is for readability.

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

The hosting implementation is a publisher choice. A static HTTP server or an
[xRegistry](https://xregistry.io) server can serve the document.

## Descriptor document

A Descriptor document MUST be a JSON object with the following structure.

```text
{
  "bundleurl": "<bundle URL>", ?
  "entries": {
    "<entry name>": {
      "class": "<entry class>",
      "url": "<linked document URL>", ?
      ...
    }
  },
  ...
}
```

Extensions MAY add members to the top-level JSON object and to individual
entries. Consumers SHOULD ignore extension members they do not recognize
unless the applicable profile or deployment requires them to reject such
members.

For a published Descriptor version, the Publisher MUST keep its entries,
inline fields, and linked representations stable for the intended use and
replay. Publish a new version when those inputs change.

### `bundleurl`

OPTIONAL. An absolute, fragment-free HTTP(S) URL for retrieving a
[bundle](#bundled-document) of this Descriptor document. An unbundled
Descriptor document MAY include `bundleurl` only when the server supports
direct bundle retrieval. A bundle MAY also include `bundleurl`, which MUST
then identify the bundle's own retrieval URL.

### `entries`

REQUIRED. A map with zero or more members. Each key is an entry name and
its value is an [entry](#entry).

Entry names are one to 63 lowercase ASCII letters, digits, colons, hyphens,
underscores, or dots, starting with a letter or digit.

#### Entry

An entry is a JSON object with the following members. Its class can define
additional members.

##### `class`

REQUIRED. A string of 1 to 63 characters, inclusive. It identifies the kind
of information the entry supplies and determines whether the entry links to
a document or carries its information inline. Unless the class definition
says otherwise, the same class MAY appear under multiple entry names.

##### `url`

OPTIONAL. When present, it MUST be an absolute, fragment-free HTTP(S) URL.
Entries that link to a document MUST include it. Entries that supply only
inline fields MUST omit it.

### Bundled document

A Consumer MAY retrieve an advertised bundle by sending HTTP `GET` to the
supplied `bundleurl`. A successful response at that URL MUST use
`Content-Type: application/json` and contain a bundle of the exact Descriptor
version that advertised that `bundleurl`, even if the original Descriptor URL
later serves a different version.

A bundle is an expanded view of a Descriptor. Each entry with a `url`
MUST include a `document` member containing the linked document. This
lets the Consumer retrieve the directly linked documents in one response.
The `document` member MUST appear only in bundled entries that have a `url`.
The server MUST NOT automatically follow links from profile fields or from the
linked documents.

The server MUST verify authorization and obtain the complete document for
every linked entry before returning a successful bundle. If it cannot do so,
it MUST report failure rather than return a partial bundle. If a request to
`bundleurl` fails, the Consumer MAY use the original Descriptor to retrieve
only the entries it needs. This does not select another Descriptor.

#### `document`

The `document` object contains `contenttype` and exactly one of `content`
and `contentbase64`. It has the following structure:

```text
{
  "contenttype": "<media type>",
  "content": <JSON value>, ?
  "contentbase64": "<base64-encoded bytes>", ?
  "baseurl": "<final retrieval URL>" ?
}
```

##### `contenttype`

REQUIRED. The media type of the linked document. Use
`application/octet-stream` if the retrieved document has no media type.

##### `content`

The linked document as a JSON value.

##### `contentbase64`

The linked document as base64-encoded bytes. Non-JSON representations use
this member. The server MUST decode HTTP content codings before embedding
bytes.

##### `baseurl`

REQUIRED when an allowed redirect changes the linked document's retrieval URL.
`baseurl` MUST be the final retrieval URL. The entry's `url` stays unchanged.
Consumers resolve relative links inside the embedded document against `baseurl`
when present, or the entry's `url` otherwise. This preserves the resolution
base the document would have after a direct fetch.

### JSON Schema

The [Descriptor JSON Schema](descriptor.schema.json) is available for
validation. Under `$defs`, use `metadata` for a Descriptor without embedded
documents and `bundle` for a bundle. Schema validation does not replace URL
or entry-specific checks.

## Descriptor entry classes

A class definition specifies the representation that HTTP `GET` on an
entry's `url` returns, or the fields the entry supplies inline. A profile
can also specify how to select entries for a particular use or require
a URL that identifies a fixed Descriptor version. Each profile defines
the inputs it needs and how to handle unavailable or invalid inputs.

The following `class` values are well-known class names:

- `endpoint`: [Endpoint Descriptor profile](#endpoint)
- `identifiers`: [Identifiers Descriptor profile](#identifiers)
- `opcuawriter`: [OPC UA Descriptor profile](opcua.md#descriptor-entry)
- `schema`: [Schema Descriptor profile](#schema)
- `thingdescription`: [Web of Things profile](wot.md)
- `thingmodel`: [Web of Things profile](wot.md)
- `usdasset`: [OpenUSD profile](openusd.md#asset-selection)

When a profile needs one entry and its rules leave several candidates, the
Consumer MUST report ambiguity rather than select by map order.

### Schema

A `schema` entry's `url` MUST identify a schema document for the event's
`data`.

### Endpoint

An `endpoint` entry's `url` MUST identify the metadata of an xRegistry
[Endpoint Group][Endpoint Group].

### Identifiers

An `identifiers` entry carries aliases for the described entity inline.
A Descriptor MUST NOT contain more than one entry of this class, regardless
of entry name. Consumers MUST check this limit when validating a Descriptor;
the JSON Schema checks each entry independently.

The entry MUST omit `url` and `document` and contain an `identifiers` member:
a non-empty array of objects, each with exactly two string members:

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

### Bundled endpoint

The client retrieves the Descriptor metadata:

```http
GET /descriptors/inspection-endpoint/versions/1 HTTP/1.1
Host: static.example
```

The response advertises a bundle:

```http
HTTP/1.1 200 OK
Content-Type: application/json
Connection: close
```

```json
{
  "bundleurl": "https://static.example/bundles/inspection-endpoint/1",
  "entries": {
    "inspection": {
      "class": "endpoint",
      "url": "https://registry.example/endpoints/inspection"
    }
  }
}
```

The client retrieves the bundle directly from `bundleurl`:

```http
GET /bundles/inspection-endpoint/1 HTTP/1.1
Host: static.example
```

The response includes the endpoint metadata in the `inspection` entry:

```http
HTTP/1.1 200 OK
Content-Type: application/json
Connection: close
```

```json
{
  "bundleurl": "https://static.example/bundles/inspection-endpoint/1",
  "entries": {
    "inspection": {
      "class": "endpoint",
      "url": "https://registry.example/endpoints/inspection",
      "document": {
        "contenttype": "application/json",
        "content": {
          "endpointid": "inspection",
          "self": "https://registry.example/endpoints/inspection",
          "xid": "/endpoints/inspection",
          "epoch": 1,
          "createdat": "2026-10-29T12:00:00Z",
          "modifiedat": "2026-10-29T12:00:00Z",
          "usage": ["producer"],
          "protocol": "HTTP",
          "protocoloptions": {
            "endpoints": [
              { "uri": "https://maintenance.example/inspection-requests" }
            ]
          }
        }
      }
    }
  }
}
```

### Maintenance decision

A maintenance service reports a decision about Pump 7. The event's
`describedby` URL identifies the Descriptor for interpreting that decision.

```json
{
  "specversion": "1.0",
  "id": "decision-47",
  "source": "urn:example:actor:planner7",
  "subject": "pump7",
  "type": "com.example.maintenance.decision.v1",
  "describedby": "https://registry.example/descriptorgroups/streams/descriptors/pump7-maintenance/versions/1",
  "datacontenttype": "application/json",
  "data": {
    "inspectionNeeded": true
  }
}
```

The `pump7` entry identifies the pump's Thing Description. The `inspection`
entry links to the inspection service's xRegistry Endpoint Group.

```json
{
  "entries": {
    "pump7": {
      "class": "thingdescription",
      "url": "https://registry.example/thingdescriptiongroups/factory/thingdescriptions/pump7/versions/3.0.0"
    },
    "inspection": {
      "class": "endpoint",
      "url": "https://registry.example/endpoints/inspection"
    }
  }
}
```

### Asset identifiers

The Descriptor for Pump 7 links to its Thing Description and OpenUSD asset.
The `aliases` entry gives the pump's serial number and site asset tag. The
serial number retains its leading zeros.

```json
{
  "entries": {
    "aliases": {
      "class": "identifiers",
      "identifiers": [
        { "scheme": "https://manufacturer.example/id/serial", "value": "000147" },
        { "scheme": "https://site.example/id/asset-tag", "value": "Pump-7" }
      ]
    },
    "geometry": {
      "class": "usdasset",
      "url": "https://assets.example/usdassetgroups/line1/usdassets/pump7/versions/2",
      "primpath": "/Pump7"
    },
    "pump7": {
      "class": "thingdescription",
      "url": "https://registry.example/thingdescriptiongroups/factory/thingdescriptions/pump7/versions/3.0.0"
    }
  }
}
```

## Security Considerations

Consumers and bundle endpoints MUST apply authorization, URL, redirect and
content-trust policies before retrieving or using Descriptors or their
representations. An event-provided URL MUST NOT authorize arbitrary network
access or credential forwarding. Implementations SHOULD bound response sizes,
decompression, retrieval time, redirects and dependency processing.

Read access to a Descriptor does not grant access to its targets.
A bundle does not bypass trust checks.
Versions do not authenticate content or prove unchanged bytes.

TD security declarations and references to actions are not authenticated
principals, execution grants or current readiness. Device admission and
operation outcomes remain governed by their own protocols and trusted
authorities.

### Caching

Consumers can reuse responses under HTTP caching rules. When choosing a cached
response, account for the requested URL, the representation, and the
authorization context. A cache MUST NOT share a representation across
authorization contexts unless the applicable access policy permits it.

Bundle freshness MUST NOT outlast the Descriptor or any included document.
If the server cannot establish a combined policy, it MUST send
`Cache-Control: no-store`. An `ETag` for a bundle validates the whole
representation, not just its Descriptor metadata.

[Endpoint Group]: https://github.com/xregistry/spec/blob/main/endpoint/spec.md
[Absolute URI]: https://www.rfc-editor.org/rfc/rfc3986#section-4.3
