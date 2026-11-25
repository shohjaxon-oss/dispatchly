.PHONY: verify lint typecheck guard test build audit claims

verify: lint typecheck guard test build audit

lint:
	npm run lint

typecheck:
	npm run typecheck

guard:
	npm run guard

claims:
	node tests/claims/run-claims.mjs

test:
	npm test

build:
	npm run build

audit:
	npm audit --omit=dev
