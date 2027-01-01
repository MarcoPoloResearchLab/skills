.PHONY: test test-verifier test-browser verify-fixture ci

test-verifier:
	uv run --with pytest --with PyYAML==6.0.3 python -m pytest -q tests/test_tauth_fixture.py

test-browser:
	npm test

test: test-verifier test-browser

verify-fixture:
	MPR_INTEGRATION_WORKDIR="$(CURDIR)/assets/fixtures/tauth-site" MPR_INTEGRATION_PROFILE_FILE="$(CURDIR)/assets/profiles/example.toml" uv run --script scripts/verify/tauth.py

ci: test verify-fixture
