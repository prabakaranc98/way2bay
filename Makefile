# way2bay — one command per job. Python env via uv; site is static (no build step).
PY := .venv/bin/python
PORT ?= 8000

.PHONY: calibration-page calibrate traces trace-health selfcheck task-audit scoreboard exp-status exp-plan exp-run exp-analyze replay figures diagrams disc-personas disc-check disc-run disc-judge disc-analyze disc-traces server setup data fetch build eval eval-v1 eval-v1-1 eval-v2 eval-v2-baseline a05 b01-check test serve smoke lab-bench lab-baselines mcp mcp-check lab-check lab-run lab-analyze lab-export lab-pack lab-summary lab-serve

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
	cd pipeline && ../$(PY) extract_v2.py
	cd pipeline && ../$(PY) build_living.py
	cd pipeline && ../$(PY) build_getaways.py
	cd pipeline && ../$(PY) build_waymo.py
	cd pipeline && ../$(PY) build_hazards.py
	cd pipeline && ../$(PY) build_v3.py
	cd pipeline && ../$(PY) build_parquet.py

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

eval-v2:          ## v2 tasks in a browser (needs `make serve`), agent access, data references
	python3 tests/ux_tasks.py http://127.0.0.1:$(PORT)/ v2 eval/results/ux_v2.json
	$(PY) eval/reference_v2.py eval/results/ux_v2.json

eval-v2-baseline: ## the same tasks on v1 (commit c0b49d8), served from a temporary copy on port 8803
	rm -rf /tmp/way2bay-v1 && mkdir -p /tmp/way2bay-v1 && git archive c0b49d8 site | tar -x -C /tmp/way2bay-v1
	(python3 -m http.server 8803 --directory /tmp/way2bay-v1/site --bind 127.0.0.1 & echo $$! > /tmp/way2bay-v1/pid; sleep 1; \
	 python3 tests/ux_tasks.py http://127.0.0.1:8803/ v1 eval/results/ux_v1.json; kill `cat /tmp/way2bay-v1/pid`)

test:             ## data-correctness tests
	$(PY) -m pytest -q tests/test_data.py tests/test_graph.py tests/test_discover.py

server:           ## the whole stack locally: map + Lab + data + MCP over HTTP (/mcp) + REST (/api/tools) on :8780
	$(PY) server/way2bay_server.py

serve:            ## open http://localhost:$(PORT)
	python3 -m http.server $(PORT) --directory site --bind 127.0.0.1

smoke:            ## headless-browser smoke test (needs Playwright + Chromium; run `make serve` first)
	python3 tests/smoke_browser.py http://127.0.0.1:$(PORT)/ tests/screenshots

# ---- Lab (local only; lab/ is outside site/, so GitHub Pages never publishes it)
lab-bench:        ## regenerate BayGeoBench (fixed seed)
	cd lab && ../$(PY) bench.py

lab-baselines:    ## free baselines: floor, tools oracle, parser routing
	cd lab && ../$(PY) run_baselines.py && ../$(PY) summarize.py

mcp:              ## build the MCP server file the site serves (site/mcp/way2bay_mcp.py) from lab/geo.py + lab/sqltool.py
	$(PY) lab/mcp/build.py

mcp-check:        ## the served file is up to date, and it starts and lists its tools
	$(PY) lab/mcp/build.py --check && $(PY) site/mcp/way2bay_mcp.py --list --data site/data | $(PY) -c "import json,sys; print(len(json.load(sys.stdin)), 'tools')"

lab-check:        ## free checks through the real agent + MCP: oracle must score 148/148, mock 0/148
	$(PY) -W ignore lab/evals/run.py --model oracle --arms bespoke,guided --concurrency 8
	$(PY) -W ignore lab/evals/run.py --model mock --arms closed,bespoke,sql,guided --concurrency 8

lab-run:          ## paid: make lab-run MODEL=qwen/qwen4-35b-a3b ARGS="--per-skill 1" (ledger cap $$2 for everything)
	$(PY) -W ignore lab/evals/run.py --model openrouter:$(MODEL) $(ARGS)

lab-analyze:      ## traces + results -> lab/results/analysis.json and ANALYSIS.md
	$(PY) -W ignore lab/evals/analyze.py

lab-pack:         ## gzip the raw traces for the repo (lab/traces/*.jsonl.gz)
	for f in lab/traces/*.jsonl lab/traces/pilot-2026-12-07/*.jsonl; do gzip -kf -9 $$f; done

lab-export:       ## traces -> lab/traces/items.parquet + steps.parquet (one row per item / per model or tool call)
	$(PY) lab/evals/export.py

lab-summary:      ## fold any model runs (lab/results/*.jsonl) into the Lab page
	cd lab && ../$(PY) summarize.py

lab-serve:        ## http://localhost:8001/lab/
	python3 -m http.server 8001 --directory . --bind 127.0.0.1

a05:              ## A05: SQL over HTTP on the deployed site (DuckDB httpfs)
	.venv/bin/python eval/agent_access.py https://pracha.me/way2bay/site/

b01-check:        ## B01 plumbing, free: mock must pass 0/9, oracle 8/9 (needs `make serve`)
	python3 eval/browser_agent.py --site http://127.0.0.1:$(PORT)/ --label v3 --provider mock --out eval/results/b01_check_mock.json
	python3 eval/browser_agent.py --site http://127.0.0.1:$(PORT)/ --label v3 --provider oracle --out eval/results/b01_check_oracle.json

figures:          ## result figures from the stored runs -> docs/figures/*.svg (no model calls)
	$(PY) lab/evals/figures.py

diagrams:         ## README diagrams from specs -> docs/stack.svg, docs/discovery_study.svg
	python3 docs/diagrams.py

# ---- C08 discovery study (lab/DISCOVERY.md) ----
disc-personas:    ## paid: the persona designer agent writes personas; the compiler builds tasks (ARGS="--personas 8 --max-usd 0.10")
	$(PY) lab/evals/author_discovery.py $(ARGS)

disc-check:       ## free: recompile tasks, test the engine + checker, oracle through the real agent + MCP
	$(PY) lab/evals/author_discovery.py --personas 0 && $(PY) -m pytest -q tests/test_discover.py && \
	$(PY) lab/evals/run.py --model oracle --arms discover-program --bench lab/data/baygeobench_discovery_candidates.json

disc-run:         ## paid: make disc-run MODEL=qwen/qwen4-35b-a3b (five arms, the $$5 ledger cap applies)
	$(PY) lab/evals/run.py --model openrouter:$(MODEL) --arms discover-memory,discover-search,discover-graph,discover-program,discover-loop \
	  --bench lab/data/baygeobench_discovery_candidates.json $(ARGS)

disc-judge:       ## paid: blind LLM judge in both orders: make disc-judge MODEL=qwen/qwen4-35b-a3b
	$(PY) lab/evals/judge_discovery.py --agent-model openrouter:$(MODEL) $(ARGS)

disc-analyze:     ## free: checker measures, unexpectedness, judge, programs -> lab/results/ANALYSIS_DISCOVERY.md; persona profile
	$(PY) lab/evals/analyze_discovery.py && $(PY) lab/evals/profile_personas.py && $(PY) lab/evals/programs_discovery.py && \
	$(PY) lab/evals/examples_discovery.py && $(PY) lab/evals/nav.py

disc-traces:      ## paid: the trace analyst agent reads the traces -> lab/results/TRACE_FINDINGS_DISCOVERY.md
	$(PY) lab/evals/trace_findings.py $(ARGS)

replay:           ## the discovery replay page's data from the traces; the README GIF (needs `make server`, Playwright, Chrome, ffmpeg)
	$(PY) lab/evals/export_replay.py && $(PY) lab/evals/replay_gif.py

exp-status:       ## free: the experiment registry's status matrix -> lab/results/EXPERIMENTS.md
	$(PY) lab/evals/experiment.py status

exp-plan:         ## free: what would run and its estimated cost: make exp-plan IDS="X2 X4"
	$(PY) lab/evals/experiment.py plan $(IDS)

exp-run:          ## paid: run the missing cells of experiments (models in parallel, gates, budget checks): make exp-run IDS="X2 X4"
	$(PY) lab/evals/experiment.py run $(IDS) --go

exp-analyze:      ## free: every family's analysis from the stored runs (discovery, decisions, analytics) and the status matrix
	$(PY) lab/evals/analyze_discovery.py && $(PY) lab/evals/analyze_decide.py && \
	  ( [ -f lab/data/baygeobench_analytics_candidates.json ] && $(PY) lab/evals/analyze_analytics.py || true ) && \
	  $(PY) lab/evals/scoreboard.py && $(PY) lab/evals/format_compare.py && $(PY) lab/evals/trace_health.py && \
	  $(PY) lab/evals/ladder.py && $(PY) lab/evals/capabilities.py && $(PY) lab/evals/experiment.py status

traces:           ## free: export the traces for the local trace explorer -> http://localhost:8001/lab/trace_explorer/ (with `make lab-serve`)
	$(PY) lab/evals/trace_view.py

trace-health:     ## free: are the traces complete; latency, context size, cost spikes -> lab/results/TRACE_HEALTH.md
	$(PY) lab/evals/trace_health.py

selfcheck:        ## free: checkers (own reference passes, others' fail), stored runs, personas, toolsets, ledger -> lab/results/HARNESS_CHECK.md
	$(PY) lab/evals/selfcheck.py

task-audit:       ## free report; paid with ARGS="--max-usd 0.05": task realism, variety and dimension coverage -> lab/results/TASK_AUDIT.md
	$(PY) lab/evals/audit_tasks.py $(if $(ARGS),$(ARGS),--report)

scoreboard:       ## free: every family x setup x model on the shared metrics -> lab/results/SCOREBOARD.md
	$(PY) lab/evals/scoreboard.py

calibration-page: ## free: the blind rating page for the owner (local only) -> lab/calibration/index.html
	$(PY) lab/evals/calibrate.py --page

calibrate:        ## free: every judge against the owner's ratings (lab/data/owner_ratings.json) -> lab/results/CALIBRATION.md
	$(PY) lab/evals/calibrate.py
