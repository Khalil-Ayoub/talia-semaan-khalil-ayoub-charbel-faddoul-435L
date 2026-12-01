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
	"$(PYTHON)" ../../scripts/service_coverage.py vulnerabilities
package:
	"$(PYB)" --no-venvs package
clean:
	"$(PYB)" --no-venvs clean
