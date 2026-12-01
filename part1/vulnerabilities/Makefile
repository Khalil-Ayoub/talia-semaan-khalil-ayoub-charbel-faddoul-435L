PYTHON ?= python
PYB ?= pyb

.PHONY: install build test coverage clean package
install:
	"$(PYTHON)" -m pip install -r ../../requirements.txt -r ../../requirements-dev.txt
build:
	"$(PYB)" --no-venvs compile_sources
test:
	"$(PYB)" --no-venvs run_unit_tests
coverage:
	"$(PYTHON)" -m pytest ../../tests/part1/test_vulnerabilities.py ../../tests/part1/test_service_errors.py -k vulnerabilities --cov=part1 --cov=common --cov-report=term-missing
package:
	"$(PYB)" --no-venvs package
clean:
	"$(PYB)" --no-venvs clean
