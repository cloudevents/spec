all: test_tools verify verify_rdf

deps:
	@python -m pip install -qq -r tools/requirements.txt

verify:
	@python tools/verify.py .

verify_rdf:
	@python tools/generate_rdf.py --check .

rdf:
	@python tools/generate_rdf.py .

test_tools:
	@pytest -o asyncio_mode=auto -o asyncio_default_fixture_loop_scope=function tools/

docker:
	@docker run -ti -v $(PWD):/tmp/spec -w /tmp/spec python:latest \
	    make -f tools/Makefile deps test_tools verify verify_rdf
