# ai_companies.csv: research log

Built 2026-12-03. Output: `data/curated/ai_companies.csv`. This log covers what was fetched, how rows were decided, and what is doubtful.

## Result

- Rows: **150** (146 private, subsidiary or acquired companies plus 4 public companies). Excluded candidates: 22.
- `verified=yes`: **88**. A row is verified only when both a Bay Area office city and a stated total funding figure come from pages fetched in this session, and the city does not rest on weak sources (job boards, social posts, directories).
- Stated total funding: 93 rows. The other 57 have a blank total because no preferred source states a cumulative figure. Blank totals sort last, so the ranking is a ranking of **stated** totals: xAI, Scale AI, Waymo, Figure, Cerebras, Groq, Tenstorrent, Etched and Luma AI sit at the bottom despite large rounds.
- Street addresses: 23. Street-level coordinates: **19** (15 private companies and 4 public companies). Four street addresses are not geocoded (Cerebras, Writer, Applied Intuition: no house-level match; Waymo: on purpose, see decisions).
- Categories: ai_app 69, ai_infra 49, neo_lab 26, frontier_lab 6.
- Stage: growth 39, series_b 27, series_a 25, unknown 22, series_c_plus 19, seed 10, public 5, acquired 3.
- ai_segment: frontier_models 19, chips_hardware 19, agents_automation 17, consumer_creative 16, ai_infra_compute 13, robotics_embodied 12, vertical_health_bio 12, data_tooling 11, devtools_coding 10, search_knowledge 6, vertical_other 5, vertical_finance_legal 5, safety_eval 5.

## Firecrawl spend

- **246 Firecrawl calls in total**: 9 by the coordinator (6 searches, 3 scrapes) and 237 by four research workers (w1 60, w2 60, w3 59, w4 58). The worker counts are from their transcripts; w3 self-reported 58 but its transcript has 59 distinct calls. 223 were `firecrawl_search` and 23 were `firecrawl_scrape`.
- The original cap was about 300. The owner later cut the cap to 120. That message reached the coordinator only after all 246 calls had been made, so the run is over the revised cap. **No Firecrawl call was made after the message arrived.**
- No call used people_company_search, people_company_enrich, alexandria_library_read or firecrawl_agent. However, 18 searches that named a single company (17 by workers, 1 by the coordinator) came back with an automatic data-provider "answer" block from thecompaniesapi, blitzapi or benzinga. The blocks were not requested. Each one found a record, which the tool documentation says is billed (about 1 credit each). None of their fields was used in the CSV.
- One worker query included a founder's name, against the "company names only" rule (w1, call 14).
- Photon (photon.komoot.io): 4 requests, 1 per second or slower, generic User-Agent. Local OSM extract: one osmium pass over nodes and ways.

## Seed lists (all fetched in this session)

| list_source value | URL | what it gave |
|-|-|-|
| Forbes AI 50 2026 | https://www.forbes.com/lists/ai50/ | 50 companies with HQ city and rounded total funding, published 2026-04-16 (scrape) |
| Forbes AI 50 Brink 2026 | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ | 20 early-stage companies with HQ and total raised. Totals marked as PitchBook estimates (Flapping Airplanes, OpenRouter, Rox) were **not used** (scrape) |
| TechCrunch $100M+ 2025 | https://techcrunch.com/2026/01/19/here-are-the-49-us-ai-startups-that-have-raised-100m-or-more-in-2025/ | 55 US mega-rounds of 2025: round, amount, date, lead investors, link to the announcement (scrape) |
| TechCrunch $100M+ 2026 | https://techcrunch.com/2026/02/17/here-are-the-17-us-based-ai-companies-that-have-raised-100m-or-more-in-2026/ | 17 mega-rounds from Jan to Feb 2026; the article was not updated after February (search excerpt) |
| CB Insights AI 100 2026 | https://www.cbinsights.com/research/report/artificial-intelligence-top-startups-2026/ | Names only, released 2026-05-05 (search excerpt). No CB Insights data figures were used |
| TechCrunch funding tag | https://techcrunch.com/tag/funding/ | Headline for Instinct (2026-08-26) |
| way2bay ecosystem.csv / places.csv | local project files | Names only (Scale AI, Character.AI, Figure, Anyscale). Their addresses were re-fetched, not copied |
| editorial addition | none | Names added by the coordinator to cover frontier labs, chips and compute that the lists miss. Every figure on these rows was still sourced in this session |

Not used: the Forbes 2025 list (only a Dealroom copy was found) and CNBC Disruptor 50 2026 (list URL not found). Both searches were spent.

## Method

1. The coordinator fetched the seed lists and wrote 168 candidates into four slices: frontier and neo-labs, AI infrastructure, AI applications, and health, robotics and media applications.
2. Four workers each searched their slice under a written brief. The brief required a fetched source URL and a verbatim quote of 200 characters or less for every city, address, total and round. It banned memory, banned summing rounds into a total, and banned licensed data figures (PitchBook, Crunchbase or CB Insights data, and aggregators such as multiples.vc, Sacra, Caplight, Tracxn and Dealroom data). It also treated private mailboxes as non-offices.
3. **Quote audit.** Every quote was checked against the text Firecrawl returned to that worker, taken from its transcript, plus the coordinator's list fetches. Of 415 quotes, 375 matched exactly after normalising whitespace, zero-width characters and markdown. The other 40 were ellipsis-joined fragments, quotes of the coordinator's list rows, or text with different formatting. 25 of them matched on a fuzzy check, and the 15 weakest were checked one by one: each one's fragments, or the reformatted text, are present in the source, for example the unconv.ai careers listing for Unconventional AI and Replit's "$9 billion, a 3x increase". No quote was found to be invented.
4. **Investor check.** Investor names were checked against the cited round source. OpenAI, Physical Intelligence, Anyscale, Rivos and Applied Compute had investors that could not be tied to the cited source, so their investors were cleared. Serval was cut to the one investor that matched. Anthropic, Magic and Chai Discovery name their investor source in notes.
5. **Geocoding.** Coordinates come only for street addresses that a fetched page gave. One osmium pass over the local extract `data/raw/osm/norcal-latest.osm.pbf` matched house number and street, and the result was checked by city. Photon was used for the four addresses with no house-level element. Photon found Notion's 685 Market St only as a shop node at the same address. It found only the street for Cerebras (1237 E Arques Ave), Writer (111 Maiden Ln, SF) and Applied Intuition (145 E Dana St), so those rows have no coordinates. Way coordinates are the mean of the way's node locations. All coordinates fall inside lon -123.2..-121.2 and lat 36.9..38.6.

## Coordinator decisions

- **Inclusion.** A row is kept when a fetched page shows an office (HQ or other) in one of the nine counties. Companies headquartered elsewhere are kept when a fetched page shows a Bay office; the HQ is named in notes. Those are Reflection AI, Cohere, Runway, Mistral, Black Forest Labs, ElevenLabs, Crusoe, Skild AI, Cyera, Decart and Tenstorrent.
- **Acquired companies stay in with `stage=acquired`**: xAI (SpaceX, Reuters 2026-02-03), Cursor (sold to SpaceX per TechCrunch 2026-09-08) and Rivos (Meta). Modular (Qualcomm) and Celestial AI (Marvell) were excluded because no Bay office of their own was sourced. Pending deals are noted on the row and keep their round stage: Applied Compute (Palo Alto Networks, WSJ), Cresta (Salesforce, signed 2026-11-02), Anyscale (Nscale, per anyscale.com).
- **Character.AI** is kept but flagged: it filed for Chapter 11 on 2026-10-13 to sell most of its assets (CNBC, Reuters). Its total is blank because only data-provider figures were seen.
- **Cerebras** has been public since 2026-05-14 (CNBC), so `stage=public`. Its pre-IPO total is blank.
- **Google DeepMind**: Alphabet subsidiary, funding blank, `stage=unknown`. **Waymo**: Alphabet subsidiary; its last round is the $16B external round (2026-02-02) and its external total is blank. The street address on waymo.com/terms (1600 Amphitheatre Pkwy) is the Googleplex, so it is kept as text but **not geocoded**, because a pin there would not mark a Waymo office.
- **Mailboxes and mail-drops are not offices.** Anthropic (548 Market St PMB), Perplexity and Decagon (mailbox-style suites at 2261 Market St) are city-level. Sierra's terms give "150 Sutter St. #690"; the local OSM extract shows a USPS post office at 150 Sutter St, so the address is treated as a mail-drop and dropped.
- **Public companies** (owner request): NVIDIA, AMD, Super Micro Computer and SoundHound AI. Their office and address come from named OSM elements in the local extract (OSM URL in `address_source_url`), not from a fetched page, because no Firecrawl calls were left. Their listed status was not re-sourced in this session. Funding is blank and `verified=no`. C3.ai was left out because the extract has no element for it. AMD and Super Micro are judgement calls on "AI-centric".
- **Forbes totals** are rounded and dated 2026-04-16. Where a later round exists and no source states a new total, the Forbes total is kept, the later round goes in `last_round_*`, and the notes say "predates". This applies to OpenAI, Anthropic, Databricks, Cognition, Harvey, Sierra, Fireworks, Baseten, Mercor, Fal, SambaNova and Crusoe. Rounds were never summed.
- **"More than X"** figures are recorded as X with a note: Goodfire, Genspark, Factory, Nuro, Xaira, Chai, Bedrock, Deepgram, EnCharge, Assort Health, Lambda and others. Undated company pages use the fetch date as `total_funding_as_of`, with a note: Lambda, Black Forest Labs, Magic.
- **Weak city sources** keep the row but force `verified=no`: Luma AI, Inferact, Sesame, Arena, Mistral, Snorkel AI, Nexthop AI, Browser Use, You.com, Cresta, Salient, Netic, Reevo, Eudia, Pika, The Bot Company, Creatify AI and Generalist AI.
- **Notes were scrubbed.** Any sentence carrying a figure from a licensed or aggregator data source was removed from both the CSV and this log, and replaced with "Data-provider figures seen were not used".

## stage and ai_segment

- `stage` comes from the label of the last disclosed round: Seed = seed, Series A = series_a, Series B = series_b, Series C = series_c_plus, and Series D or later = growth. A large strategic or growth round is also growth (Databricks, Scale AI/Meta, Poolside/Nvidia, Applied Compute, Invisible).
  - Overrides: OpenAI, Harvey and Cognition are growth because their later rounds follow a Series E or similar. Waymo is growth because CNBC calls its prior round a Series C.
  - Unlabeled rounds stay unknown, for example SSI, World Labs, Cohere, Genspark's extension and Generalist.
  - Brink-only rows take the Brink stage.
  - Groq is series_a because the post-Nvidia-deal entity, Groq LLC, labels its round a Series A.
- `ai_segment` is a coordinator judgement from the description in the page named below: Forbes' "What It Does" column, Brink's "The Pitch", or the company's own release text in the cited round source. For the public companies no company page was fetched, so it is a judgement from the OSM element and general description.

| id | ai_segment | basis |
|-|-|-|
| openai | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| anthropic | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| databricks | data_tooling | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| cursor | devtools_coding | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| mistral-ai | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| safe-superintelligence | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| crusoe | ai_infra_compute | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| nuro | robotics_embodied | https://www.nuro.ai/blog/nuro-closes-203-million-series-e-financing-to-advance-its-ai-first-self-driving-technology-and-commercial-partnerships |
| reflection-ai | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| skild-ai | robotics_embodied | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| thinking-machines-lab | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| cyera | vertical_other | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| perplexity | search_knowledge | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| cohere | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| lambda | ai_infra_compute | https://lambda.ai/blog/lambda-raises-over-1.5b-from-twg-global-usit-to-build-superintelligence-cloud-infrastructure |
| sambanova | chips_hardware | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| together-ai | ai_infra_compute | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| cognition | devtools_coding | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| harvey | vertical_finance_legal | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| physical-intelligence | robotics_embodied | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| world-labs | frontier_models | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| xaira-therapeutics | vertical_health_bio | https://www.businesswire.com/news/home/20240423707240/en/Xaira-Therapeutics-Launches-to-Deliver-Transformative-Medicines-by-Advancing-and-Harnessing-AI-for-Drug-Discovery-and-Development |
| replit | devtools_coding | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| ayar-labs | chips_hardware | https://ayarlabs.com/news/ayar-labs-expands-2026-funding-to-650-million/ |
| uniphore | agents_automation | https://www.uniphore.com/press-releases/nvidia-amd-snowflake-databricks-invest-in-uniphores-series-f/ |
| runway | consumer_creative | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| applied-intuition | robotics_embodied | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| lightmatter | chips_hardware | https://www.reuters.com/technology/photonic-startup-lightmatter-raises-400-million-amid-ai-datacenter-boom-eyes-ipo-2024-10-16/ |
| abridge | vertical_health_bio | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| elevenlabs | consumer_creative | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| glean | search_knowledge | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| magic | devtools_coding | https://magic.dev/ |
| insitro | vertical_health_bio | https://www.ft.com/content/9a63dbe9-a79a-4cc4-bd34-5b492e2d5305 |
| genspark | agents_automation | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| sierra | agents_automation | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| chai-discovery | vertical_health_bio | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| baseten | ai_infra_compute | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| humans-and | frontier_models | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| upscale-ai | chips_hardware | https://finance.yahoo.com/technology/ai/articles/upscale-ai-adds-190-million-123000912.html |
| mercor | data_tooling | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| decagon | agents_automation | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| black-forest-labs | consumer_creative | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| d-matrix | chips_hardware | https://www.d-matrix.ai/announcements/d-matrix-raises-275-million-to-power-the-age-of-ai-inference/ |
| hippocratic-ai | vertical_health_bio | https://www.reuters.com/business/hippocratic-ai-valued-35-billion-latest-financing-round-2025-11-03/ |
| factory | devtools_coding | https://www.businesswire.com/news/home/20260915284689/en/Factory-Raises-%24200-Million-at-a-%245-Billion-Valuation-to-Scale-Self-Improving-Software-Development-in-the-Enterprise |
| evenup | vertical_finance_legal | https://www.evenuplaw.com/blog/evenup-2b-valuation/ |
| wispr-flow | consumer_creative | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| bedrock-robotics | robotics_embodied | https://www.prnewswire.com/news-releases/bedrock-robotics-raises-270-million-in-series-b-funding-to-accelerate-the-future-of-autonomous-construction-302679014.html |
| ricursive-intelligence | chips_hardware | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| fal | ai_infra_compute | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| notion | search_knowledge | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| fireworks-ai | ai_infra_compute | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| periodic-labs | vertical_other | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| dexterity | robotics_embodied | https://www.bloomberg.com/news/articles/2025-03-11/ai-robotics-startup-dexterity-lands-1-65-billion-valuation |
| genesis-therapeutics | vertical_health_bio | https://www.biopharmadive.com/news/genesis-series-b-ai-drug-discovery/691348/ |
| cresta | agents_automation | https://cresta.com/es/blog/cresta-raises-125m-to-create-the-unified-platform-for-human-and-virtual-agents |
| axiom | frontier_models | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| augment-code | devtools_coding | https://www.augmentcode.com/blog/augment-inc-raises-227-million |
| parallel-web-systems | search_knowledge | https://www.wsj.com/cio-journal/ex-twitter-ceos-ai-startup-raises-funds-at-2-billion-valuation-63c927fc |
| turing | data_tooling | https://techcrunch.com/2025/03/06/turing-a-key-coding-provider-for-openai-and-other-llm-producers-raises-111m-at-a-2-2b-valuation/ |
| assort-health | vertical_health_bio | https://www.prnewswire.com/news-releases/assort-health-raises-120-million-series-c-to-scale-largest-deployment-of-ai-agents-for-the-patient-journey-302808634.html |
| deepgram | ai_infra_compute | https://deepgram.com/blog/press-release-deepgram-raises-series-c |
| goodfire | safety_eval | https://www.prnewswire.com/news-releases/ai-lab-goodfire-raises-150m-at-1-25b-valuation-to-design-models-with-interpretability-302680120.html |
| resolve-ai | devtools_coding | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| typeface | consumer_creative | https://techcrunch.com/2023/06/29/typeface-which-is-building-generative-ai-for-brands-raises-100m-at-a-1b-valuation/ |
| speak | consumer_creative | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| viz-ai | vertical_health_bio | https://www.viz.ai/news/viz-ai-raises-100-million-in-series-d-funding |
| encharge-ai | chips_hardware | https://www.enchargeai.com/news-and-publications/series-b |
| invisible-technologies | data_tooling | https://finance.yahoo.com/news/invisible-technologies-raises-100-million-120000213.html |
| chipagents | chips_hardware | https://www.reuters.com/business/nvidia-partner-chipagents-raises-60-million-accelerate-chip-design-with-ai-2026-07-29/ |
| 1x-technologies | robotics_embodied | https://www.1x.tech/discover/1x-secures-100m-in-series-b-funding |
| eudia | vertical_finance_legal | https://www.eudia.com/blog/the-augmented-intelligence-era-unlocking-unlimited-potential-for-the-future-of-legal-work-with-eudia |
| listen-labs | vertical_other | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| simile | vertical_other | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| gamma | consumer_creative | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| krea | consumer_creative | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| irregular | safety_eval | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| latent-health | vertical_health_bio | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| reevo | agents_automation | https://finance.yahoo.com/news/reevo-debuts-80-million-funding-171500872.html |
| essential-ai | frontier_models | https://www.hpcwire.com/bigdatawire/this-just-in/essential-ai-raises-56-5m-series-a-to-build-the-enterprise-brain/ |
| giga | agents_automation | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| hedra | consumer_creative | https://finance.yahoo.com/news/ai-video-startup-hedra-secures-105024824.html |
| micro1 | data_tooling | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ |
| e2b | ai_infra_compute | https://www.insightpartners.com/ideas/e2b-raises-a-21m-series-a-to-offer-cloud-for-ai-agents-to-fortune-100/ |
| virtue-ai | safety_eval | https://fintech.global/2025/04/16/ai-security-platform-virtue-ai-raises-30m-to-advance-genai-safety/ |
| moonlake-ai | consumer_creative | https://www.forbes.com/sites/charliefink/2025/10/02/moonlake-ais-27-million-seed-openais-sora-2-app-apple-pivots-from-vision-pro/ |
| llamaindex | devtools_coding | https://www.prnewswire.com/news-releases/llamaindex-secures-19-million-series-a-to-power-enterprise-grade-knowledge-agents-302390936.html |
| creatify-ai | consumer_creative | https://creatify.ai/category/company-news |
| accordance | vertical_finance_legal | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| nectar-social | vertical_other | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| worktrace-ai | agents_automation | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| midjourney | consumer_creative | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| surge-ai | data_tooling | https://www.forbes.com/lists/ai50/ (Forbes 'What It Does') |
| ambience-healthcare | vertical_health_bio | https://www.ambiencehealthcare.com/blog/ambience-healthcare-announces-243-million-series-c-to-scale-its-ai-platform-for-health-systems |
| amd | chips_hardware | https://www.openstreetmap.org/node/5327261629 (no company page fetched; coordinator judgement) |
| anyscale | ai_infra_compute | https://www.anyscale.com/about |
| applied-compute | agents_automation | https://appliedcompute.com/company/100m-run-rate-fundraise |
| arena | safety_eval | https://techcrunch.com/2026/10/08/popular-ai-leaderboard-arena-nearly-doubles-valuation-to-3-1b-valuation-in-10-months/ |
| arize-ai | safety_eval | https://arize.com/blog/arize-ai-raises-70m-series-c-to-build-the-gold-standard-for-ai-evaluation-observability/ |
| browser-use | agents_automation | https://techcrunch.com/2025/03/23/browser-use-the-tool-making-it-easier-for-ai-agents-to-navigate-websites-raises-17m/ |
| cerebras-systems | chips_hardware | https://investors.cerebras.ai/news-releases/news-release-details/cerebras-systems-raises-1-billion-series-h |
| character-ai | consumer_creative | https://www.facebook.com/rwcpulse/posts/character-technologies-the-company-behind-the-chatbot-platform-characterai-annou/1141715261539704/ |
| decart | consumer_creative | https://decart.ai/about |
| distyl-ai | agents_automation | https://www.prnewswire.com/news-releases/distyl-ai-raises-175-million-at-1-8-billion-valuation-to-help-global-enterprises-become-ai-native-302564270.html |
| dyna-robotics | robotics_embodied | https://www.prnewswire.com/news-releases/dyna-robotics-raises-120-million-to-advance-robotic-foundation-models-on-the-path-to-physical-artificial-general-intelligence-302556817.html |
| elicit | search_knowledge | https://elicit.com/blog/series-a |
| ellipsis-health | vertical_health_bio | https://www.prnewswire.com/news-releases/ellipsis-health-unveils-sage-the-emotionally-intelligent-ai-care-manager-backed-by-45m-from-salesforce-khosla-ventures-and-cvs-ventures-302479581.html |
| etched | chips_hardware | https://techcrunch.com/2026/08/18/etcheds-valuation-doubles-to-21b-in-a-month/ |
| figure-ai | robotics_embodied | https://www.figure.ai/news/series-c |
| flapping-airplanes | frontier_models | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| fundamental | data_tooling | https://techcrunch.com/2026/02/05/fundamental-raises-255-million-series-a-with-a-new-take-on-big-data-analysis/ |
| generalist-ai | robotics_embodied | https://boldstart.vc/companies/generalist/ |
| google-deepmind | frontier_models | https://www.google.com/about/careers/applications/jobs/results/107302756611433158-software-engineer/ |
| groq | chips_hardware | https://groq.com/newsroom/groq-closes-usd350-million-series-a-building-the-world-s-leading-ai-inference-cloud |
| harmonic | frontier_models | https://startups.gallery/companies/harmonic-ai |
| imbue | frontier_models | https://www.reuters.com/technology/imbue-raises-200-mln-over-1-bln-valuation-ai-funding-boost-2023-09-07/ |
| inferact | ai_infra_compute | https://techcrunch.com/2026/01/22/inference-startup-inferact-lands-150m-to-commercialize-vllm/ |
| inflection-ai | frontier_models | https://www.sfexaminer.com/news/technology/how-inflection-is-betting-on-emotion-to-stand-out-in-ai/article_a908125c-5c1c-4b46-b6d4-dd66080597ec.html |
| instinct | agents_automation | https://techcrunch.com/2026/09/28/viral-ai-agent-instinct-raises-1b-series-c-at-a-10b-valuation/ |
| labelbox | data_tooling | https://www.prnewswire.com/news-releases/labelbox-raises-100-million-in-series-e-funding-to-advance-reinforcement-learning-and-enterprise-ai-agents-302909147.html |
| luma-ai | frontier_models | https://www.businesswire.com/news/home/20251119678010/en/Luma-AI-Raises-%24900-Million-Series-C-Led-by-HUMAIN-And-Partners-on-2-Gigawatt-AI-Supercluster-in-Saudi-Arabia |
| majestic-labs-ai | chips_hardware | https://www.eetimes.com/majestic-labs-raises-100m-for-memory-pooling-ai-server/ |
| matx | chips_hardware | https://finance.yahoo.com/news/nvidia-challenger-ai-chip-startup-004547515.html |
| netic | agents_automation | https://techfundingnews.com/netic-ai-raises-23m-for-plumbers-roofers-home-services/ |
| nexthop-ai | chips_hardware | https://pressreleasehub.pa.media/article/nexthop-ai-unveils-transformative-industry-leading-scale-out-and-scale-across-switches-engineered-for-hyperscalers-neoclouds-67236.html |
| nvidia | chips_hardware | https://www.openstreetmap.org/way/543998399 (no company page fetched; coordinator judgement) |
| palebluedot-ai | ai_infra_compute | https://www.reuters.com/world/asia-pacific/neocloud-startup-palebluedot-valued-1-billion-b-capital-led-round-2026-01-28/ |
| pika | consumer_creative | https://www.bloomberg.com/news/articles/2024-06-05/spark-capital-jared-leto-back-ai-video-startup-pika |
| poolside | devtools_coding | https://www.wsj.com/tech/ai/nvidia-is-spending-6-billion-to-build-a-powerful-u-s-alternative-to-chinese-ai-c51c38cc |
| prime-intellect | ai_infra_compute | https://mlq.ai/news/prime-intellect-raises-130m-series-a-at-1b-valuation-for-enterprise-ai-agent-training/ |
| qualified-health | vertical_health_bio | https://www.prnewswire.com/news-releases/qualified-health-raises-125m-series-b-to-meet-growing-demand-for-enterprise-ai-transformation-across-health-systems-302723600.html |
| reka-ai | frontier_models | https://reka.ai/news/reka-secures-110-million-to-accelerate-adoption-of-its-multimodal-ai-platforms |
| rivos | chips_hardware | https://www.datacenterdynamics.com/en/news/meta-acquires-risc-v-chip-startup-rivos-report/ |
| rox | agents_automation | https://www.forbes.com/sites/sofiachierchio/2026/04/16/the-ai-50-brink-list/ ('The Pitch') |
| salient | vertical_finance_legal | https://www.linkedin.com/posts/ai-insider-intel_fintech-ai-loanservicing-activity-7356692633555009539-HurF |
| scale-ai | data_tooling | https://www.reuters.com/business/finance/meta-finalizes-investment-scale-ai-valuing-startup-29-billion-2025-06-13/ |
| serval | agents_automation | https://venture5.com/vc-deals/serval-raises-150m-series-c/ |
| sesame | consumer_creative | https://techcrunch.com/2025/10/21/sesame-the-conversational-ai-startup-from-oculus-founders-raises-250m-and-launches-beta/ |
| snorkel-ai | data_tooling | https://dealroom.co/news/155451-snorkel-ai-raises-350m-at-3-5b-valuation-on-ai-data-demand/ |
| soundhound-ai | agents_automation | https://www.openstreetmap.org/way/54118537 (no company page fetched; coordinator judgement) |
| stackblitz | devtools_coding | https://news.aibase.com/news/14953 |
| super-micro-computer | ai_infra_compute | https://www.openstreetmap.org/way/39019652 (no company page fetched; coordinator judgement) |
| tenstorrent | chips_hardware | https://www.reuters.com/business/autos-transportation/ai-chip-startup-tenstorrent-more-than-doubles-its-valuation-62-billion-funding-2026-10-19/ |
| the-bot-company | robotics_embodied | https://www.reuters.com/technology/former-cruise-ceo-vogts-robotics-startup-valued-2-billion-new-funding-sources-2025-03-21/ |
| unconventional-ai | chips_hardware | https://techcrunch.com/2025/12/09/unconventional-ai-confirms-its-massive-475m-seed-round/ |
| waymo | robotics_embodied | https://waymo.com/blog/2026/02/waymo-raises-usd16-billion-investment-round/ |
| weka | data_tooling | https://www.weka.io/news/weka-nets-140m-in-series-e-funding-at-1-6b-valuation |
| writer | agents_automation | https://writer.com/blog/series-c-funding-writer-press-release/ |
| xai | frontier_models | https://www.reuters.com/legal/transactional/spacex-acquires-xai-key-facts-about-musk-owned-startups-2026-02-03/ |
| you-com | search_knowledge | https://you.com/resources/series-c |

## Excluded candidates

| candidate | worker | reason |
|-|-|-|
| Modular | w2 | Acquired by Qualcomm (completed 2026-07-29); no Bay Area office sourced in this session |
| Celestial AI | w2 | Acquired by Marvell (completed ~2026-02-02); no Celestial AI Bay office or pre-deal total sourced |
| Positron | w2 | HQ Reno, Nevada (TechCrunch, BusinessWire dateline); no Bay Area office sourced |
| Superblocks | w2 | No Bay Area office sourced; thesaasnews calls it New York-based and AlleyWatch (NYC) covered it |
| Keycard | w2 | No Bay Area office/city shown in any page fetched this session |
| Jasper | w3 | Only an Austin, TX dateline found (company 2022 release); no Bay Area office sourced in this session |
| Lindy | w3 | No HQ/office city in any fetched source |
| Pokee AI | w3 | No HQ/office city in fetched excerpts; covered by Seattle outlets (GeekWire, seattleflow) which hints at Seattle area - not confirmed |
| Light | w3 | Copenhagen-headquartered (CNBC); no Bay Area office found in fetched sources |
| PlayerZero | w3 | No HQ/office city in fetched excerpts |
| Thread AI | w3 | No HQ/office city in fetched excerpts (only 'US-based') |
| Tennr | w4 | HQ New York; no fetched page shows a Bay Area office |
| Boltz | w4 | MIT Jameel Clinic spinout; no fetched page shows a Bay Area office |
| FieldAI | w4 | HQ Irvine, CA (Southern California); no fetched page shows a Bay Area office |
| Persona AI | w4 | HQ Houston, TX (satellite office Pensacola, FL); no fetched page shows a Bay Area office |
| Humanoid | w4 | HQ London; company lists offices in London, Boston, Vancouver and San Diego only (no Bay Area office) |
| Aaru | w4 | no fetched page shows a Bay Area office; Dealroom news card lists New York City |
| Raspberry AI | w4 | New York-based (company press page and Business Wire dateline); no Bay Area office found |
| Alta | w4 | New York-based (founder relocated from SF to NYC per TechCrunch); no Bay Area office found |
| Oboe | w4 | NYC-based per TradedVC deal note; no Bay Area office found |
| Penguin Ai | w4 | no fetched page shows an office location |
| Atomic Canyon | w4 | San Luis Obispo (SLO) startup per The Tribune (sanluisobispo.com); outside the nine Bay Area counties; no Bay office found |

Not attempted: about 50 CB Insights AI 100 names that are seed or Series A stage and not obviously Bay-based. The 200-row goal was not reached within the call budget.

## Doubtful or conflicting (read before publishing)

- **OpenAI**: the latest round ($11B tranche, 2026-11-06) is reported through Reuters/Bloomberg sources and was not announced by the company. Forbes' $182.6B total includes non-equity commitments only as far as Forbes counted them; this was not checked.
- **Anthropic** $65B Series H (2026-05-28): Reuters plus an anthropic.com/news/series-h search excerpt; no newer cumulative total stated.
- **Harvey**: the Forbes $1B total looks low against TechCrunch's two $300M rounds in 2025 plus earlier funding.
- **Fireworks AI**: the Series D release repeats a $327M total that looks stale next to the $1.5B round.
- **City conflicts**: Applied Intuition is Mountain View per the company and Sunnyvale per Forbes. Glean moved from Palo Alto to Mountain View per 2026 datelines. 1X is San Carlos per its about page, but a 2025 post names a Palo Alto HQ. Periodic Labs is SF per Forbes and Menlo Park per Contrary. Unconventional AI is Mountain View per its careers page, with SF in directories.
- **Possibly acquired, unverified**: Augment Code (its site points to the Harness privacy statement), Virtue AI (a page title says Fortinet), Typeface (status not checked). Listen Labs dropped a round amid Salesforce talks.
- **Stale totals** from 2021-2024 sources: insitro, Genesis Therapeutics, Viz.ai, 1X, Lightmatter, Essential AI, Typeface, Augment Code, Cresta.
- **OSM building names** lag tenants. 1455 3rd St is still "Uber Headquarters Building 1" (OpenAI). 650 Townsend is "Zynga" (Scale AI). 970 Park Place is "Guidewire Software" (Skild AI). 1001 E Hillsdale has a "Guidewire Software" node (Replit). The coordinates are right for the address, not proof of tenancy.
- Most worker evidence is search-result excerpts rather than full-page scrapes. Excerpts sometimes cut off dates; those dates are month-only or blank.

## Per-row evidence notes (worker notes, scrubbed)

| id | worker | note |
|-|-|-|
| openai | w1 | Forbes total predates the Nov 2026 round. The $11B is reported via Bloomberg sources (Reuters/TechCrunch 2026-11-06), part of a round that 'could total about $20 billion' (TechCrunch); not a company announcement. Prior company-announced round: 'closed our latest funding round with $122 billion in committed capital at a post money valuation of $852 billion' (openai.com/index/accelerating-the-next-phase-ai/, 2026-03-31 per CNBC); that $122B is committed capital (may be tranched/conditional) and is likely inside the Forbes $182.6B. Investors listed are from the $122B round (CNBC: SoftBank co-led with a16z, D..); none named for the $11B. Address also on openai.com/policies/eu-terms-of-use ('registered office at 1455 3rd Street, San Francisco, CA 94158'); it is a legal-notice address, no suite/PMB, consistent with an office (search excerpts). |
| anthropic | w1 | Forbes total ($60B, 2026-04-16) predates the Series H of 2026-05-28; no source seen stating a new cumulative total. Company page anthropic.com/news/series-h (search excerpt): 'raised $65 billion in Series H funding led by Altimeter Capital, Dragoneer, Greenoaks, and Sequoia Capital, valuing the company at $965 billion post-money.' Earlier: Series G $30B at $380B (2026-02-12, anthropic.com). Search covered past year; a later round, if any, was not found. Address left blank: the only street address found on Anthropic pages is '548 Market Street, San Francisco, CA 94104-5401' (privacy.anthropic.com copyright article), which the coordinator identified as a PMB mail drop on the privacy policy - not an office. |
| databricks | w2 | Forbes total (rounded) predates the $5B round of 2026-08-13 (CNBC); no newer source-stated total found. Earlier Feb 2026 round was ~$5B equity plus ~$2B debt capacity at $134B (CNBC/techfundingnews excerpts) - unclear whether Forbes total counts debt. Reuters 2026-11-20 (citing WSJ): early talks at ~$225B, not closed. Search excerpts only. ADDRESS: contact page (and CA supplemental privacy notice) footer show 1 Sansome St., Suite 2900; the main Privacy Notice and applicant notice still list 160 Spear Street, Suite 1300, San Francisco, CA 94105 - two SF addresses, contact-page one recorded (search excerpts). |
| cursor | w3 | Round date 2025-11-13 from TechCrunch 2025 list (tc2025_items; CNBC 2025-11-13). Round name not stated. TechCrunch 2026-04-17: in talks to raise $2B+ at $50B (never closed). ACQUIRED: TechCrunch 2026-09-08 (scraped) says Cursor was in talks in April 'before agreeing to sell to SpaceX for $60 billion later that month' and 'Cursor ultimately sold to SpaceX' -> (unverified). Forbes total is rounded, as of 2026-04-16. Acquisition source: https://techcrunch.com/2026/09/08/cognition-hits-48b-valuation-signaling-investors-believe-ai-coding-is-far-from-a-winner-take-all-market/ |
| mistral-ai | w1 | HQ Paris; Bay office per Built In SF job listing (search excerpt) for a Palo Alto-based Research Engineer role - WEAK (job post, not an office page); (unverified). CAUTION: mistral.ai/legal lists '101 2nd Street, San Francisco' but that is Netlify (web host), not Mistral. Last round not searched; Forbes total as of 2026-04-16. |
| safe-superintelligence | w1 | Only company-confirmed raise is the $1B of 2024-09-04. An April 2025 $2B round at $32B valuation was reported by the Financial Times (SSI did not comment; seen only in secondary search excerpts, not used). ssi.inc/updates: 'July 26th, 2026 - We have entered into a strategic partnership with NVIDIA that will allow us to scale our compute by 10x' (GlobeNewswire 2026-07-27); investment size not stated on the page (Wikipedia pointer says $5B planned; unverified). Forbes total predates the July 2026 NVIDIA deal. City from Forbes only; ssi.inc/updates names no office. Category could also be frontier_lab. |
| crusoe | w2 | HQ Denver per Forbes and Series F dateline; Bay presence sourced from the Series E PR (2025-10-24) dateline 'SAN FRANCISCO and DENVER' and 'opened new offices in.. Sunnyvale, California'. Forbes total (rounded) predates the $3.9B Series F of 2026-09-17 ('anticipated' round, initial closing); no newer source-stated total. Series F PR names new offices in Bellevue and NYC, not SF. |
| nuro | w4 | Search excerpt only. Total: source says 'over' $2.3B. Close date month-only (YYYY-MM): techcompanynews.com excerpt says the Series E was 'completed in August 2025'; the nuro.ai excerpt shows no date. Series E first tranche $106M at $6B valuation announced 2025-04-09 (total then $2.2B). Investor names not in the fetched nuro.ai excerpt, so left blank. No newer round seen in this search. |
| reflection-ai | w1 | HQ New York (Forbes); Bay office per reflection.ai/careers and jobs.ashbyhq.com/reflectionai (search excerpts: many on-site roles in San Francisco, CA). Last-round quote from TechCrunch 2025 list (TechCrunch list). Data-provider figures seen were not used |
| skild-ai | w4 | HQ is Pittsburgh (Forbes; The Real Deal calls it 'Pittsburgh-based'); Bay Area office = San Mateo lease reported by The Real Deal 2025-07-17 citing SF Business Times (search excerpt; lease report, not a company page). Skild's LinkedIn excerpt shows 'San Francisco, California, US' and its Greenhouse board lists San Francisco roles, so the Bay office city may be SF or San Mateo. Total from the Forbes AI 50 2026 list (rounded, post-dates the Jan 2026 Series C); Series C from coordinator TechCrunch 2026 table. |
| thinking-machines-lab | w1 | Last-round quote is from the TechCrunch 2025 list (TechCrunch 2025 list), linking the TC article. Later activity not counted as a closed round: Reuters 2026-03-10 'AI startup Thinking Machines clinches capital and a major chip supply deal with Nvidia' (amount not in search excerpt); TechCrunch 2026-09-03 'Accel reportedly in talks to lead $1B round.. at $40B valuation' (talks only). Forbes total may predate the March 2026 Nvidia capital. No street address found on thinkingmachines.ai legal/careers pages (search excerpts); city from company careers page (Forbes also says San Francisco). Data-provider figures seen were not used |
| cyera | w4 | HQ New York per Forbes; Bay office = San Francisco (ZIP 94111) listed under 'Our locations' on cyera.com/contact-us (search excerpt; street not shown). Careers page excerpt also shows San Francisco; an aggregator (boringbusinessnerd.com) says HQ San Mateo (not used). Total from the Forbes AI 50 2026 list (rounded, as of 2026-04-16); on newer rounds, so last round unknown. Category ai_app chosen because Forbes describes it as 'AI data security' (coordinator may prefer another bucket). |
| perplexity | w3 | No closed 2026 round found: revenuememo.com (search excerpt) says Nvidia was in talks in Aug 2026 at >$30B (Reuters report) but 'that round had not closed by the end of September 2026'. Last-round source is weak (LinkedIn article excerpt; corroborated only by a biggo excerpt 'last valued at about $20 billion in a September 2025 funding round') -> verify or blank. Totals disagree: revenuememo ~$1.7B announced (up to $2.25B in filings); biggo says ~ $900M as of mid-2026. Kept Forbes $1.7B. Address deliberately blank: earlier check found only a mailbox-style suite (2261 Market St), not an office. |
| cohere | w1 | HQ Toronto; Bay office per Cohere announcement reprinted on investpsp.com (PSP Investments, an investor). Date month-only (Aug 2025 per okara.ai summary; page date not in excerpt). A $100M second close at ~$7B followed in Sep 2025 (cohere.com/blog/september-2025-funding-round, seen only as a link in a secondary excerpt). A Series E led by Schwarz Group (EUR 500M commitment, tied to Aleph Alpha deal, ~$20B valuation per Axios 2026-04-24) was reported as pending; Globe and Mail Sep 2026 reported talks to raise $2-3B. Not confirmed closed in fetched text; Forbes total predates it. |
| lambda | w2 | Total: source says 'over $1.5B in equity' on an undated investors page (as-of = fetch date); ambiguous whether cumulative or Series E only, and excludes 2026 debt (~$1B senior secured; $926M term loan B per lambda.ai). Series E amount 'over $1.5B' (source says more than). WSJ (undated excerpt): raising up to $4B led by Blackstone and Coatue at $14.5B before a planned IPO - not confirmed closed. Not public as of these sources. Search excerpts only. |
| sambanova | w2 | Forbes total (rounded) predates the $1B Series F first close of 2026-07-08; no newer source-stated total. Prior: $350M Vista-led round 2026-02-24 (Reuters). mlq.ai calls it 'Palo Alto-based' and names General Atlantic as lead (not a preferred source); Forbes lists HQ San Jose - both Bay Area. Intel acquisition talks (~$1.6B incl. debt) stalled per Bloomberg/Reuters. Search excerpts only. |
| together-ai | w2 | Total $1.3B is Quartz citing the New York Times (Quartz 'Updated July 3, 2026'). Forbes AI 50 (2026-04-16) listed $548M before the Series C. Dateline from company PR reposted on hpcwire/BigDATAwire. Search excerpts only. |
| cognition | w3 | Forbes total ($1B, rounded) predates the May 2026 round ($1B at $25B pre-money, TechCrunch 2026-05-27, linked from TC article) and the Series E of 2026-09-08; no newer stated cumulative total found. 'Series E' from the company announcement URL (cognition.com/blog/series-e) and the-agent-report excerpt; other excerpts say 'more than $2 billion'. $48B valuation. Street address not found (two searches, incl. domain-restricted, returned nothing useful). |
| harvey | w3 | Forbes total ($1B, rounded) predates the $550M round of 2026-09-09; the company post states no cumulative total. A search excerpt also reports an earlier $200M round at $11B valuation (date not seen). TC 2025 list: $300M Series D (2025-02-12) and $300M Series E (2025-06-23), which alone exceed the Forbes figure -> Forbes total looks low; coordinator may prefer to leave blank. Round letter not stated. ADDRESS from privacy policy section 12 'How to Contact Us' (scraped). |
| physical-intelligence | w1 | No closed round confirmed by a reputable fetched source. TechCrunch 2026-03-27 (citing Bloomberg): talks to raise ~$1B at >$11B, would 'double the company's $5.6 billion valuation in just four months'; 'At the time, the company had raised just over $1 billion'. TechCrunch 2026-08-25: 'reportedly valued at $11 billion' (close not confirmed). Bloomberg 2026-10-27: in talks to raise at least $1B at ~$20B. Aggregator site claims $3.1B total (not used). Investors are those named in the TC 2026-03-27 report (Founders Fund set to participate; Thrive, Lux returning). Forbes $1B total likely stale if the 2026 round closed. Office: company page says San Francisco's Mission District (neighborhood only, no street number, so precision city). Ashby job board also lists hardware roles in Fremont (Alameda County). |
| world-labs | w1 | Company post: worldlabs.ai/blog/funding-2026 'World Labs has raised $1 billion in new funding.' Reuters: 'Autodesk invested $200 million'. Search excerpts only. Data-provider figures seen were not used |
| xaira-therapeutics | w4 | Search excerpts only. Total = launch committed capital (source says 'more than $1 billion'); date from Business Wire URL (20240423). A xaira.com news item dated 2026-03-23 is titled 'Xaira Therapeutics raised nearly $1 billion' (says nearly, not more than). No later round found. Address from xaira.com homepage footer (search excerpt); Bloomberg profile excerpt agrees. |
| replit | w3 | Search excerpts only. Round date month only (bizjournals URL 2026/03, 'announced on Wednesday'). Forbes total (2026-04-16) post-dates the Series D. Investors not in excerpts. ADDRESS from privacy policy section 12 (search excerpt); Replit careers pages list Foster City, CA roles. Data-provider figures seen were not used |
| ayar-labs | w2 | Total $870M is as of the $500M Series E (March 2026), reported by remio.ai citing the company (secondary blog; month only); it predates the $150M extension of 2026-09-10 - no newer stated cumulative total. 'Series E extension' label inferred from remio ('builds on a $500 million Series E'); company PR calls it 'additional $150 million in funding'. Series E lead Neuberger (tamradar excerpt, cut off). Search excerpts only. |
| uniphore | w3 | Total from CMSWire (trade press, search excerpt; article date ~Oct 2025, month only). Company release (search excerpt) gives Palo Alto dateline; valuation $2.5B. Founded outside the US (Chennai origin not checked); category ai_app (enterprise AI/conversational automation). |
| runway | w1 | HQ New York; Bay office per runway.com/careers (search excerpt). Last-round quote is the the TechCrunch 2026 list. Forbes total (2026-04-16) post-dates the Series E. No later round searched. Category could be ai_app (video tools) or neo_lab (world models). |
| applied-intuition | w4 | HQ city conflict: company press release (2025-06-17) says headquartered in Mountain View; Forbes AI 50 (2026-04-16) lists Sunnyvale. Both Santa Clara County. Forbes total rounded. Talks reported (Bloomberg via aiweekly/mlq.ai excerpts, 2026-11-11) of raising at least $1.5B at ~$30B led by General Catalyst; not announced as closed in fetched sources, so not recorded as a round. Address: from NI's partner directory (third party, search excerpt), not Applied Intuition's own site; GovTribe federal-vendor excerpt (FY2025 obligations) also says Mountain View, and seamless.ai says 145 East Dana Street. City kept as Mountain View (company release + these); Forbes' Sunnyvale remains unexplained (possibly a second site). Data-provider figures seen were not used |
| lightmatter | w2 | No 2025-2026 round surfaced in this search; total may be stale (as of 2024-10-16). Search excerpt only. |
| abridge | w4 | Total and city from the Forbes AI 50 2026 list (rounded); Series E from the TechCrunch 2025 list. Data-provider figures seen were not used |
| elevenlabs | w1 | HQ New York (Forbes; a16z job board says London); Bay office per elevenlabs.io/careers (search excerpt). Last round from the TechCrunch 2026 list. Forbes total (2026-04-16) post-dates the Series D; no later round searched. Category could be neo_lab (voice models). |
| glean | w3 | City conflict: Forbes and a Dec 2025 Business Wire dateline say Palo Alto; the 2026-05-28 Business Wire dateline says Mountain View (likely HQ move; both Santa Clara County). Round quote via stockanalysis.com search excerpt of CNBC; investors 2-3 from TechCrunch 2025 list. A saasrise.com page claims a '$768M growth-stage round on Aug 29, 2026' - looks like a misreading of cumulative funding (~$770M), not corroborated; not used. No newer stated total found. Street address not found (one domain-restricted search); glean.com/careers excerpt lists 'Recruiter Mountain View, CA' (supports Mountain View). |
| magic | w1 | Total from company homepage (Firecrawl cache dated 2026-12-02; page undated, so as_of = cache date). City: job listings on magic.dev are 'SF' or 'SF / Remote' (no street office named). Data-provider figures seen were not used |
| insitro | w4 | Search excerpts only. Total is stale (company release of 2022-01-12; source says 'over' $700M and it includes money 'from collaborations with pharmaceutical partners', not only equity). Series C $400M per FT headline excerpt; round label from aimagazine.com excerpt ('latest Series C'); date not shown in fetched text (null). Investor names not in fetched excerpts. No newer round found in 2 searches; insitro may have raised since 2022 (unverified). City from a Business Wire dateline reproduced on biospace.com (undated excerpt). |
| genspark | w3 | Source says 'more than $645 million'. Axios search excerpt only (Axios Pro). Forbes (2026-04-16) said $545M; the extension adds $100M. Date = Axios article date in URL. Street address not found (domain-restricted search returned nothing). Data-provider figures seen were not used |
| sierra | w3 | Series F date from TechCrunch 2026-11-23 ('said on Monday that it has raised $1.75 billion in a Series F round'). Search excerpts only. ADDRESS: from Terms 'Contact Information' (search excerpt). '#690' format could be a suite or a mail-drop; not verified as an office - coordinator to judge (mailbox rule). Data-provider figures seen were not used |
| chai-discovery | w4 | Search excerpts only. Total: source says 'above $600 million'; total_funding_as_of uses the round date (Fierce excerpt undated; Business Wire link in it is dated 20260713). Forbes total $225M (2026-04-16) predates this Series C. Investors: intuitionlabs.ai excerpt quoting Fierce Biotech ('Index Ventures led the round alongside Kleiner Perkins, Sequoia Capital and Dimension'). City from Forbes table; intuitionlabs excerpt also says San Francisco-based. |
| baseten | w2 | Forbes total predates the $1.5B Series F (at $13B). Date conflict: baseten.co blog page shows 'November 2, 2026' (likely an edit date); Quartz (2026-07-01) says Baseten 'secured $1.5 billion in financing at a $13 billion valuation just last month'; presspool.ai says announced June 22, 2026 - recorded month only (2026-06). Earlier: $300M Series E 2026-01-23 (TC 2026 list). Search excerpts only. |
| humans-and | w1 | Investors per TechCrunch 2026-01-20 (Nvidia, Bezos, SV Angel, GV, Emerson Collective). No later round found in search. Data-provider figures seen were not used |
| upscale-ai | w2 | Lead Premji Invest per dealroom news excerpt. Earlier: $200M Series A 2026-01-21 led by Tiger Global, Premji Invest, Xora (company blog). Search excerpts only. |
| mercor | w2 | Prior: $350M Series C led by Felicis (mercor.com/blog/series-c; Reuters: Oct 2025 at ~$10B). Lead of Series D not in excerpts. Search excerpts only. Data-provider figures seen were not used |
| decagon | w3 | Last-round quote is from the the TechCrunch 2026 list. Forbes total post-dates the Series D. ADDRESS left blank: privacy policy (decagon.ai/legal/privacy, search excerpt) gives only 'Mail: 2261 Market Street STE 5378 San Francisco, CA 94114' - a mail-drop-style suite (same building as Perplexity's mailbox), not an office. Careers page lists San Francisco and New York City roles. Company announcement URL (linked by TC, not fetched here): https://decagon.ai/resources/series-d-announcement. Data-provider figures seen were not used |
| black-forest-labs | w1 | HQ Freiburg, Germany; Bay office per bfl.ai/careers ('Our offices' lists San Francisco; other offices cut off in excerpt). Total $450M is company-stated on careers page (undated; as_of = search date) and matches Forbes $450M (2026-04-16). Series B details only from a job-board excerpt (WEAK; date not given). Search excerpts only. |
| d-matrix | w2 | Leads described only as 'global consortium' in excerpt (hpcwire). No 2026 round surfaced. Search excerpt only. |
| hippocratic-ai | w4 | Search excerpts only. Company release and Reuters agree on $126M Series C and $404M total. City/address from the company's LinkedIn page excerpt (company-maintained profile, not its own website); hippocraticai.com privacy/contact excerpts showed no address. No newer round seen in search. |
| factory | w3 | Source says 'over $400 million'. A dealroom excerpt calls Factory 'New York-based'; company release says HQ San Francisco (used). Reuters and WSJ 2026-09-15 confirm $200M at $5B. Opened Tokyo office (Business Wire, late Nov 2026). ADDRESS: same street in factory.com DPA ('475 Brannan Street, Ste 410'); the SaaS Product Terms excerpt shows a different suite ('Suite 100 San Francisco, California 94107', street cut off) - suite may have changed. Search excerpts. Data-provider figures seen were not used |
| evenup | w4 | Search excerpts only. Date 2025-10-07 from the TechCrunch 2025 list (also source of investors: led by Bessemer with Lightspeed, Bain Capital, SignalFire). City from Crunchbase News article text (news, not Crunchbase data). No newer round seen. Data-provider figures seen were not used |
| wispr-flow | w3 | Reuters and TechCrunch (2026-08-17) both state $361M to date; Brink $81M (2026-04-16) is superseded. Company name Wispr (product Wispr Flow). Valuation $2B. |
| bedrock-robotics | w4 | Search excerpts only. Total: source says 'over' $350M. Date: Construction Broadsheet dated 'Wed, Feb 4, 2026' ('said Wednesday'); PR Newswire excerpt shows '4, 2026'. City from a Dealroom news note (editorial text, not Dealroom data); PR Newswire dateline was cut off in the excerpt. A LinkedIn post says $1.75B valuation. |
| ricursive-intelligence | w1 | Figures from the Forbes AI 50 Brink list only; not searched further. Stage 'Series A' per Brink; round size/date not sourced. Not searched for later rounds. |
| fal | w2 | Forbes total predates the Series E (Sequoia-led, April 2026, $8B) and the $1.3B Series F of 2026-11-03; TechCrunch: Series E and F announced together, 'a combined $1.65 billion was raised across both'. Search excerpts only. Data-provider figures seen were not used |
| notion | w3 | Productivity company that added AI; kept as ai_app (on Forbes AI 50 2026). One search for a 2025-2026 round/tender returned nothing relevant; last round left blank. Forbes total only. ADDRESS also on notion.com/trust/privacy-policy ('685 Market St.') and trust.notion.com (search excerpts). |
| fireworks-ai | w2 | Forbes total predates the $1.505B Series D of 2026-07-16. Company Series C blog (2025-10-28) said total 'over $327 million' (source says more than). The BusinessWire Series D excerpt also contains 'This brings Fireworks' total funding to $327 million' - appears stale/inconsistent with a $1.5B round; flag. Search excerpts only. Data-provider figures seen were not used |
| periodic-labs | w1 | Two Bay cities: Brink and pureai say San Francisco-based; pureai and Contrary Research put the lab/HQ in Menlo Park (Contrary: 'HQ Menlo Park, CA'). Both in the Bay. Reported talks to raise $500M at ~$7B (Bloomberg 2026-03-25; Forbes 2026-05-07 'to raise $500 million') not confirmed as closed in fetched excerpts. Last-round quote from TechCrunch 2025 list (TechCrunch list). |
| dexterity | w4 | Search excerpts only. Totals: The Robot Report $291M vs Bloomberg 'nearly $300 million' (same round, consistent). Robot Report article undated in excerpt (month from Bloomberg 2025-03-11). Investors from The Robot Report ('Lightspeed and Sumitomo Corp. led'). Redwood City also in 2021 Business Wire dateline. Series B (2021) included debt per Business Wire. |
| genesis-therapeutics | w4 | Search excerpts only. Total: source says 'over' $280M; stale (Aug 2023); no newer round seen in this search (company may have rebranded or raised since; unverified). Date from Business Wire URL (20230821; BioPharma Dive says 'announcing Monday'). |
| cresta | w3 | Source says 'past $270M'. Month only (Nov 2024, per multiples.vc excerpt). City from dealroom news excerpt (weak); verify. ACQUISITION PENDING: Salesforce newsroom (salesforce.com/news/stories/salesforce-signs-definitive-agreement-to-acquire-cresta/, search excerpt): 'Salesforce today announced it has signed a definitive agreement to acquire Cresta'; dated 2026-11-02 per Futurum/Telus excerpts; closing not confirmed. (unverified). Data-provider figures seen were not used |
| axiom | w1 | AI mathematician lab. Figures from the Forbes AI 50 Brink list only; not searched further. Round size/date not sourced; not searched for later rounds. |
| augment-code | w3 | Total/city are from April 2024 and may be stale (city is the 2024 press-release dateline). POSSIBLE ACQUISITION: the augmentcode.com page's cookie notice says 'please see Harness Privacy Statement' linking harness.io/legal/privacy -> may now be part of Harness; not verified, (unverified). No later round found. |
| parallel-web-systems | w2 | Total and date: company blog (date not in excerpt) + WSJ dated April 28, 2026 ('The startup has raised $230 million in total'). Lead Sequoia per Wikipedia only. Company job pages (Ashby) name offices in San Francisco and Palo Alto (plus Austin, New York); Wikipedia (pointer) gives HQ Palo Alto - city recorded as Palo Alto, SF also an office. Search excerpts only. |
| turing | w2 | No later round surfaced in this search (total may be stale). Company-side PR repost (frontier.ventures) datelined 'PALO ALTO, CA - March 7, 2025' with same $225M total. Search excerpt. |
| assort-health | w4 | Total: source says 'more than' $222M. Date: release originally 'issued 24-Jun-2026'; the scraped page is a correction notice whose dateline reads June 25, 2026. Earlier: $76M Series B (Oct 2025) brought total to $102M per MobiHealthNews/Fierce excerpts. |
| deepgram | w2 | Source says more than ('over $215'); Yahoo excerpt (TechCrunch syndication) cut off after '$215' - unit corroborated by Tech Funding News LinkedIn post 'Total funding now exceeds $215 million'. Investors from the TechCrunch 2026 list (AVP lead). Dateline San Francisco in company PR. Search excerpts only. |
| goodfire | w1 | Total: source says 'over $200M' (recorded as 200000000). Company press release (PR Newswire). Company blog also at goodfire.com/blog/our-series-b. |
| resolve-ai | w3 | Last-round source is weak (agentunfolded.com, search excerpt; it cites the company's Feb 2026 $125M Series A release resolve.ai/news/resolveai-raises-125-million-series-a). Feb 2026: $125M Series A at $1B, 'total funding to more than $150M' (employee LinkedIn excerpts). agentunfolded also says 'more than $190 million' after the extension, consistent with Brink. Category ai_app (AI SRE agents); coordinator may prefer ai_infra (dev infra). |
| typeface | w3 | All data from June 2023; no later round seen in one search. Current status (independent vs acquired) NOT checked in this session (unverified). |
| speak | w3 | Latest round found was the $20M Series B-3 of 2024-06-18 ('brings total funding to date to $84 million', company blog). Forbes' $162M (2026-04-16) implies at least one later round not found in this session -> last_round left blank rather than report a stale one. |
| viz-ai | w4 | Search excerpts only. No newer round seen. Viz.ai is also described as an Israeli unicorn (equitybee headline); SF is the press-release dateline. Data-provider figures seen were not used |
| encharge-ai | w2 | Total: source says more than $144M. Date from the TechCrunch 2025 list (round closed Feb 13). City from the TechCrunch 2025 list. Jon Peddie (2026) also says 'more than $144 million'. No later round surfaced. Search excerpts only. |
| invisible-technologies | w2 | Bay office from BusinessWire dateline and aibusiness 'San Francisco-based'. Greycroft/Freestyle from the TechCrunch 2025 list. Search excerpts only. Data-provider figures seen were not used |
| chipagents | w2 | Source says more than $134M (company); Reuters says Series A total $131M - minor conflict. Company page date not in excerpt; as_of uses Reuters date. Earlier releases datelined SANTA BARBARA (Oct 2025) then SANTA CLARA (Feb 2026 $50M A1, total $74M). Search excerpts only. |
| 1x-technologies | w4 | Search excerpts only. Bay office: 1x.tech/about says San Carlos; careers page lists San Carlos and Hayward roles; a 1x.tech post dated JUL 11 '25 announced a 'new HQ in Palo Alto, California' consolidating Sunnyvale and Moss teams (city conflict; about page is likely newer). Series B post undated in excerpt; text implies early 2024 (total 'over' $125M, stale). Sifted excerpt mentions 1X seeking 'as much as $1bn at a $10bn' valuation; no closed round confirmed in fetched text. Total likely out of date. |
| eudia | w4 | Series A details from the TechCrunch 2025 list (quote is TechCrunch's text; link is Eudia's blog). Total: eudia.com newsroom excerpt (undated, Out-House acquisition post) says 'over $100M', lower than the $105M Series A alone; recorded as stated. CITY WEAKLY SOURCED: only an Instagram post title says 'Palo Alto-based' (its description text seems to mix in another company's rounds); no company page with an address fetched. (unverified). |
| listen-labs | w3 | Release date excerpt shows only '14, 2026' (month cut off; before the Forbes list of 2026-04-16, which also shows $100M). POSSIBLE ACQUISITION: TechCrunch 2026-09-09 'AI research startup Listen Labs scrubbed a $1.5B funding round for Salesforce talks' (term sheet for $125M Series C at $1.5B led by Menlo dropped) -> (unverified). |
| simile | w1 | Figures from the Forbes Brink list and TechCrunch 2026 list only. Category could be ai_app (simulation of human behavior); kept neo_lab as a research-first lab (unverified). |
| gamma | w3 | Source says 'around $91 million'; matches Forbes AI 50 ($91M, 2026-04-16). Date from Business Wire release ID 20251110 and SiliconANGLE URL date. |
| krea | w3 | Total matches Forbes AI 50 ($83M, 2026-04-16), so no later round known as of April 2026; none found after. Investor from tracxn excerpt (data site; name only). |
| irregular | w2 | From Forbes Brink list. AI security/evals lab. No search run this session for newer rounds. |
| latent-health | w4 | Search excerpts only. Total from the Forbes Brink list. Series A date not shown in fetched excerpts (date null); it predates the 2026-04-16 Brink list. Company brands itself 'Latent'. |
| reevo | w3 | The $80M was announced at launch as cumulative funding (Business Wire release id 20251105 via Yahoo Finance); round split/names not stated, so last_round name/amount left blank. $500M valuation per Bloomberg TV video title. City only from an Instagram post excerpt (weak) - verify Santa Clara. |
| essential-ai | w1 | Company press release ('Source: Essential AI') reprinted on BigDATAwire. Total 'nearly $65 million' recorded as 65000000 (source says nearly). Dateline is from Dec 2023; no later round found in this search, so total and city may be stale. |
| giga | w3 | No 2026 round found. Data-provider figures seen were not used |
| hedra | w4 | Search excerpts only. Date 2025-05-15 from aperturetracker.com excerpt (aggregator; Yahoo/Verdict excerpt undated), so total as-of is month-only. No newer round seen. Data-provider figures seen were not used |
| micro1 | w2 | From Forbes Brink list. Stage only; Series A amount/date not sourced. No search run this session for newer rounds. |
| e2b | w2 | Total as_of from BusinessWire release date in URL (2026-11-05). Search excerpts only. |
| virtue-ai | w2 | $30M is combined Seed+Series A as announced (treated as total to date; SecurityWeek date not in excerpt, as_of from fintech.global 2025-04-16). POSSIBLE ACQUISITION: mandos.io page title says 'Acquired by Fortinet' - unverified, not checked. Search excerpts only. |
| moonlake-ai | w1 | Total = seed (company blog says 'We have raised $28M in seed funding'); as_of uses the Forbes date because the blog post is undated in the excerpt. Forbes URL slug says '27-million' but text says $28M. No later round found. |
| llamaindex | w2 | Date 2025-03-05 from app.fundz.net excerpt (PRNewswire excerpt lacked date). No later round surfaced. Search excerpts only. |
| creatify-ai | w4 | Search excerpts only. CITY WEAKLY SOURCED: only a ZoomInfo profile excerpt (data aggregator) gives Mountain View; street address not recorded because the only source is an aggregator (suite '# 200'). Total from a MarTech Series release excerpt (undated). Series A date not shown. (unverified). |
| accordance | w3 | Figures from the Forbes AI 50 Brink list only; not searched further. Stage 'Seed' per Brink; round amount/date not sourced. Product not verified in this session. |
| nectar-social | w3 | Figures from the Forbes AI 50 Brink list only; not searched further. Stage 'Seed' per Brink; round amount/date not sourced. Product not verified in this session. |
| worktrace-ai | w3 | Figures from the Forbes AI 50 Brink list only; not searched further. Stage shown as '?' on Brink. Product not verified in this session. |
| midjourney | w1 | Self-funded per Forbes ($0 M venture funding). Figure from the Forbes AI 50 2026 list only. Category could be ai_app. |
| surge-ai | w2 | Forbes lists $0 M (bootstrapped, no outside funding). No search run this session for a newer outside round; list data only. |
| ambience-healthcare | w4 | Company release (scraped) states no cumulative total, so total null. Minor amount disagreements in other excerpts: Fenwick page says $234M, a LinkedIn post says $242M; company says $243M. No newer round seen in search. |
| amd | coord | Public company: funding not applicable. Address and office from OSM office node 'Advanced Micro Devices' (office=company, check_date 2026-04-21) in the local OSM extract, not a fetched page; listing status not re-sourced this session |
| anyscale | w2 | BEING ACQUIRED: anyscale.com/about shows 'Anyscale to Join Nscale.. Nscale's infrastructure and Anyscale's software deliver a full-stack AI cloud platform' (announcement at anyscale.com/press/nscale-acquires-anyscale-enhancing-its-full-stack-ai-cloud-platform); vcbeast.com (weak) says Nscale agreed to acquire it in July 2026; closing status not confirmed. No reputable source-stated total funding found (seedtable/venturebeat older figures not used). Investors from about page (logos/meta description). |
| applied-compute | w1 | ACQUISITION PENDING: WSJ reports Palo Alto Networks agreed to acquire Applied Compute in an all-stock deal valued at $4.5B (article date not in excerpt; after Nov 2026 round). Round date 2026-11-02 per aifundingtracker.com (FinSMEs posted 2026-11-04); lead Elad Gil per aifundingtracker. Builds custom open-weight models for enterprises; ai_infra (could be neo_lab). Data-provider figures seen were not used |
| arena | w1 | Company announcement at arena.ai/blog/series-b. Prior rounds: $150M Series A 2026-01-06 at $1.7B (Reuters via CNA; TechCrunch), $100M seed May 2025. No source states a cumulative total (TC article does not). City only from LinkedIn post excerpts (two posts say San Francisco-based); TC article names no city. AI evaluation platform, hence ai_infra. |
| arize-ai | w2 | Month (Feb 2025) only from vcbacked.co excerpt ('last funding was announced in February 2025') - weak. Berkeley also in PRNewswire Series B dateline 'BERKELEY, Calif.'. Search excerpts only. Data-provider figures seen were not used |
| browser-use | w2 | WEAK LOCATION: San Francisco only from capitalatlas.ai aggregator excerpt; founders came via ETH Zurich and YC W25 (TechCrunch). No source-stated total; no later round surfaced. Search excerpts only. |
| cerebras-systems | w2 | PUBLIC since 2026-05-14 (Nasdaq: CBRS) per CNBC https://www.cnbc.com/2026/05/14/cerebras-cbrs-stock-trade-nasdaq-ipo.html ('raising $5.55 billion') and company PR of 2026-05-13. No reputable source-stated pre-IPO private total found (only Forge/exa data pages, not used). Prior round: $1.1B Series G 2025-09-30 per TechCrunch 2025 list. Search excerpts only. Address from cerebras.ai/contact footer (scraped this session); IPO PR dateline also SUNNYVALE. |
| character-ai | w1 | BANKRUPTCY: Character Technologies filed for Chapter 11 in Delaware on 2026-10-12/13 to facilitate a sale of most or all assets; licensing tech to Disney for $20M (CNBC 2026-10-13 https://www.cnbc.com/2026/10/13/character-ai-chapter-11-disney-bid.html ; Reuters 2026-10-13; WSJ; The Verge). (unverified). City from Redwood City Pulse (local news) Facebook post excerpt: HQ Menlo Park plus an office in Redwood City (both San Mateo County). Data-provider figures seen were not used |
| decart | w1 | HQ Tel Aviv (Contrary Research); SF office per decart.ai/about. Date month-only on company page; SiliconANGLE coverage URL is dated 2026-05-18 (seen only as a link). 'Series C' label and investors (Nvidia new; Sequoia, Benchmark, Zeev returning) from Contrary/dealroom excerpts. Possible acquisition: Fortune 2026-08-13 reported Anthropic in talks to buy Decart for $6-7B, with a reportedly higher NVIDIA bid (secondary excerpt; outcome unknown). Data-provider figures seen were not used |
| distyl-ai | w3 | 'Series B' per TechCrunch 2025 list and Crunchbase News. City from vcnewsdaily reprint of the press-release dateline (search excerpt). No 2026 round found. Data-provider figures seen were not used |
| dyna-robotics | w4 | Release (scraped) states no cumulative total; it mentions a prior '$23.5 million seed round in March' (2025). Not summed per rules, so total null. Brands itself DYNA. No newer round seen in search (later PR Newswire items are product launches). |
| elicit | w4 | Search excerpts only. Series A post undated in excerpt (date null). Earlier round: 'Elicit Raises $9 Million and Becomes a Public Benefit Corporation' (elicit.com blog). Oakland office from elicit.com/careers (second search); Black Flag job board also lists HQ Oakland, CA. Data-provider figures seen were not used |
| ellipsis-health | w4 | Search excerpts only. No source-stated cumulative total in fetched text, so total null. No newer round seen. |
| etched | w2 | Location: etched.com homepage search excerpt 'Etched HQ. 3155 Olsen Dr. San Jose, CA 95117' (also exa.ai profile says San Jose). Round label 'Series D' from exa.ai; TechCrunch/etched.com do not name the series in excerpts. Prior: $300M Series C 2026-07-23 at $10.3B led by Sequoia (startupfortune, weak). Data-provider figures seen were not used |
| figure-ai | w4 | Series C amount: source says more than $1B committed capital. No fetched source states a cumulative total, so total null. City: figure.ai careers (search excerpt), LinkedIn excerpt ('based in San Jose, CA') and Greenhouse job board all say San Jose; the coordinator's earlier OSM node in Sunnyvale disagrees (not re-checked; no street address fetched). Wikipedia excerpt citing Business Insider (2026-05-21) says Figure 'was valued at $39 billion last year', suggesting no newer priced round as of May 2026 (pointer only). |
| flapping-airplanes | w1 | HQ city from Brink (city only, not the estimate). Last round from the TechCrunch 2026 list. Data-provider figures seen were not used |
| fundamental | w1 | Investors from the TechCrunch 2026 list. Valuation disagreement: TechCrunch list says $1.4B, Calcalist says 'raised $255 million at a $1.2 billion valuation'. Calcalist wording ('exits stealth.. armed with $255 million') suggests $255M may be the total, but no source states a cumulative total explicitly; left blank. Company release on BusinessWire 2026-02-05 (415 phone number). Search excerpts only. Builds a large tabular foundation model (could be ai_infra). |
| generalist-ai | w4 | Search excerpts only. Last round from investor boldstart.vc page, which links Bloomberg 2026-06-04 ('nvidia-backed-robotics-startup-generalist-ai-valued-at-2-billion'); date from that URL. CITY CONFLICT, weakly sourced: Instagram says HQ San Francisco; dealroom places it in the San Mateo ecosystem. Either is in the Bay Area. Data-provider figures seen were not used |
| google-deepmind | w1 | Alphabet subsidiary: funding intentionally blank. HQ London. Bay Area roles listed in Mountain View and San Francisco (Google careers job page, search excerpt); builtinsf.com also lists offices in Mountain View and San Francisco. |
| groq | w2 | Nvidia licensing/asset deal ~$20B announced 2025-12-24 per CNBC (non-exclusive license; CEO and senior leaders joined Nvidia). Post-deal entity 'Groq LLC' raised $650M (June 2026) + $350M Series A (2026-08-17) at $3.5B per TechCrunch/Bloomberg 2026-08-17. Company PR dateline San Francisco; older sources say Mountain View (hint: PO Box only). Pre-deal: $750M round 2025-09-17 at $6.9B (TechCrunch 2025 list). Search excerpts only. Data-provider figures seen were not used |
| harmonic | w1 | Reputable prior round: $100M Series B led by Kleiner Perkins at $875M, 2025-07-10 (BusinessWire, via TechCrunch 2025 list). An X post claims '$295M+ in total funding' (social, not used). Total left blank. City corroborated by job boards: Monster 'Harmonic is hiring a Research Engineer, Training & Inference job in Palo Alto, California' and Haystack (on-site, Palo Alto); beware a different company 'Harmonic Security' also hiring in Palo Alto. Data-provider figures seen were not used |
| imbue | w1 | No round after 2023 found. City from Crunchbase News article text (news, not a data figure). Company status in 2026 not checked. Data-provider figures seen were not used |
| inferact | w1 | WEAK SOURCE for city: job board simplify.jobs excerpt shows 'San Francisco' (location context truncated). Last round from the TechCrunch 2026 list; TechCrunch LinkedIn post confirms '$150M.. seed round values the newly formed startup at $800 million'. Seed is the only round seen; no stated total. |
| inflection-ai | w1 | Date year-only ('a year after its 2022 founding'); SF Examiner article date not in excerpt. LinkedIn page also says HQ Palo Alto. Company pivoted to enterprise ('empowering people and brands', inflection.ai); 2024 leadership move to Microsoft not sourced here. Category could be ai_app. Data-provider figures seen were not used |
| instinct | w3 | Verified: consumer personal AI agent (instinct.com; users text/call it and it completes tasks with its own phone number and computer), founded 2025, invite-only launch Aug 2026, 14 employees (MarketWatch). City from Tech Funding News (2026-09-29, search excerpt); a LinkedIn excerpt also says 'HQ: San Francisco'. Prior round: $350M at $2.5B (TechCrunch 2026-08-26). No stated cumulative total -> blank. TechCrunch text via search excerpt (full article text shown). |
| labelbox | w2 | Series E amount: source says more than $100M and it includes a credit facility (debt). Date: excerpt cut to '..14, 2026' (month missing; caplight page hints October 2026) - left null. Prior: $110M Series D (labelbox.com blog). Search excerpts only. Data-provider figures seen were not used |
| luma-ai | w1 | WEAK SOURCE for city: job boards only (Wellfound: all 10 open roles in Palo Alto, Nov 2026; ZipRecruiter lists Palo Alto, CA roles); lumalabs.ai/careers excerpt cut off before locations. Date from BusinessWire URL (20251119) and release (announced at U.S.-Saudi Investment Forum, Washington, D.C.). The lumalabs.ai/press URL now redirects to lumalabs.ai/news. Data-provider figures seen were not used |
| majestic-labs-ai | w2 | EE Times article dated 2026-05-28 is a feature, not the announcement; announcement date not sourced (left null). investing.com citing Bloomberg: 'Majestic was founded in 2023 and raised $100 million over the past year' - not clearly a cumulative total, so total left null. EE Times dateline may reflect reporter location; dealroom news also says 'based in Los Altos'. Search excerpts only. |
| matx | w2 | Second lead name cut off in excerpt ('Situational..'). City from matx.com/jobs excerpt. No total sourced. Search excerpts only. Data-provider figures seen were not used |
| netic | w3 | City from LinkedIn repost excerpts (also caplight/aperturetracker data sites say San Francisco). Data-provider figures seen were not used |
| nexthop-ai | w2 | WEAK LOCATION: Santa Clara only from a LinkedIn news-account post excerpt - verify. Series B date not shown in excerpts (likely early 2026; left null). Prior: $110M Series A 2025-03-25 led by Lightspeed (TC 2025 list). No source-stated total. Search excerpts only. |
| nvidia | coord | Public company: funding not applicable. Address and office from OSM building 'NVIDIA Endeavor' (description: NVIDIA's headquarters) in the local OSM extract, not a fetched page; listing status not re-sourced this session |
| palebluedot-ai | w2 | Reuters: 'Headquartered in Palo Alto'. Address from company newsroom page search excerpt (labelled Headquarters); not checked whether it is a shared/co-working building. No source-stated total. |
| pika | w4 | Search excerpts only. Series B label and Greycroft/Lightspeed from maginative.com excerpt. CITY WEAKLY SOURCED: only aggregator profiles (startups.gallery, multiples.vc) say Palo Alto; no company page fetched. No newer round seen. Data-provider figures seen were not used |
| poolside | w1 | Date from the Bloomberg URL (2026-08-20, 'Nvidia to Pay AI Startup Poolside a $6 Billion License, Newcomer Says'); WSJ article date not in excerpt. The Information: 'investing $1 billion in Poolside at a $12 billion pre-money valuation'. The $6B is a license fee (non-equity), not funding. Nvidia hiring 100+ Poolside staff may shrink the Bay team: (unverified). Earlier: Reuters 2025-10-30 'Nvidia will invest up to $1 billion' (round with >$1B commitments). Hint said HQ outside Bay, but LinkedIn company page and Wikipedia (pointer) both say HQ San Francisco; Wikipedia adds a Paris branch. Data-provider figures seen were not used |
| prime-intellect | w1 | Month (July 2026) and investors from wiki.remilia.org excerpt ('In July 2026, it raised a $130 million Series A led by Radical Ventures, with NVIDIA, Intel and Dell'); weak secondary sources (mlq.ai, wiki, LinkedIn). Earlier: $15M round led by Founders Fund (Feb 2025), $5.5M seed (2024). No stated total. HQ street address from the company's own job posting (Office Manager); Indeed listings show '501 Folsom Street, San Francisco, CA 94105' (ZIP from Indeed only). Careers page lists most roles in San Francisco (also NY, London, Berlin, remote). |
| qualified-health | w4 | Search excerpts only. No source-stated cumulative total; MobiHealthNews says it 'launched last year with $30 million in seed funding' (not summed). Other investors per MobiHealthNews: GreatPoint Ventures, Cathay Innovation, Menlo Ventures' Anthology fund, SignalFire, Flare Capital. |
| reka-ai | w1 | Company press release dateline Sunnyvale. 'Series B' label and $1B valuation from TechCrunch 2025 list (TechCrunch list). Data-provider figures seen were not used |
| rivos | w2 | ACQUIRED: Reuters 2025-09-30 'Meta intends to acquire the chip startup Rivos' https://www.reuters.com/business/meta-buy-chip-startup-rivos-ai-effort-source-says-2025-09-30/ ; hpcwire 2025-10-08 'Meta has acquired Rivos'. Walden Catalyst named as founder-backer by hpcwire. Data-provider figures seen were not used |
| rox | w3 | Round details from growthlist.co search excerpt citing PR Newswire 2026-11-11, Rox 2026-11-13 and Fortune 2026-11-11 (PR Newswire page itself not fetched; date: 'announced the round on 11 November'). Data-provider figures seen were not used |
| salient | w3 | Total left blank (startupdb figure is database data). in_bay=true rests on the weak city source - verify. Data-provider figures seen were not used |
| scale-ai | w2 | Meta amount is per Reuters' sources ('sources say'); WSJ says Scale did not disclose the size; Meta deal reportedly bought a 49% stake (largely a purchase of shares, not necessarily all primary capital). Privacy page also says 'a San Francisco-based company'. Funding from search excerpts. Data-provider figures seen were not used |
| serval | w3 | WEAK sources (deal-aggregator/social excerpts). Earlier: $47M Series A (Redpoint, Built In SF 2025-10-22), $75M Series B at $1B (pulse2: '$127 million since August'). Category ai_app (enterprise IT automation agents). Data-provider figures seen were not used |
| sesame | w1 | City SF from a LinkedIn post plus directories (startups.gallery, equityzen, multiples.vc all say San Francisco); moderately weak. Investors per TechCrunch (co-led by Sequoia and Spark). Voice AI + smart glasses; category could be neo_lab. Data-provider figures seen were not used |
| snorkel-ai | w2 | WEAK SOURCES: city from caplight.com (secondary-market data page) and an Instagram post (Redwood City); exa.ai profile says San Francisco - both Bay Area but unverified. Round date 2026-09-22 and 'Series E' label from exa.ai; amount from dealroom news citing Reuters. Leads Insight Partners/S32 appear only in multiples.vc data page (not used). Prior: $100M Series D 2025-05-29 (TC 2025 list). Data-provider figures seen were not used |
| soundhound-ai | coord | Public company: funding not applicable. Address and office from OSM building 'SoundHound, Inc.' (office=company) in the local OSM extract, not a fetched page; listing status not re-sourced this session |
| stackblitz | w3 | Weak sources only (aibase, ai.engineer excerpts; month only, Jan 2025, ~$700M valuation per Bloomberg as cited by aibase). City/address from StackBlitz Terms (8.14) and Privacy Policy (16), search excerpts; privacy policy says 'headquartered in the United States'. Data-provider figures seen were not used |
| super-micro-computer | coord | Public company: funding not applicable. Address and office from OSM building 'Supermicro Computers Inc' (office=it) in the local OSM extract, not a fetched page; listing status not re-sourced this session |
| tenstorrent | w2 | Toronto origin; Santa Clara office per BusinessWire (co-investor Innovation X release, search excerpt). Series E lead Trace Capital per Morningstar/Accesswire excerpt. No source-stated cumulative total found. Search excerpts only. |
| the-bot-company | w4 | Search excerpts only; Reuters story is sourced ('sources say'), not a company announcement. Bloomberg 2025-10-28: 'set to raise $250 million in a funding round that will value the company at more than $4 billion' (people familiar); no closed-round confirmation fetched, so not recorded. The Robot Report: launched 'with $150 million already raised' + another $150M; no source-stated total from a preferred outlet (aggregators say ~$300M-$552M, not used). Data-provider figures seen were not used |
| unconventional-ai | w1 | City from the company careers page (unconv.ai/careers, updated 2026-11-05): US roles are in Mountain View, CA (plus Tel Aviv/Caesarea, Israel). Disagreement: aggregator multiples.vc and the Playground Global job board say San Francisco. Last-round quote from TechCrunch 2025 list (TechCrunch list); Yahoo Finance (citing Bloomberg 2025-12-08) confirms $475M seed at $4.5B. No stated cumulative total. AI computer/chip hardware startup, hence ai_infra (could be neo_lab). |
| waymo | w4 | Alphabet subsidiary; external rounds only. Alphabet is majority investor and participated in the round. No fetched waymo.com/Reuters/CNBC/TechCrunch source states a cumulative external total (waymo blog scraped: none), so total left null. Date 2026-02-02 from CNBC/Bloomberg URLs (waymo blog URL shows 2026/02). CNBC: prior round was 'series C round of $5.6 billion at a $45 billion valuation'. A non-preferred blog (revenuememo.com) claims $27.3B equity + a $5B term loan in Oct 2026; not used, unverified. Address is from Waymo web terms (effective 2018-02-20); it is Google's Amphitheatre Pkwy campus address (terms spell 'Amphitheater'). |
| weka | w2 | Series E date not shown in fetched excerpts (left null). Series E includes secondary per company. Campbell also in vcnewsdaily 2022-11-15 dateline 'CAMPBELL, CA'. No 2025-2026 round surfaced. Search excerpts only. Data-provider figures seen were not used |
| writer | w3 | A LinkedIn post excerpt mentions a '$100M Series C.. led by ICONIQ' (undated, conflicts with company release; not used). No 2025-2026 round found in 2 searches. ADDRESS: contact page; same address in writer.com/legal/privacy ('Attn Writer Legal, 111 Maiden Lane, Fourth Floor, San Francisco, CA 94108') (search excerpts). Data-provider figures seen were not used |
| xai | w1 | Acquired by SpaceX (Reuters 2026-02-03, 'SpaceX acquires xAI'); site now branded SpaceXSI (x.ai). Series E also in TechCrunch 2026-01-06. City from search excerpt of x.ai/careers. Legal entity now 'SpaceX Super Intelligence LLC' with place of business at 800 W Cesar Chavez St., Austin, TX 78701 (x.ai/legal/terms-of-service excerpt); no Palo Alto street address found, so address blank. Data-provider figures seen were not used |
| you-com | w3 | Date from TechCrunch 2025 list (announced September 3). City from thesaasnews (trade site, search excerpt) - weak; verify. No stated cumulative total found. No 2026 round found. |

## Refresh 2026-12-07 (gis-steward)

One steward cycle on the owner's request ("companies and valuation, and fundings are not up to date"). The cycle card and outcome are in `DECISIONS.md` (2026-12-07). The report is in `lab/results/steward/ai_funding_refresh.md`.

**Scope.** 25 rows, taken from the fix order in `lab/results/data_quality.json`:
- the 16 rows whose total was dated before their last round;
- then the 9 largest other totals (Mistral AI, Safe Superintelligence, Nuro, Reflection AI, Skild AI, Thinking Machines Lab, Cyera, Perplexity, Cohere). Cursor was skipped because it is acquired.

**Tools and spend.**
- 48 web calls against a cap of 60: 21 WebSearch and 27 WebFetch. One fetch failed (reuters.com cannot be fetched by this tool).
- No Firecrawl calls. Only company names were used in queries.
- Search-result summaries were used only to find URLs. Every figure written to the CSV comes from a page fetched with WebFetch in this cycle.

**New columns, at the end of the CSV.**
- `valuation_usd`, `valuation_date` and `valuation_source_url`, for the row's last round.
- They are filled only when a fetched page states a **post-money** valuation for that round.

**Rules kept from the original build.**
- Rounds are never summed into a total.
- No licensed or aggregator figures are used (PitchBook, Sacra, DefiLlama, CB Insights and similar pages were seen and not used).
- A "more than X" figure is recorded as X, with a note.
- `verified` is unchanged on all 25 rows. No row met the rule for a change: Mistral AI's office city still rests on a job post.
- `stage` and `notable_investors` were not edited. Where the last round changed, the note says so.

**Notes.** Each changed row has an appended note starting "Refresh 2026-12-07 (gis-steward):". It quotes the fetched text and says what was not stated.

### What changed

| id | change | page fetched |
|-|-|-|
| anthropic | valuation $965B post-money (2026-05-28); `last_round_source_url` changed from Reuters to the company page | https://www.anthropic.com/news/series-h |
| crusoe | valuation $30.9B post-money (2026-09-17) | https://www.crusoe.ai/resources/newsroom/crusoe-announces-series-f-funding |
| dexterity | total as-of 2025-03 → 2025-03-12; valuation $1.65B post-money (per Bloomberg, not company-confirmed) | https://www.therobotreport.com/dexterity-picks-up-95m-funding-container-unloading-robots/ ; https://techcrunch.com/2025/03/11/yet-another-ai-robotics-firm-lands-major-funding-as-dexterity-closes-latest-round/ |
| nuro | total $2.3B as-of 2025-08 → 2025-08-21; round date → 2025-08-21; valuation $6B post-money; total and round now cite TechCrunch | https://techcrunch.com/2025/08/21/nvidia-is-latest-investor-to-back-av-startup-nuro-in-203m-funding-round |
| mistral-ai | new last round: Series D, €3B (TechCrunch: about $3.58B), 2026-09-08; valuation of more than €21B (about $24.39B) post-money | https://techcrunch.com/2026/09/08/mistral-raises-e3b-as-sovereign-ai-becomes-big-business/ |
| cyera | total $1.7B (Forbes) → $2.3B ("more than"), as-of 2026-06-10; new last round of $600M on 2026-06-10 | https://www.securityweek.com/cyera-raises-600-million-at-12-billion-valuation/ |
| safe-superintelligence | last round $1B (2024-09-04, company) → $2B (2025-04-12, reported by the FT; SSI did not comment) | https://techcrunch.com/2025/04/12/openai-co-founder-ilya-sutskevers-safe-superintelligence-reportedly-valued-at-32b |
| perplexity | last-round source changed from LinkedIn to TechCrunch; date 2025-09 → 2025-09-10; label "Series E" → undisclosed (no series named) | https://techcrunch.com/2025/09/10/perplexity-reportedly-raised-200m-at-20b-valuation/ |
| cohere | new last round: Series E initial close, 2026-10-29, amount not disclosed (`last_round_usd` blank) | https://lightreading.com/ai-machine-learning/cohere-wraps-initial-close-of-new-funding-round-to-fuel-sovereign-ai-efforts |
| uniphore | total as-of 2025-10 → 2025-10-22 ($870M, CMSWire) | https://www.cmswire.com/customer-experience/tech-giants-back-uniphores-260m-series-f-for-enterprise-ai-platform/ ; https://www.uniphore.com/press-releases/nvidia-amd-snowflake-databricks-invest-in-uniphores-series-f/ |
| hedra | total as-of 2025-05 → 2025-05-16 ($44M) | https://finance.yahoo.com/news/ai-video-startup-hedra-secures-105024824.html ; https://techcrunch.com/2025/05/15/hedra-the-app-used-to-make-talking-baby-podcasts-raises-32m-from-a16z |
| baseten | last round date 2026-06 → 2026-06-22 | https://www.baseten.co/blog/announcing-our-series-f/ |
| fireworks-ai | `last_round_source_url` changed from BusinessWire to the company page | https://fireworks.ai/news/fireworks-raises-1-5-billion-series-d |
| openai, databricks, cognition, sierra, fal, sambanova, ayar-labs, viz-ai, mercor, reflection-ai, skild-ai, thinking-machines-lab | notes only: what the fetched page states and does not state | see each row's note |

### Valuations stated without a pre- or post-money basis

These are recorded in notes, not in `valuation_*`. Each comes from a page fetched in this cycle.
- **Stated by the company:** Databricks $190B, Cognition $48B, Sierra $30B, Fireworks AI $17.5B, Baseten $13B, Uniphore $2.5B ("priced at"), Viz.ai $1.2B (2022).
- **Reported by the press:** Fal $16B, Cyera $12B, SambaNova $11B (per the CEO), Thinking Machines Lab $12B (company spokesperson), Reflection AI $8B, Hedra $200M.
- **Reported and not confirmed by the company:** Skild AI over $14B (Bloomberg), Perplexity $20B (The Information), SSI $32B (FT).
- **Cohere:** CAD 35.7B is what the round "would represent", in CAD, with no basis stated.

### Not found

- **No stated cumulative total after the latest round** for 13 of the 16 stale rows: OpenAI, Anthropic, Databricks, Crusoe, Cognition, Sierra, Baseten, Mercor, Fal, Fireworks AI, SambaNova, Ayar Labs and Viz.ai.
  - Their round announcements give the round only. Ayar Labs gives a 2026-only figure.
  - Under the no-summing rule, these totals stay stale.
- **OpenAI:** no fetchable preferred page on the $11B tranche (Reuters is blocked), so there is no valuation basis.
- **Mercor:** no fetchable preferred page.
- **Reflection AI:** its 2026 round appears only on aggregator pages and as reported talks.
- **Thinking Machines Lab and Perplexity:** 2026 rounds appear as talks only.
- **Cohere:** the amount at the initial close was not disclosed.

### Doubtful

- **Inconsistent `stage`:**
  - Mistral AI is `unknown`, but its round is now a Series D, which the rule maps to growth.
  - Cohere is `unknown`, but its round is now a Series E (growth).
  - Perplexity is `growth`, but its round is now unlabeled (unknown).
- **Stale `notable_investors`:** SSI and Cohere still list the investors of their earlier rounds.
- **Weaker sources:**
  - SSI and Perplexity: the last rounds are press reports, not company announcements.
  - Mistral AI: the USD figures are TechCrunch's conversions from EUR.
  - Cyera: the total and round come from SecurityWeek (trade press), with no company release fetched.
- **Dexterity:** The Robot Report does not say outright that $291M includes the March 2025 round. TechCrunch says "nearly $300 million altogether".
- **WebFetch quotes:** the quoted text comes from WebFetch, which returns a model's reading of the page. The quotes were **not** checked against the raw HTML.

## Refresh 2026-12-07 (Firecrawl provider fireround, via lab/procure/rounds.py)

- **Simile**: last_round Series A → Series B; last_round_usd 100000000 → 200000000; last_round_date 2026-02-12 → 2026-07-30; last_round_source_url https://www.indexventures.com/perspectives/life-the-universe-and-simile-leading-similes-series-a/ → https://www.simile.com/blog/series-b; valuation_usd — → 2000000000; valuation_date — → 2026-07-30; valuation_source_url — → https://www.simile.com/blog/series-b; valuation_basis — → post-money (sources: https://www.simile.com/blog/series-b, https://techcrunch.com/2026/07/30/synthetic-user-startup-simile-raises-200m-at-2b-valuation-5-months-after-100m-series-a)

## Refresh 2026-12-07 (Firecrawl provider fireround, via lab/procure/rounds.py)

- **Mercor**: valuation_usd — → 20000000000; valuation_date — → 2026-11-07; valuation_source_url — → https://www.mercor.com/blog/series-d; valuation_basis — → as reported (sources: https://www.mercor.com/blog/series-d, https://www.businesswire.com/news/home/20261110410031/en/Mercor-Raises-%24750-Million-Series-D-at-%2420-Billion-Valuation-to-Help-Enterprises-Own-Their-Intelligence)
- **Factory**: valuation_usd — → 5000000000; valuation_date — → 2026-09-15; valuation_source_url — → https://factory.com/news/5-billion-valuation; valuation_basis — → as reported (sources: https://factory.com/news/5-billion-valuation, https://www.businesswire.com/news/home/20260915284689/en/Factory-Raises-%24200-Million-at-a-%245-Billion-Valuation-to-Scale-Self-Improving-Software-Development-in-the-Enterprise)
- **Groq**: valuation_usd — → 3500000000; valuation_date — → 2026-08-17; valuation_source_url — → https://groq.com/newsroom/groq-closes-usd350-million-series-a-building-the-world-s-leading-ai-inference-cloud; valuation_basis — → as reported (sources: https://groq.com/newsroom/groq-closes-usd350-million-series-a-building-the-world-s-leading-ai-inference-cloud, https://techcrunch.com/2026/08/17/groq-raises-350m-to-fuel-its-pivot-from-ai-chips-to-neocloud)

## Valuations from notes 2026-12-07 (gis-steward, no web)

Owner's decision (2026-12-07): publish valuations whose source does not state pre- or post-money, labelled as such. No web calls were made. Every figure, date and URL below comes from this row's CSV notes, its URL columns or this log. `valuation_basis` is `as reported` unless the quoted source cites other outlets or unnamed people, which gives `reported by press (unconfirmed)`. No quote said pre- or post-money. Only the four `valuation_*` columns were edited.

- Databricks: $190B (190000000000); 2026-08-13; as reported; https://www.cnbc.com/2026/08/13/databricks-funding-round-190-billion-valuation.html
- Safe Superintelligence: $32B (32000000000); 2025-04-12; reported by press (unconfirmed), FT via TechCrunch, SSI did not comment; https://techcrunch.com/2025/04/12/openai-co-founder-ilya-sutskevers-safe-superintelligence-reportedly-valued-at-32b
- Reflection AI: $8B (8000000000); 2025-10-09; as reported; https://techcrunch.com/2025/10/09/reflection-raises-2b-to-be-americas-open-frontier-ai-lab-challenging-deepseek/
- Skild AI: $14B (14000000000, source says "more than $14 billion"); 2026-01-14; reported by press (unconfirmed), Bloomberg via TechCrunch; https://techcrunch.com/2026/01/14/robotic-software-maker-skild-ai-hits-14b-valuation/
- Thinking Machines Lab: $12B (12000000000); 2025-07-15; as reported (company spokesperson); https://techcrunch.com/2025/07/15/mira-muratis-thinking-machines-lab-is-worth-12b-in-seed-round/
- Cyera: $12B (12000000000); 2026-06-10; as reported; https://www.securityweek.com/cyera-raises-600-million-at-12-billion-valuation/
- Perplexity: $20B (20000000000); 2025-09-10; reported by press (unconfirmed), The Information via TechCrunch; https://techcrunch.com/2025/09/10/perplexity-reportedly-raised-200m-at-20b-valuation/
- SambaNova: $11B (11000000000); 2026-07-08; as reported (per the CEO; Series F first close); https://techcrunch.com/2026/07/08/sambanova-draws-1b-at-11b-valuation-in-series-f-first-close/
- Cognition: $48B (48000000000); 2026-09-08; as reported; https://techcrunch.com/2026/09/08/cognition-hits-48b-valuation-signaling-investors-believe-ai-coding-is-far-from-a-winner-take-all-market/ (the earlier May 2026 round, $25B pre-money, was not used)
- Uniphore: $2.5B (2500000000); 2025-10-22; as reported ("priced at"); https://www.uniphore.com/press-releases/nvidia-amd-snowflake-databricks-invest-in-uniphores-series-f/ (the date is the CMSWire date for the same Series F; the release's own date is not in the notes)
- Sierra: $30B (30000000000); 2026-11-23; as reported (company post: "We're raising"); https://sierra.ai/blog/series-f-30b
- Baseten: $13B (13000000000); 2026-06-22; as reported; https://www.baseten.co/blog/announcing-our-series-f/
- Wispr Flow: $2B (2000000000); 2026-08-17; as reported; https://www.reuters.com/technology/wispr-flow-valued-2-billion-latest-funding-round-2026-08-17/ (the note says "Valuation $2B" without naming its source; the row's only cited URL is this Reuters article, whose URL matches)
- Fal: $16B (16000000000); 2026-11-03; as reported; https://techcrunch.com/2026/11/03/ai-inference-startup-fal-doubles-its-valuation-to-16b-as-demand-surges/ (the earlier Series E, "$8B" in the note, was not used)
- Fireworks AI: $17.5B (17500000000); 2026-07-16; as reported; https://fireworks.ai/news/fireworks-raises-1-5-billion-series-d
- Viz.ai: $1.2B (1200000000); 2022-04-07; as reported; https://www.viz.ai/news/viz-ai-raises-100-million-in-series-d-funding (stale: 2022)
- Hedra: $200M (200000000); 2025-05-15; as reported; https://finance.yahoo.com/news/ai-video-startup-hedra-secures-105024824.html (round date; the Verdict article itself is dated 2025-05-16)
- Generalist AI: $2B (2000000000); 2026-06-04; as reported; https://boldstart.vc/companies/generalist/ (weak: the figure is the slug of a Bloomberg link seen on this investor page, in a search excerpt)
- Reka AI: $1B (1000000000); 2025-07-22; as reported; https://techcrunch.com/2026/01/19/here-are-the-49-us-ai-startups-that-have-raised-100m-or-more-in-2025/ (the date is the row's `last_round_date`; the notes give no date for the valuation)

Not filled:
- OpenAI: the CSV note quotes no valuation. The log's $852B post-money is from the March 2026 round, not the last round (the $11B tranche of 2026-11-06).
- Cohere: CAD 35.7B is in CAD, and it is what the round "would represent".
- Fundamental: two figures for the same round. The TechCrunch list gives $1.4B. Calcalist gives $1.2B, but no URL is cited for it.
- Inferact ($800M) and Poolside ($12B pre-money): no URL is cited for the quote (a TechCrunch LinkedIn post and The Information).
- Reevo ($500M): the source is a Bloomberg TV video title, with no URL.
- The Bot Company: the $4B is a round "set to raise" (people familiar), with no URL.
- Abridge and Ayar Labs: no figure is quoted.
