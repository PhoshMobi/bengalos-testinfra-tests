PYSCRIPTS=*.py
SCRIPTS=run.sh

lint:
	mypy $(PYSCRIPTS)
	black --check $(PYSCRIPTS)
	flake8 $(PYSCRIPTS)
	shellcheck $(SCRIPTS)

.PHONY: lint
