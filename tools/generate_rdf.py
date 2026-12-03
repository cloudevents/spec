#!python
"""Generate the CloudEvents RDF artifacts in cloudevents/rdf/ from the specification.

The context attributes (names, abstract types, descriptions and constraints) are read
from cloudevents/spec.md and cloudevents/extensions/*.md. The terms that do not depend
on the attributes come from the templates in tools/rdf/.

Usage:
    python tools/generate_rdf.py [REPO_ROOT]          # (re)write cloudevents/rdf/
    python tools/generate_rdf.py --check [REPO_ROOT]  # fail if cloudevents/rdf/ is stale

Only the standard library is used, so the generator runs wherever Python runs.
"""

import json
import re
import sys
from argparse import ArgumentParser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

GITHUB_BLOB = "https://github.com/cloudevents/spec/blob/main/"
_TOOLS_DIR = Path(__file__).parent
_TEMPLATES_DIR = _TOOLS_DIR / "rdf"
OUTPUT_DIR = Path("cloudevents") / "rdf"
OUTPUT_FILES = ("context.jsonld", "terms.ttl", "shapes.ttl")


class SpecError(Exception):
    """The specification cannot be mapped to RDF: a maintainer has to look at it."""


# ---------------------------------------------------------------------------
# CloudEvents abstract types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CeType:
    term: str  # ce:{term}
    datatype: str  # RDF datatype of literal values
    value_shape: str  # cesh:{value_shape}
    coercion: Optional[str]  # JSON-LD @type in the context, None for JSON natives


TYPES: Dict[str, CeType] = {
    "Boolean": CeType("Boolean", "xsd:boolean", "BooleanValue", None),
    "Integer": CeType("Integer", "xsd:integer", "IntegerValue", None),
    "String": CeType("String", "xsd:string", "StringValue", None),
    "Binary": CeType("Binary", "xsd:base64Binary", "BinaryValue", "xsd:base64Binary"),
    # URI values are absolute, so they become IRIs without needing a base IRI.
    "URI": CeType("URI", "xsd:anyURI", "URIValue", "@id"),
    # URI-reference values may be relative: keep them as literals by default.
    "URI-reference": CeType(
        "URIReference", "xsd:anyURI", "URIReferenceValue", "xsd:anyURI"
    ),
    "Timestamp": CeType(
        "Timestamp", "xsd:dateTimeStamp", "TimestampValue", "xsd:dateTimeStamp"
    ),
}


# ---------------------------------------------------------------------------
# Choices the specification does not make: how to represent an attribute in RDF.
# Every attribute named here must exist in the specification, so that a rename or
# removal in the specification fails the generator instead of passing silently.
# ---------------------------------------------------------------------------

# URI-reference attributes that are represented as IRIs (relative values are resolved
# against the base IRI of the document) instead of xsd:anyURI literals.
IRI_VALUED = {"dataref"}

# Notes about the RDF representation, appended to the description from the spec.
RDF_NOTES: Dict[str, str] = {
    "id": "The value is NOT a globally unique event IRI by itself.",
    "source": (
        "Preserve the lexical value rather than resolving relative references against"
        " the RDF document base; this is a literal attribute, not an RDF relation to a"
        " ce:SourceContext resource."
    ),
    "type": (
        "This is NOT rdf:type: a CloudEvents type string does not automatically"
        " identify an RDF class."
    ),
    "dataschema": (
        "No equivalence to an RDF class or SHACL shape is implied."
    ),
    "subject": (
        "It is not necessarily a URI and should not be treated as dct:subject or an"
        " RDF resource without an explicit mapping."
    ),
    "time": "See ce:Timestamp for normalising RFC 3339 values.",
    "recordedtime": (
        "Distinct from ce:time, the time of the occurrence, which makes events"
        " bitemporal."
    ),
}

# Extra SHACL property constraints that cannot be derived from the specification text.
EXTRA_PROPERTY_SHAPES: Dict[str, List[str]] = {
    "source": [
        'sh:path ce:source ; sh:severity sh:Info ;\n'
        '        sh:pattern "^[A-Za-z][A-Za-z0-9+.-]*:" ;\n'
        '        sh:message "An absolute URI is recommended for source."@en'
    ],
    "datacontenttype": [
        "sh:path ce:datacontenttype ;\n"
        "        sh:pattern \"^[!#$%&'*+.^_`|~0-9A-Za-z-]+/[!#$%&'*+.^_`|~0-9A-Za-z-]+"
        '(\\\\s*;.*)?$" ;\n'
        '        sh:message "datacontenttype must be an RFC 2046 media type."@en'
    ],
}

# Attributes that were documented in a CloudEvents release and later removed. Their
# terms stay in the vocabulary, marked deprecated, so that existing data keeps working.
RETIRED: Dict[str, dict] = {
    "sequencetype": {
        "type": "String",
        "extension": "Sequence",
        "see_also": "https://github.com/cloudevents/spec/blob/v1.0.2/cloudevents/"
        "extensions/sequence.md#sequencetype",
        "description": (
            "Sequence extension (CloudEvents v1.0.2): semantics of the sequence"
            " attribute. Removed after v1.0.2."
        ),
    },
}


# ---------------------------------------------------------------------------
# Parsing the specification
# ---------------------------------------------------------------------------


@dataclass
class Attribute:
    name: str
    type_name: str
    description: str
    see_also: str
    required: bool
    constraints: List[str]
    raw_description: str = ""  # markdown, for constraints stated in the description
    extension: Optional[str] = None  # title of the extension, None for core
    extension_file: Optional[str] = None
    deprecated: bool = False
    extra: List[str] = field(default_factory=list)

    @property
    def ce_type(self) -> CeType:
        return TYPES[self.type_name]

    @property
    def iri_valued(self) -> bool:
        return self.ce_type.coercion == "@id" or self.name in IRI_VALUED

    @property
    def nonempty(self) -> bool:
        return any("non-empty" in c.lower() for c in self.constraints)


_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_TYPE_LINE = re.compile(r"^- Type:\s*`([^`]+)`")
_MD_LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_NAME = re.compile(r"^[a-z0-9]+$")


def _github_slug(heading: str) -> str:
    slug = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return slug.replace(" ", "-")


def _clean_markdown(text: str) -> str:
    text = _MD_LINK.sub(r"\1", text)
    text = text.replace("`", "")
    text = re.sub(r"(?<!\w)_([^_]+)_(?!\w)", r"\1", text)  # _emphasis_
    return re.sub(r"\s+", " ", text).strip()


def _sections(lines: Sequence[str]):
    """Yield (heading text, body lines) for every markdown heading."""
    heading = None
    body: List[str] = []
    for line in lines:
        match = _HEADING.match(line)
        if match:
            if heading is not None:
                yield heading, body
            heading, body = match.group(2), []
        elif heading is not None:
            body.append(line)
    if heading is not None:
        yield heading, body


def _list_item(body: Sequence[str], label: str) -> List[str]:
    """The lines of the top-level list item '- {label}' (continuation lines included)."""
    start = None
    for i, line in enumerate(body):
        if re.match(rf"^- {label}:?(\s|$)", line):
            start = i
            break
    if start is None:
        return []
    item = [re.sub(rf"^- {label}:?\s*", "", body[start])]
    for line in body[start + 1 :]:
        if line.startswith("- ") or line.startswith("#"):
            break
        if line and not line[0].isspace() and not item[-1].strip():
            break  # unindented text after a blank line ends the list
        item.append(line)
    return item


def _description(body: Sequence[str]) -> str:
    """The first paragraph of the '- Description:' item, as markdown."""
    first_paragraph: List[str] = []
    for line in _list_item(body, "Description"):
        if not line.strip():
            break
        first_paragraph.append(line.strip())
    return " ".join(first_paragraph)


def _constraints(body: Sequence[str]) -> List[str]:
    items: List[str] = []
    for line in _list_item(body, "Constraints"):
        stripped = line.strip()
        if stripped.startswith("- "):
            items.append(stripped[2:])
        elif stripped and items:
            items[-1] += " " + stripped
    return [_clean_markdown(c) for c in items]


def _attribute(
    heading: str, body: Sequence[str], doc: str
) -> Optional[Attribute]:
    type_line = next((m for m in map(_TYPE_LINE.match, body) if m), None)
    if type_line is None:
        return None  # a section that does not define an attribute
    name = heading.split()[0]
    if not _NAME.match(name):
        raise SpecError(f"{doc}: attribute name {name!r} does not match [a-z0-9]+")
    type_name = type_line.group(1)
    if type_name not in TYPES:
        raise SpecError(
            f"{doc}: attribute {name!r} has type {type_name!r}, which is not a"
            f" CloudEvents type known to tools/generate_rdf.py ({', '.join(TYPES)})"
        )
    raw_description = _description(body)
    description = _clean_markdown(raw_description)
    if not description:
        raise SpecError(f"{doc}: attribute {name!r} has no '- Description:'")
    constraints = _constraints(body)
    return Attribute(
        name=name,
        type_name=type_name,
        description=description,
        raw_description=raw_description,
        see_also=f"{GITHUB_BLOB}{doc}#{_github_slug(heading)}",
        required="REQUIRED" in constraints,
        constraints=constraints,
    )


def parse_core(repo: Path) -> List[Attribute]:
    doc = "cloudevents/spec.md"
    lines = (repo / doc).read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index("### REQUIRED Attributes")
        end = lines.index("### Extension Context Attributes")
    except ValueError as e:
        raise SpecError(f"{doc}: cannot find the context attribute sections ({e})")
    attributes = []
    for heading, body in _sections(lines[start:end]):
        attribute = _attribute(heading, body, doc)
        if attribute:
            attributes.append(attribute)
    if not attributes:
        raise SpecError(f"{doc}: no context attributes found")
    return attributes


def _extension_title(lines: Sequence[str], doc: str) -> str:
    for line in lines:
        match = _HEADING.match(line)
        if match and len(match.group(1)) == 1:
            title = re.sub(r"\s+extension$", "", match.group(2), flags=re.IGNORECASE)
            return title
    raise SpecError(f"{doc}: no top-level title")


def parse_extensions(repo: Path) -> List[Attribute]:
    attributes = []
    for path in sorted((repo / "cloudevents" / "extensions").glob("*.md")):
        if path.name == "README.md":
            continue
        doc = path.relative_to(repo).as_posix()
        lines = path.read_text(encoding="utf-8").splitlines()
        title = _extension_title(lines, doc)
        for heading, body in _sections(lines):
            attribute = _attribute(heading, body, doc)
            if attribute:
                attribute.extension = title
                attribute.extension_file = doc
                attributes.append(attribute)
    return attributes


def _retired_attributes(known: Sequence[str]) -> List[Attribute]:
    retired = []
    for name, info in RETIRED.items():
        if name in known:
            raise SpecError(
                f"{name!r} is listed in RETIRED in tools/generate_rdf.py, but the"
                " specification defines it again: remove it from RETIRED"
            )
        retired.append(
            Attribute(
                name=name,
                type_name=info["type"],
                description=info["description"],
                see_also=info["see_also"],
                required=False,
                constraints=[],
                extension=info["extension"],
                deprecated=True,
            )
        )
    return retired


def collect(repo: Path):
    core = parse_core(repo)
    extensions = parse_extensions(repo)
    seen: Dict[str, str] = {}
    for attribute in core + extensions:
        where = attribute.extension_file or "cloudevents/spec.md"
        if attribute.name in seen:
            raise SpecError(
                f"attribute {attribute.name!r} is defined in both {seen[attribute.name]}"
                f" and {where}"
            )
        if attribute.name == "data":
            raise SpecError(f"{where}: 'data' is reserved and cannot be an attribute")
        seen[attribute.name] = where
    for table, label in (
        (IRI_VALUED, "IRI_VALUED"),
        (RDF_NOTES, "RDF_NOTES"),
        (EXTRA_PROPERTY_SHAPES, "EXTRA_PROPERTY_SHAPES"),
    ):
        for name in table:
            if name not in seen:
                raise SpecError(
                    f"{label} in tools/generate_rdf.py names {name!r}, which the"
                    " specification no longer defines: update or remove it"
                )
    for attribute in core + extensions:
        attribute.extra = EXTRA_PROPERTY_SHAPES.get(attribute.name, [])
    return core, extensions, _retired_attributes(list(seen))


# ---------------------------------------------------------------------------
# Writing the artifacts
# ---------------------------------------------------------------------------


def _turtle_string(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _comment(attribute: Attribute) -> str:
    parts = []
    if attribute.extension and not attribute.deprecated:
        parts.append(f"{attribute.extension} extension:")
    parts.append(attribute.description)
    if attribute.iri_valued:
        if attribute.ce_type.coercion == "@id":
            parts.append(
                "Represented as an IRI (named node); as the value is always absolute,"
                " no base IRI is involved."
            )
        else:
            parts.append(
                "Represented as an IRI (named node). A relative reference is resolved"
                " against the base IRI of the document it was read from; without a"
                " base IRI it cannot be represented and is left out."
            )
    if attribute.name in RDF_NOTES:
        parts.append(RDF_NOTES[attribute.name])
    return " ".join(parts)


def _context_entry(attribute: Attribute) -> str:
    coercion = "@id" if attribute.iri_valued else attribute.ce_type.coercion
    key = json.dumps(attribute.name)
    if coercion is None:
        return f"{key}: {json.dumps('ce:' + attribute.name)}"
    return f'{key}: {{ "@id": {json.dumps("ce:" + attribute.name)}, "@type": "{coercion}" }}'


def render_context(core, extensions, retired) -> str:
    groups = [
        [
            '"@version": 1.1',
            '"@protected": true',
            '"ce": "https://w3id.org/cloudevents#"',
            '"xsd": "http://www.w3.org/2001/XMLSchema#"',
        ],
        [_context_entry(a) for a in core],
        [
            '"data": { "@id": "ce:data", "@type": "@json" }',
            '"data_base64": { "@id": "ce:data", "@type": "xsd:base64Binary" }',
        ],
        [_context_entry(a) for a in extensions],
        [_context_entry(a) for a in retired],
    ]
    groups = [g for g in groups if g]
    body = ",\n\n".join(",\n".join("    " + entry for entry in g) for g in groups)
    return '{\n  "@context": {\n' + body + "\n  }\n}\n"


def _term(attribute: Attribute) -> str:
    ce_type = attribute.ce_type
    range_ = "rdfs:Resource" if attribute.iri_valued else ce_type.datatype
    lines = [
        f"ce:{attribute.name} a ce:AttributeProperty ;",
        "    rdfs:isDefinedBy <> ;",
        f'    rdfs:label "{attribute.name}"@en ;',
        "    rdfs:domain ce:CloudEvent ;",
        f"    rdfs:range {range_} ;",
        f'    ce:attributeName "{attribute.name}" ;',
        f"    ce:attributeType ce:{ce_type.term} ;",
    ]
    if attribute.deprecated:
        lines.append("    owl:deprecated true ;")
    lines.append(f"    rdfs:seeAlso <{attribute.see_also}> ;")
    lines.append(f"    rdfs:comment\n      {_turtle_string(_comment(attribute))}@en .")
    return "\n".join(lines)


def render_terms(core, extensions, retired) -> str:
    blocks = ["# Core context attributes (cloudevents/spec.md)"]
    blocks += [_term(a) for a in core]
    current = None
    for attribute in extensions:
        if attribute.extension_file != current:
            current = attribute.extension_file
            blocks.append(f"# {attribute.extension} extension ({current})")
        blocks.append(_term(attribute))
    if retired:
        blocks.append("# Attributes removed from the specification (deprecated)")
        blocks += [_term(a) for a in retired]
    return _fill(_TEMPLATES_DIR / "terms.ttl.in", ATTRIBUTE_TERMS="\n\n".join(blocks))


def _value_constraints(attribute: Attribute) -> List[Tuple[str, Optional[str]]]:
    """SHACL constraints on the values of an attribute, each with its wording for
    sh:message (None when the type already says it)."""
    if attribute.iri_valued:
        return [("sh:nodeKind sh:IRI", None)]
    constraints: List[Tuple[str, Optional[str]]] = []
    if attribute.type_name == "String" and attribute.nonempty:
        constraints.append(("sh:node cesh:NonEmptyStringValue", None))
    else:
        constraints.append((f"sh:node cesh:{attribute.ce_type.value_shape}", None))
        if attribute.nonempty:
            constraints.append(("sh:minLength 1", None))
    text = " ".join(attribute.constraints + [attribute.description])
    if attribute.type_name == "Integer":
        if re.search(r"MUST NOT be negative", text):
            constraints.append(("sh:minInclusive 0", "that is not negative"))
        if re.search(r"MUST be greater than (zero|0)\b", text):
            constraints.append(("sh:minInclusive 1", "greater than zero"))
    for constraint in attribute.constraints:
        fixed = re.fullmatch(r"MUST be (true|false)", constraint)
        if fixed and attribute.type_name == "Boolean":
            value = fixed.group(1)
            constraints.append((f"sh:in ( {value} )", f"with the value {value}"))
    fixed_value = re.search(r"MUST use a value of `([^`]+)`", attribute.raw_description)
    if fixed_value:
        value = _turtle_string(fixed_value.group(1))
        constraints.append((f"sh:in ( {value} )", f"with the value {value}"))
    return constraints


def _message(attribute: Attribute, phrases: Sequence[str]) -> str:
    if attribute.iri_valued:
        kind = "an IRI"
    elif attribute.nonempty:
        kind = f"a non-empty {attribute.type_name}"
    else:
        article = "an" if attribute.type_name[0] in "AEIOU" else "a"
        kind = f"{article} {attribute.type_name}"
    kind = " ".join([kind, *phrases])
    if attribute.required and not attribute.extension:
        return f"{attribute.name} is required, exactly once, as {kind}."
    return f"{attribute.name} occurs at most once and must be {kind}."


def _property_shape(attribute: Attribute) -> List[str]:
    cardinality = "sh:maxCount 1"
    if attribute.required and not attribute.extension:
        cardinality = "sh:minCount 1 ; sh:maxCount 1"
    constraints = _value_constraints(attribute)
    message = _message(attribute, [p for _, p in constraints if p])
    shapes = [
        f"sh:path ce:{attribute.name} ; {cardinality} ;\n        "
        + " ;\n        ".join(c for c, _ in constraints)
        + f" ;\n        sh:message {_turtle_string(message)}@en"
    ]
    return shapes + attribute.extra


def _wrap(items: Sequence[str], indent: str, width: int = 88) -> str:
    lines: List[str] = []
    line = ""
    for item in items:
        candidate = f"{line} {item}" if line else item
        if line and len(indent) + len(candidate) > width:
            lines.append(line)
            line = item
        else:
            line = candidate
    lines.append(line)
    return f"\n{indent}".join(lines)


def render_shapes(core, extensions, retired) -> str:
    attributes = core + extensions + retired
    targets = _wrap(
        [f"ce:{a.name}," for a in attributes] + ["ce:data,", "ce:extensionAttribute"],
        " " * 8,
    )
    properties: List[str] = []
    properties.append("    # Core context attributes")
    for a in core:
        properties += [f"    sh:property [\n        {p} ] ;" for p in _property_shape(a)]
    properties.append(
        "    # Data: data and data_base64 both map to ce:data, so this also forbids"
        " having both\n"
        "    sh:property [\n"
        "        sh:path ce:data ; sh:maxCount 1 ;\n"
        '        sh:message "An event has at most one data value."@en ] ;\n'
        "    sh:property [\n"
        "        sh:path ce:data ;\n"
        "        sh:or ( [ sh:datatype rdf:JSON ] [ sh:datatype xsd:base64Binary ] ) ;\n"
        '        sh:message "data must be an rdf:JSON literal, or an xsd:base64Binary'
        ' literal for binary data."@en ] ;'
    )
    properties.append("    # Documented extension attributes")
    for a in extensions:
        properties += [f"    sh:property [\n        {p} ] ;" for p in _property_shape(a)]
    if retired:
        properties.append("    # Attributes removed from the specification")
        for a in retired:
            properties += [
                f"    sh:property [\n        {p} ] ;" for p in _property_shape(a)
            ]
    cloudevent = (
        "cesh:CloudEventShape a sh:NodeShape ;\n"
        '    rdfs:label "CloudEvent"@en ;\n'
        "    rdfs:comment\n"
        '      "Plain JSON-LD conversions of CloudEvents carry no rdf:type, so every'
        ' subject of a CloudEvents attribute predicate is targeted as well."@en ;\n'
        "    sh:targetClass ce:CloudEvent ;\n"
        f"    sh:targetSubjectsOf\n        {targets} ;\n"
        + "\n".join(properties).rstrip(" ;")
        + " .\n"
        "    # Reified extension attributes are validated by cesh:ExtensionAttributeShape\n"
        "    # through its own targets. They are not nested here with sh:node, because\n"
        "    # sh:node would turn that shape's warnings into violations of the event."
    )

    extension_shapes = []
    by_file: Dict[str, List[Attribute]] = {}
    for a in extensions:
        by_file.setdefault(a.extension_file, []).append(a)
    for doc, members in by_file.items():
        required = [a for a in members if a.required]
        others = [a for a in members if not a.required]
        if not required or (len(required) == 1 and not others):
            continue  # nothing to check beyond the per-attribute shapes
        shape_name = "".join(
            w.capitalize() for w in re.findall(r"[A-Za-z0-9]+", Path(doc).stem)
        )
        lines = [
            f"cesh:{shape_name}ExtensionShape a sh:NodeShape ;",
            f'    rdfs:label "{members[0].extension} extension"@en ;',
            f"    rdfs:seeAlso <{GITHUB_BLOB}{doc}> ;",
            "    sh:targetSubjectsOf\n        "
            + _wrap([f"ce:{a.name}," for a in members], " " * 8).rstrip(",")
            + " ;",
        ]
        for a in required:
            lines.append(
                f"    sh:property [\n        sh:path ce:{a.name} ; sh:minCount 1 ;\n"
                f"        sh:message {_turtle_string(a.name + ' is required when the ' + a.extension + ' extension is used.')}@en ] ;"
            )
        lines[-1] = lines[-1].rstrip(" ;") + " ."
        extension_shapes.append("\n".join(lines))

    return _fill(
        _TEMPLATES_DIR / "shapes.ttl.in",
        CLOUDEVENT_SHAPE=cloudevent,
        EXTENSION_SHAPES="\n\n".join(extension_shapes),
        CORE_NAMES=" ".join(_turtle_string(a.name) for a in core),
        EXTENSION_NAMES=" ".join(_turtle_string(a.name) for a in extensions + retired),
    )


def _fill(template: Path, **values: str) -> str:
    text = template.read_text(encoding="utf-8")
    for key, value in values.items():
        placeholder = "{{" + key + "}}"
        if placeholder not in text:
            raise SpecError(f"{template}: placeholder {placeholder} is missing")
        text = text.replace(placeholder, value)
    leftover = re.search(r"\{\{[A-Z_]+\}\}", text)
    if leftover:
        raise SpecError(f"{template}: placeholder {leftover.group(0)} is not filled")
    return text


def _check_links(repo: Path, texts: Sequence[str]) -> None:
    """Links into this repository (main branch) must point at files that exist."""
    for text in texts:
        for match in re.finditer(re.escape(GITHUB_BLOB) + r"([^#>\s]+)", text):
            if not (repo / match.group(1)).exists():
                raise SpecError(f"link to a file that does not exist: {match.group(0)}")


def generate(repo: Path) -> Dict[str, str]:
    core, extensions, retired = collect(repo)
    outputs = {
        "context.jsonld": render_context(core, extensions, retired),
        "terms.ttl": render_terms(core, extensions, retired),
        "shapes.ttl": render_shapes(core, extensions, retired),
    }
    _check_links(repo, list(outputs.values()))
    return outputs


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("repo", nargs="?", default=".", type=Path)
    parser.add_argument(
        "--check",
        action="store_true",
        help="do not write; fail if the committed files differ from the output",
    )
    args = parser.parse_args(argv)
    try:
        outputs = generate(args.repo)
    except SpecError as e:
        print(f"RDF generation failed: {e}", file=sys.stderr)
        return 1
    out_dir = args.repo / OUTPUT_DIR
    stale = []
    for name, content in outputs.items():
        path = out_dir / name
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        if args.check:
            stale.append(path.as_posix())
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
            print(f"wrote {path.as_posix()}")
    if stale:
        print(
            "These files are out of sync with the specification: "
            + ", ".join(stale)
            + "\nRun `make -f tools/Makefile rdf` and commit the result.",
            file=sys.stderr,
        )
        return 1
    if args.check:
        print("RDF artifacts are in sync with the specification")
    return 0


if __name__ == "__main__":
    sys.exit(main())
