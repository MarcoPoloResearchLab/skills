.PHONY: test ci

test:
	uv run --with pytest --with PyYAML==6.0.2 --with 'pypdf[crypto]==6.21.4' python -m pytest tests gitrelease/tests whip/tests review-fix/tests museum-catalog/scripts/test_museum_catalog.py mpr-integration/tests ste-writing/tests $(PYTEST_ARGS)
	uv run --with pytest --with PyYAML==6.0.2 --with 'pypdf[crypto]==6.21.4' python -m pytest plugins/tyemirov/skills/gitrelease/tests plugins/tyemirov/skills/whip/tests plugins/tyemirov/skills/review-fix/tests plugins/tyemirov/skills/museum-catalog/scripts/test_museum_catalog.py plugins/tyemirov/skills/mpr-integration/tests plugins/tyemirov/skills/ste-writing/tests $(PYTEST_ARGS)

ci: test
