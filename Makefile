PREFIX ?= $(HOME)/.local
CLI := kova-out/release/servakov
SITE ?= demo

.PHONY: all cli build dev serve install skill test browser verify bench playground website pages release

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

browser: pages
	python3 tests/browser.py

verify: test browser release
	python3 tests/release.py

bench: cli
	python3 tests/benchmark.py --compile
	python3 tests/latency.py

playground:
	mkdir -p kova-out/playground/src site/public/playground
	sed 's/^name = .*/name = "playground"/' kova.toml > kova-out/playground/kova.toml
	cp src/document.kova src/layer.kova src/markdown.kova src/markdown_inline.kova src/markdown_collections.kova src/yaml.kova src/yaml_flow.kova tools/playground.kova kova-out/playground/src/
	cd kova-out/playground && kova build --target=browser-wasm --release --out-dir=../../site/public/playground
	sed -i '$${/^$$/d;}' site/public/playground/app.js

website: cli playground
	cp demo/public/preferences.js .agents/skills/servakov/SKILL.md site/public/
	$(CLI) build site --static --strict

pages: website
	$(CLI) build demo --strict
	python3 tools/pages.py

release: playground
	python3 tools/releases.py
