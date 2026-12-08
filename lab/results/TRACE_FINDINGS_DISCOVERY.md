# C08 discovery: what the traces show (trace analyst agent)

[← way2bay](../../README.md) · [Lab](../README.md) · [All results](../RESULTS.md) · [Discovery study](../DISCOVERY.md) <!-- nav -->













Written by the trace analyst agent (deepseek/deepseek-v4.1-flash-1017, LangChain create_agent with local read-only tools over the traces) after 35 tool calls; $0.0389, 75 s. Every finding cites task ids; 0 finding(s) without evidence in the runs were dropped. The numbers are in ANALYSIS_DISCOVERY.md; these are the agent's reading of the process, to be checked against it.

## 1. The memory arm does not answer at default budget, and when it is given room it answers fluently from priors: it emits no tool calls, reasons until the length stop, and returns nothing (or, with t32k, a full set of picks that are mostly invented real-world-sounding landmarks). The invented picks carry the richest 'why' prose of any arm — hour-by-hour stories about plazas that do not exist in the graph.

- **Arms:** discover-memory, discover-memory~t32k · **models:** qwen_qwen4-35b-a3b, nvidia_nemotron-3.5-lightning, thinkingmachines_inkling-2-mini
- **How often:** 6 memory runs read closely, 6/6 stopped on 'length' with 0 tool calls and 0 picks; 4 memory~t32k runs read, 4/4 answered with 6-12 of their picks invented or wrong_kind (e.g. 3 of 4 invented in disc-p0-meet)
- **Evidence:** `disc-p5-meet`, `disc-p2-outing`, `disc-p0-way_home`, `disc-p2-way_home`, `disc-p6-way_home`, `disc-p0-meet`, `disc-p3-meet`
- **Why it matters:** 'No tools' does not produce caution, it produces confidence. Compare the arms at equal token budget and memory looks like an empty arm; give it budget and you see the real failure mode — fabrication phrased as specific, hour-by-hour local knowledge (San Francisco Public Library – Main Branch 'outdoor used-book shelves', Cunningham Marsh boardwalks, Courthouse Square). So the memory arm's zero pass score is partly a budget artifact and partly the purest sample of prior-driven invention, and the narrative richness of a pick is not evidence that it was grounded.

## 2. The one-hop graph arm reasons about constraints correctly (reach from both ends, intersect, then per-kind neighbor queries) but pays one call per hop: it enumerates cafe / grocery / park / historic one call at a time and frequently runs out of turns before writing an answer. The same arm on the same task succeeds when its longer-budget variant is used.

- **Arms:** discover-graph, discover-graph~c28 · **models:** nvidia_nemotron-3.5-lightning, qwen_qwen4-35b-a3b, thinkingmachines_inkling-2-mini
- **How often:** 5 of 9 graph traces read ended in turn_limit/length with zero picks (qwen disc-p5-meet 53 calls; nemotron disc-p3-meet 14, disc-p0-way_home 14; inkling disc-p0-way_home 52, disc-p1-meet 37, disc-p3-meet 41). disc-p3-meet and disc-p0-way_home were answered by graph~c28 in 12 and 16 calls.
- **Evidence:** `disc-p3-meet`, `disc-p0-way_home`, `disc-p5-meet`, `disc-p1-meet`
- **Why it matters:** Structure here is correct but serial: it makes each fact cost a turn, so the graph arm's pass rate measures turn budget as much as method. Its failures are not wrong picks but silence, concentrated on meet tasks where the answer needs two origin sets intersected and several kinds screened. When it does finish, its picks are grounded and well-scoped — the opposite trade-off from search.

## 3. The search arm anchors every useful query on a station the person named and trusts semantic relevance over the travel constraint: it surfaces the perfect literal answer that sits on the wrong line, or the wrong instance of the right name, or the home-station place the person already knows.

- **Arms:** discover-search, discover-search~c24 · **models:** qwen_qwen4-35b-a3b, nvidia_nemotron-3.5-lightning
- **How often:** qwen search: 19 off_request and 15 wrong_kind of 103 picks across 25 tasks (vs 2 off_request of 104 for graph, 8 of 120 for program); 4 of 5 picks off_request/wrong_kind in disc-p0-way_home; 4 of 4 lookup in nemotron disc-p4-meet
- **Evidence:** `disc-p1-way_home`, `disc-p0-way_home`, `disc-p5-meet`, `disc-p2-way_home`, `disc-p4-meet`, `disc-p3-meet`
- **Why it matters:** Search is the arm that best hears the request and worst respects the map. The Crucible ('watch someone making something' — a metal shop, but not on the Fruitvale-Rockridge line, disc-p1-way_home), 'El Camino Real at Belmont' vs the Colma instance the graph arms found (disc-p0-way_home), 'Dolores Park Cafe' for a request about a block's mood (disc-p2-way_home). It also answers with the literal-request obvious picks that the checker marks lookup. This is the cost of structure-free grounding: relevance without a constraint engine collapses to the famous thing near the station you typed.

## 4. Station-anchored queries without an anchor are useless and get dropped: an unanchored search returned 1020 results and the agent silently ignored it, then went back to named-station queries. Search's geographic footprint is therefore just the named stations (usually the home station or one other), which is exactly where the person already knows the ground.

- **Arms:** discover-search, discover-graph~c28 · **models:** qwen_qwen4-35b-a3b, nvidia_nemotron-3.5-lightning
- **How often:** 1 clear unanchored-query-and-ignore case (qwen disc-p5-meet, 'public bookcase little free library' -> 1020 results, unused); 4 of 4 picks from a single station in several search runs (disc-p5-meet, nemotron disc-p4-meet, disc-p2-way_home search~c24 which includes the home Balboa Park as off_request); 3 'known' picks for graph~c28 in disc-p2-way_home, all at Glen Park, the home station
- **Evidence:** `disc-p5-meet`, `disc-p2-way_home`, `disc-p0-meet`, `disc-p6-way_home`
- **Why it matters:** It shows where 'structure' actually enters discovery: not in retrieving candidates but in bounding them. Arms that ground on one named station return the known/lookup core; the picks marked known in this experiment came from exactly that behaviour. If the goal is places the person does not already know, a single-anchor search is structurally the wrong shape.

## 5. The program arms converge on a stable operator grammar (reach|route > near > long_tail/match > exclude > diversify > rank > limit) and get a complete, mostly-discovered answer in very few calls; the loop arms shortcut the geography with a 'from/from' station assertion and 2-3 operator programs, which is why their answers read well but cluster on the stations the person named and skip the 'already know' exclusion unless written out.

- **Arms:** discover-program, discover-program2, discover-loop, discover-loop2 · **models:** qwen_qwen4-35b-a3b, nvidia_nemotron-3.5-lightning
- **How often:** nemotron program: 24 of 25 tasks open with reach|route and 21 of 25 end in long_tail>exclude>diversify>limit; nemotron loop: 19 of 25 tasks use programs of 2 operators (route>near / reach>near) and most never call exclude or limit. qwen loop used invented 'from>from>near' chains in 6 of 25 tasks; program answer counts were small (3 calls in disc-p0-way_home, 8 in disc-p1-way_home) where graph needed 17-30
- **Evidence:** `disc-p2-outing`, `disc-p0-way_home`, `disc-p1-way_home`, `disc-p5-meet`, `disc-p6-way_home`
- **Why it matters:** The program is where the graph pays off: same underlying data, but the constraint sequence is checked in one call instead of ten. The loop's shortcut is the tell — when an arm writes 'from Station A, from Station B' it has moved the travel check out of the engine and into prose ('19 minutes for your friend, 2 for you'). That is efficient and often right, but it is why loop answers are geographically lazy and why its ride-time arithmetic appears in the 'why' text rather than in a filter.

## 6. Iteration does not test hypotheses so much as retry with a different vocabulary or kind set. When a pass returns little or nothing, the next program changes the kind list or the match words, not the structure; the first pass usually decides the answer and later passes fill slots.

- **Arms:** discover-loop, discover-loop2 · **models:** qwen_qwen4-35b-a3b, nvidia_nemotron-3.5-lightning
- **How often:** qwen disc-p5-meet: H1 midpoint Oakland -> 7 results, 'H1 is clearly the winner', then 4 more programs to patch kinds; disc-p6-way_home loop2: match words ['slope','creek',...] -> 0 results, retried ['oak','canyon','gorge','brook',...] -> 3; disc-p8-outing loop: 12 programs, never a wetland. nemotron loop repeats near-identical programs: disc-p6-meet route>near x3, disc-p7-meet reach x4, disc-p5-way_home route>near x3
- **Evidence:** `disc-p5-meet`, `disc-p6-way_home`, `disc-p8-outing`, `disc-p1-way_home`, `disc-p6-meet`, `disc-p7-meet`
- **Why it matters:** This is the answer to 'does the hypothesis loop discover more?' — mostly it diversifies the justification, not the search space. Where it does help is coverage of the 5 slots: loop2 finds names the other arms miss (Guadalupe River Park, Cahill Park, Oakland Photo Workshop, Marcus Books), but qwen loop2 also raises wrong_kind from 15 to 21 while discovered stays at 88 and passes move only 21->22. Extra passes add picks faster than they add good picks.

## 7. Errors are repaired by adding, not subtracting, and capped tool output is misread as a property of the world. An error on one operator triggers a wholesale rewrite (sometimes changing what the person asked for); a short result triggers another exclude; a truncated list is interpreted as 'the graph only reaches 19 minutes' or 'the far results got cut', and the agent then plans around a limit that does not exist.

- **Arms:** discover-program, discover-program2, discover-loop, discover-loop2 · **models:** qwen_qwen4-35b-a3b, nvidia_nemotron-3.5-lightning
- **How often:** disc-p8-outing program2: 12 stacked 'exclude' operators then two errored programs and turn_limit; disc-p1-way_home loop: 'exclude needs names or near_station' -> plan abandoned, kinds drifted from art_shop/hackerspace to artwork/historic/community_garden; disc-p1-meet loop: 'near starts from stations' -> fixed by prepending route, but then passed a route from Rockridge plus from=['Lake Merritt'] and got 137 results across the whole route, noticed ('That's odd') and answered anyway; truncation misread in 2 of 2 disc-p8-outing traces
- **Evidence:** `disc-p8-outing`, `disc-p1-way_home`, `disc-p1-meet`, `disc-p5-way_home`, `disc-p6-way_home`
- **Why it matters:** This is the concrete repair loop that produces bad answers without bad reasoning: the agent sees an error, patches locally, and never checks that the patched program still means the request. The 'That's odd' case is the sharpest — the agent detected a scoping mismatch and proceeded, because nothing in the loop forces a cheap re-check. Any judged harness should treat 'model noticed the anomaly and answered anyway' as a distinct, countable event.

## 8. Invention survives in tool-grounded arms, and the same invented name shows up in two different arms of the same task. The tool constrains what is returned, not what the model puts in the final 3-5 slots.

- **Arms:** discover-graph, discover-graph~c28, discover-loop · **models:** nvidia_nemotron-3.5-lightning
- **How often:** 2 of 2 tasks checked: 'Olympus Cafe & Bakery' invented in both graph and loop for disc-p4-meet (and 'The Bean Scene Cafe' in graph~c28); nemotron graph's 4 invented picks overall vs graph~c28's 5 with 17 more discovered
- **Evidence:** `disc-p4-meet`, `disc-p0-meet`
- **Why it matters:** It breaks the assumption that invented places are a memory-arm problem. Once the model has a pool, it still writes a familiar-sounding cafe to complete the pair 'eat, then sit in the park'. Invention is a slot-completion behaviour, so it should be measured per pick position and per arm, not per capability.

## 9. What gets discovered is strikingly arm-independent: the same 4-6 names recur across arms and models for a task, and what varies is status (lookup vs discovered vs known) and whether an answer is emitted at all. Where structure visibly changes the result is when the kind vocabulary has no word for the request (seasonal wetland, slough) — then every arm substitutes park/viewpoint and the picks converge on the nearest few bay-edge parks.

- **Arms:** discover-graph, discover-program, discover-loop, discover-loop2, discover-search · **models:** all
- **How often:** 4 tasks compared across 5-7 arms: 4-6 shared names per task (Morse's Corners / Historic El Camino Real / Geneva Community Garden / Tanforan Memorial; Wolfe Pack / Pro Arts / Oakstop; Grove Shafter / Greg Brown / 43rd-44th; Little River Park / Bayside Park). disc-p8-outing: 12 loop programs and 16 program2 calls, all arms landed on Little River Park and Bayside Park
- **Evidence:** `disc-p0-way_home`, `disc-p1-way_home`, `disc-p6-way_home`, `disc-p8-outing`
- **Why it matters:** For the core question, structure mostly decides whether a good candidate reaches the answer sheet, and how it is worded, more than which candidate exists. The one clean exception is vocabulary: when the request has no matching kind, no amount of hypothesis iteration invents one, and the loop degrades into word-matching ('match' on salt/creek/pond returned a restaurant, Timber & Salt). So structure helps when the constraint is expressible in the operator algebra (radius, route, walk, long_tail, diversify) and does nothing when the semantic category is missing.

## Open questions

- Is the memory arm's zero pass an artifact? All six default-budget memory traces stop on 'length' with 0 picks and 0 calls, while memory~t32k answers. If arms are being compared at equal token budget, the memory comparison is between an arm that cannot speak and arms that can; if the budget is the intended constraint, then reasoning length itself is a discovered failure mode that deserves its own status.
- Why does a bigger budget flip the graph arm from silence to answers on the same task (disc-p3-meet, disc-p0-way_home)? Is the ~c28/~c24/~t32k difference max-tokens-per-turn (fewer turns needed) or a higher turn cap? The answer changes whether 'graph needs many calls' is a method fact or a configuration fact.
- How does the checker assign lookup vs discovered, and is it arm-sensitive? Names such as Greg Brown Mini-Park, Grove Shafter Park and Aerostat Park appear as discovered in one arm and lookup in another for the same task, and graph~c28's three 'known' picks in disc-p2-way_home are simply the closest parks to the home station — is 'known' purely a distance rule from home?
- What exactly does the 'match' operator match against — names only, or descriptions too? 'Timber & Salt' satisfying a wetland word list suggests names, which makes the loop's vocabulary guessing (slope/creek -> oak/canyon/gorge) a lexical lottery rather than evidence gathering.
- How do route and near compose? In disc-p1-meet the near step was given from=['Lake Merritt BART'] after a Rockridge->Lake Merritt route and returned 137 places tagged with the route's other stations; if near silently inherits the route's station frame, agents that pass both are unknowingly searching the wrong geography.
- Do 'exclude' semantics match what the agents assume? disc-p2-outing's program arm decided the exclude 'didn't filter out the Glen Park ones ... I can just exclude them manually', and disc-p6-way_home's loop2 agonised over 10.1 minutes versus the 10-minute known radius. A short spec of the boundary and of the excluded object (walk distance vs station) would remove a recurring detour.
- Does the requirement to return 3-5 picks force wrong_kind? loop2 gains no discovered places over loop (88 vs 88) but 6 more wrong_kind; if the slot count were elastic, would the extra passes start skipping weak picks instead of widening the kind net?
- Would an explicit intersect/two-origin operator remove the loop's 'from, from, from' shortcut and the graph arm's turn exhaustion on meet tasks, which are where both arms fail most? That is the single structural change the traces most directly recommend.
