import json
import re
import shutil
from pathlib import Path

import pytest
import rdflib
from pyshacl import validate

import generate_rdf

REPO = Path(__file__).parent.parent
RDF_DIR = REPO / "cloudevents" / "rdf"


@pytest.fixture(scope="module")
def context():
    return json.loads((RDF_DIR / "context.jsonld").read_text())["@context"]


@pytest.fixture(scope="module")
def shapes():
    return rdflib.Graph().parse(RDF_DIR / "shapes.ttl")


def _to_rdf(event: dict, context: dict) -> rdflib.Graph:
    document = dict(event)
    document["@context"] = context
    return rdflib.Graph().parse(data=json.dumps(document), format="json-ld")


def _conforms(event: dict, context: dict, shapes: rdflib.Graph):
    conforms, _, text = validate(
        _to_rdf(event, context), shacl_graph=shapes, allow_infos=True, allow_warnings=True
    )
    return conforms, text


EVENT = {
    "specversion": "1.0",
    "id": "A234-1234-1234",
    "source": "/mycontext",
    "type": "com.example.someevent",
    "time": "2018-04-05T17:31:00Z",
    "datacontenttype": "application/json",
    "dataschema": "https://example.com/schema",
    "data": {"type": "not a CloudEvents type", "id": 1},
}


def test_committed_files_are_in_sync():
    outputs = generate_rdf.generate(REPO)
    for name, content in outputs.items():
        assert (RDF_DIR / name).read_text(encoding="utf-8") == content, (
            f"cloudevents/rdf/{name} is stale: run `make -f tools/Makefile rdf`"
        )


@pytest.mark.parametrize("name", ["terms.ttl", "shapes.ttl"])
def test_turtle_parses(name):
    assert len(rdflib.Graph().parse(RDF_DIR / name)) > 0


def test_every_attribute_has_a_term_and_a_context_entry(context):
    terms = rdflib.Graph().parse(RDF_DIR / "terms.ttl")
    ce = rdflib.Namespace("https://w3id.org/cloudevents#")
    core, extensions, retired = generate_rdf.collect(REPO)
    for attribute in core + extensions + retired:
        assert attribute.name in context
        assert (ce[attribute.name], ce.attributeName, rdflib.Literal(attribute.name)) in terms


def test_core_and_known_extensions_are_found():
    core, extensions, _ = generate_rdf.collect(REPO)
    assert [a.name for a in core] == [
        "id", "source", "specversion", "type",
        "datacontenttype", "dataschema", "subject", "time",
    ]
    assert {a.name for a in core if a.required} == {"id", "source", "specversion", "type"}
    names = {a.name for a in extensions}
    assert {"dataref", "traceparent", "partitionkey", "sampledrate", "sequence",
            "recordedtime"} <= names


def test_envelope_maps_and_data_stays_opaque(context, shapes):
    graph = _to_rdf(EVENT, context)
    ce = rdflib.Namespace("https://w3id.org/cloudevents#")
    (event,) = set(graph.subjects(ce.id, None))
    assert graph.value(event, ce.dataschema) == rdflib.URIRef("https://example.com/schema")
    data = graph.value(event, ce.data)
    assert data.datatype == rdflib.RDF.JSON
    assert json.loads(str(data)) == EVENT["data"]
    assert _conforms(EVENT, context, shapes)[0]


@pytest.mark.parametrize(
    "change, message",
    [
        ({"id": None}, "id is required"),
        ({"specversion": "0.3"}, "specversion"),
        ({"time": "yesterday"}, "time"),
        ({"sampledrate": 0}, "sampledrate"),
        ({"tracestate": "rojo=00f067aa0ba902b7"}, "traceparent is required"),
        ({"deprecated": False}, "deprecated"),
        ({"severitytext": "INFO"}, "severitynumber is required"),
    ],
)
def test_invalid_events_are_rejected(context, shapes, change, message):
    event = {k: v for k, v in {**EVENT, **change}.items() if v is not None}
    conforms, text = _conforms(event, context, shapes)
    assert not conforms
    assert message in text


def _json_examples():
    """Complete CloudEvents in JSON code blocks of the specification documents."""
    for path in sorted((REPO / "cloudevents").glob("**/*.md")):
        if "languages" in path.parts:
            continue
        text = path.read_text(encoding="utf-8")
        for block in re.findall(r"```json\s*\n(.*?)```", text, re.S | re.I):
            try:
                value = json.loads(block)
            except json.JSONDecodeError:
                continue  # fragments and annotated examples
            events = value if isinstance(value, list) else [value]
            for event in events:
                if "..." in json.dumps(event):
                    continue  # placeholder values, such as "... base64 encoded string ..."
                if isinstance(event, dict) and {"specversion", "id", "source",
                                                "type"} <= event.keys():
                    yield pytest.param(event, id=path.relative_to(REPO).as_posix())


@pytest.mark.parametrize("event", list(_json_examples()))
def test_specification_examples_conform(context, shapes, event):
    conforms, text = _conforms(event, context, shapes)
    assert conforms, text


# The generator has to fail, rather than silently produce something wrong, when the
# specification changes in a way it does not understand.


@pytest.fixture
def repo_copy(tmp_path):
    shutil.copytree(REPO / "cloudevents", tmp_path / "cloudevents")
    return tmp_path


def test_unknown_type_fails(repo_copy):
    path = repo_copy / "cloudevents" / "extensions" / "partitioning.md"
    path.write_text(path.read_text().replace("- Type: `String`", "- Type: `Map`"))
    with pytest.raises(generate_rdf.SpecError, match="Map"):
        generate_rdf.generate(repo_copy)


def test_override_for_removed_attribute_fails(repo_copy):
    (repo_copy / "cloudevents" / "extensions" / "dataref.md").unlink()
    with pytest.raises(generate_rdf.SpecError, match="dataref"):
        generate_rdf.generate(repo_copy)


def test_new_extension_is_picked_up(repo_copy):
    (repo_copy / "cloudevents" / "extensions" / "example.md").write_text(
        "# Example Extension\n\n## Attributes\n\n### exampleflag\n\n"
        "- Type: `Boolean`\n- Description: An example.\n- Constraints\n"
        "  - REQUIRED\n"
    )
    outputs = generate_rdf.generate(repo_copy)
    assert '"exampleflag": "ce:exampleflag"' in outputs["context.jsonld"]
    assert "ce:exampleflag a ce:AttributeProperty" in outputs["terms.ttl"]


def test_check_mode_reports_stale_files(repo_copy, capsys):
    shutil.copytree(RDF_DIR, repo_copy / "cloudevents" / "rdf", dirs_exist_ok=True)
    assert generate_rdf.main(["--check", str(repo_copy)]) == 0
    spec = repo_copy / "cloudevents" / "spec.md"
    spec.write_text(spec.read_text().replace(
        "Identifies the event.", "Identifies the event uniquely."))
    assert generate_rdf.main(["--check", str(repo_copy)]) == 1
    assert "out of sync" in capsys.readouterr().err
