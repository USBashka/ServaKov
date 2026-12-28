PREFIX ?= $(HOME)/.local
CLI := kova-out/release/servakov
SITE ?= demo

.PHONY: all cli build dev serve install skill test browser verify bench

all: build

cli:
	kova build --release

build: cli
	$(CLI) build "$(SITE)" --strict

dev: cli
	$(CLI) dev "$(SITE)"

serve: cli
	$(CLI) serve "$(SITE)"

install: cli
	install -d "$(PREFIX)/bin"
	install -m 755 "$(CLI)" "$(PREFIX)/bin/servakov"

skill:
	install -d "$(SITE)/.agents/skills/servakov"
	test ! -e "$(SITE)/.agents/skills/servakov/SKILL.md"
	install -m 644 .agents/skills/servakov/SKILL.md "$(SITE)/.agents/skills/servakov/SKILL.md"

test: cli
	kova test --release --no-cache
	python3 tests/integration.py

browser: cli
	python3 tests/browser.py

verify: test browser

bench: cli
	python3 tests/benchmark.py --compile
	python3 tests/latency.py
