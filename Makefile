install:
	poetry install

trade:
	poetry run valutatrade

build:
	poetry build

publish:
	poetry publish --dry-run

package-install:
	python3 -m pip install --force-reinstall dist/*.whl

lint:
	poetry run ruff check .

lint-fix:
	poetry run ruff check . --fix

clean:
	rm -rf dist/ build/ *.egg-info/

reinstall: clean
	python3 -m pip uninstall finalproject-bryksin-m25-555 -y || true
	make build
	make package-install