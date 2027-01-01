.PHONY: test ci

test:
	uv run --with pytest --with PyYAML==6.0.2 --with 'pypdf[crypto]==6.21.4' python -m pytest tests gitrelease/tests whip/tests review-fix/tests museum-catalog/scripts/test_museum_catalog.py mpr-integration/tests ste-writing/tests $(PYTEST_ARGS)
	uv run --with pytest --with PyYAML==6.0.2 --with 'pypdf[crypto]==6.21.4' python -m pytest plugins/mprlab/skills/gitrelease/tests plugins/mprlab/skills/whip/tests plugins/mprlab/skills/review-fix/tests plugins/mprlab/skills/museum-catalog/scripts/test_museum_catalog.py plugins/mprlab/skills/mpr-integration/tests plugins/mprlab/skills/ste-writing/tests $(PYTEST_ARGS)

ci: test
