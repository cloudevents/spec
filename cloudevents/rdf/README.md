# CloudEvents RDF Vocabulary

This folder contains a non-normative RDF (Linked Data) representation of
CloudEvents. With it, existing CloudEvents can be read as RDF without changing
them, and can be combined with other RDF vocabularies such as PROV-O or
Activity Streams.

Nothing in this folder changes the CloudEvents specification: the
[core specification](../spec.md) and the
[documented extensions](../extensions/README.md) remain the authoritative
definition of every attribute.

## Files

| File | Content |
| :--- | :------ |
| [`context.jsonld`](context.jsonld) | A JSON-LD 1.1 context for the event envelope: the core attributes and the documented extension attributes |
| [`terms.ttl`](terms.ttl) | The RDF vocabulary (prefix `ce:`, see [Namespace](#namespace)) |
| [`shapes.ttl`](shapes.ttl) | SHACL shapes (SHACL Core only) to validate a CloudEvent as RDF |

These three files are generated from the specification by
[`tools/generate_rdf.py`](../../tools/generate_rdf.py). Do not edit them by
hand: see [Keeping the vocabulary in sync](#keeping-the-vocabulary-in-sync).

## Usage

Any JSON-LD 1.1 processor turns an event in the
[JSON event format](../formats/json-format.md) into RDF by applying
`context.jsonld` as an external context: for example with the `expandContext`
option of the processor, or with an HTTP `Link` header with
`rel="http://www.w3.org/ns/json-ld#context"`. The event itself does not need
an `@context` member.

This event:

```json
{
  "specversion": "1.0",
  "type": "com.github.pull_request.opened",
  "source": "https://github.com/cloudevents/spec/pull",
  "id": "A234-1234-1234",
  "time": "2018-04-05T17:31:00Z",
  "datacontenttype": "application/json",
  "data": { "number": 123 }
}
```

becomes:

    @prefix ce: <https://w3id.org/cloudevents#> .
    @prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
    @prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

    [] ce:specversion "1.0" ;
       ce:type "com.github.pull_request.opened" ;
       ce:source "https://github.com/cloudevents/spec/pull"^^xsd:anyURI ;
       ce:id "A234-1234-1234" ;
       ce:time "2018-04-05T17:31:00Z"^^xsd:dateTimeStamp ;
       ce:datacontenttype "application/json" ;
       ce:data "{\"number\":123}"^^rdf:JSON .

Each event becomes a blank node: an event is identified by the combination of
`source` and `id`, so neither attribute is used as its IRI.

## Scope: the envelope, not the data

The context maps the context attributes of an event. The `data` payload is
kept as an opaque literal:

| JSON member | RDF |
| :---------- | :-- |
| `data` | `ce:data`, an `rdf:JSON` literal holding the JSON value (for non-JSON content, the JSON string that carries it) |
| `data_base64` | `ce:data`, an `xsd:base64Binary` literal |

How to interpret the payload depends on `datacontenttype` and `dataschema`,
which a single JSON-LD context cannot take into account. Mapping the payload
to RDF is therefore a separate step, for example with a payload-specific
JSON-LD context or an RML mapping.

## Extension attributes

The extension attributes documented in [`../extensions`](../extensions/README.md)
have a term in the `ce:` namespace, named after the attribute. Other extension
attributes are defined by their producers: this vocabulary does not mint IRIs
for them, and a JSON-LD processor drops them unless a context maps them. To
keep them, apply a second, producer-specific context after `context.jsonld`
that maps them to predicates in the producer's own namespace. The CloudEvents
context is protected, so a producer-specific context can add terms but cannot
redefine the CloudEvents ones.

## Keeping the vocabulary in sync

The generator reads the name, type, description and constraints of every
attribute from [`spec.md`](../spec.md) and from every document in
[`../extensions`](../extensions/README.md), and combines them with the
templates in [`tools/rdf`](../../tools/rdf). The `verify` workflow fails when
the committed files differ from the generator's output.

A pull request that adds, removes or changes an attribute therefore only has to
run:

```sh
make -f tools/Makefile rdf
```

and commit the changed files in this folder. The generator stops with an error,
instead of guessing, when the specification uses an attribute type it does not
know, or when a hand-made RDF choice in `tools/generate_rdf.py` refers to an
attribute that no longer exists. The maintainers listed below fix those cases.

## Namespace

The vocabulary uses the namespace `https://w3id.org/cloudevents#`, with the
preferred prefix `ce:`. The base `https://w3id.org/cloudevents` is a permanent
identifier registered with [w3id.org](https://w3id.org), which redirects to the
files in this folder.

## Maintainers

This folder is maintained by Pieter Colpaert
([@pietercolpaert](https://github.com/pietercolpaert)), together with the
CloudEvents admins, who co-maintain the w3id.org redirect.
