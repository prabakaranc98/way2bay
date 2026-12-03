# way2bay — one command per job. Python env via uv; site is static (no build step).
PY := .venv/bin/python
PORT ?= 8000

.PHONY: setup data fetch build eval eval-v1 eval-v1-1 test serve smoke lab-bench lab-baselines lab-mock lab-summary lab-serve

setup:            ## create the Python environment
	uv venv .venv --python 3.12
	uv pip install --python $(PY) -r requirements.txt

fetch:            ## download every raw source once (cached in data/raw/, ~1 GB incl. the OSM extract)
	cd pipeline && ../$(PY) fetch_sources.py all

build:            ## raw -> interim -> site/data
	cd pipeline && ../$(PY) extract_osm.py
	cd pipeline && ../$(PY) fetch_wiki.py
	cd pipeline && ../$(PY) build_tracts.py
	cd pipeline && ../$(PY) build_transit.py
	cd pipeline && ../$(PY) build_terrain.py
	cd pipeline && ../$(PY) build_sf.py
	cd pipeline && ../$(PY) build_scale.py
	cd pipeline && ../$(PY) build_jobs_rooms.py
	cd pipeline && ../$(PY) build_av.py
	cd pipeline && ../$(PY) build_nature.py
	cd pipeline && ../$(PY) build_site_data.py
	cd pipeline && ../$(PY) build_stories.py

data: fetch build ## full refresh

eval:             ## v0 frozen questions -> eval/results/<date>.json
	$(PY) -c "import yaml, json; [json.dump(yaml.safe_load(open(f'eval/{f}.yaml')), open(f'eval/{f}.json', 'w'), indent=1) for f in ('questions', 'paraphrases', 'questions_v1')]"
	node eval/answers.mjs
	$(PY) eval/reference.py

eval-v1-1:        ## v1.1 Nature questions (creeks, trails, land cover)
	node eval/answers_v1_1.mjs
	$(PY) eval/reference_v1_1.py

eval-v1:          ## v1 frozen questions (V14 needs `make smoke`)
	$(PY) -c "import yaml, json; json.dump(yaml.safe_load(open('eval/questions_v1.yaml')), open('eval/questions_v1.json', 'w'), indent=1)"
	node eval/answers_v1.mjs
	$(PY) eval/reference_v1.py

test:             ## data-correctness tests
	$(PY) -m pytest -q tests/test_data.py

serve:            ## open http://localhost:$(PORT)
	python3 -m http.server $(PORT) --directory site --bind 127.0.0.1

smoke:            ## headless-browser smoke test (needs Playwright + Chromium; run `make serve` first)
	python3 tests/smoke_browser.py http://127.0.0.1:$(PORT)/ tests/screenshots

# ---- Lab (local only; lab/ is outside site/, so GitHub Pages never publishes it)
lab-bench:        ## regenerate BayGeoBench (fixed seed)
	cd lab && ../$(PY) bench.py

lab-baselines:    ## free baselines: floor, tools oracle, parser routing
	cd lab && ../$(PY) run_baselines.py && ../$(PY) summarize.py

lab-mock:         ## free plumbing check: mock provider through all three harnesses
	for h in closed_book bespoke freehand; do $(PY) lab/harness/run.py --provider mock --harness $$h --limit 2; done

lab-summary:      ## fold any model runs (lab/results/*.jsonl) into the Lab page
	cd lab && ../$(PY) summarize.py

lab-serve:        ## http://localhost:8001/lab/
	python3 -m http.server 8001 --directory . --bind 127.0.0.1
