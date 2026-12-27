PYSCRIPTS=*.py

lint:
	mypy $(PYSCRIPTS)
	black --check $(PYSCRIPTS)
	flake8 $(PYSCRIPTS)

.PHONY: lint
