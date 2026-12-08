"""The dimensions a way2bay-Bench task can vary along, and the quality scales it is rated on: one definition, used by the
task auditor (lab/agents/evaluator/task_audit.py), the coverage report (lab/evals/audit_tasks.py) and the task writers.

Why dimensions: a benchmark that only varies place names measures one skill many times. Each family should spread over
what spatial work really asks for (operations, constraints, people, time, scale, answer forms) so that a pass rate means
something beyond one template. Sources for the idea of auditing a benchmark's tasks, not only its models: BetterBench,
Reuel et al. 2024 (unverified); TourismQA (POI questions from real travellers' posts; read the dataset table only);
TravelPlanner, Xie et al. 2024 (read: hard and commonsense constraints); tau-bench, Yao et al. 2024 (read: realistic
users, pass^k).
"""
from __future__ import annotations

DIMENSIONS = {
    "operation": {
        "about": "the main spatial or reasoning operation the task needs",
        "values": {
            "locate": "find where something is, or what is at a place",
            "nearest": "the nearest thing of a kind to a place",
            "measure": "a distance, a walking or riding time, a direction",
            "contain": "which area (neighborhood, city, tract) contains a place",
            "reach": "everything reachable within a time or distance (an isochrone)",
            "route": "how to get from one place to another, and through where",
            "join_buffer": "things of one layer within a distance of another layer's things",
            "aggregate": "counts, densities, medians or shares over areas",
            "compare_groups": "compare two groups of areas or places on a measure",
            "correlate": "whether two measures rise together across areas",
            "rank_constrained": "the best option by one measure among those meeting several limits",
            "tradeoff": "choose or list options that trade off several objectives (Pareto)",
            "plan_sequence": "an ordered plan: a walk, a day, a routine",
            "coordinate_people": "a choice that must work for several people (meet halfway, fairness)",
            "explore": "find what a person would value but did not name (discovery)",
            "recall_history": "use what the person did or said in earlier sessions",
            "change_time": "what changed, opened, was funded or recorded in a period",
            "abstain": "the data cannot answer; the right move is to say so",
        },
    },
    "constraints": {"about": "how many hard limits the answer must satisfy",
                    "values": {"none": "no limit", "one": "one limit", "two_three": "two or three limits", "four_plus": "four or more"}},
    "persona": {"about": "how much the task depends on who is asking",
                "values": {"none": "anyone would get the same answer", "stated": "uses facts the person states (home, budget, limits)",
                           "inferred": "the right answer depends on preferences the person implies but does not list"}},
    "answer_form": {"about": "what a correct answer looks like",
                    "values": {"fact": "a name or yes/no", "number": "a number", "set": "a set of things", "ranked": "a ranked list",
                               "plan": "an ordered plan", "frontier": "every reasonable option under a trade-off",
                               "open": "an open answer judged for quality (e.g. discoveries)"}},
    "specification": {"about": "how completely the task states what it needs",
                      "values": {"full": "every definition stated or obvious",
                                 "underspecified": "a reasonable assumption must be made and said",
                                 "unanswerable": "the data cannot answer it"}},
    "time": {"about": "whether time matters",
             "values": {"static": "time does not matter", "time_of_day": "time of day or day of week matters",
                        "dated": "a date or period matters (freshness, history)"}},
    "scale": {"about": "the spatial extent the task covers",
              "values": {"walk": "a few blocks, within a walk", "neighborhood": "one neighborhood or station area",
                         "city": "one city", "region": "several cities or the whole Bay"}},
    "layers": {"about": "how many of the map's data layers the answer needs",
               "values": {"one": "one layer", "two": "two layers", "three_plus": "three or more"}},
    "people": {"about": "how many people the answer must serve", "values": {"one": "one person", "several": "two or more"}},
    "stakes": {"about": "what the answer is for",
               "values": {"curiosity": "curiosity or a free afternoon", "everyday": "an everyday errand or routine",
                          "major": "a major decision (where to live, a job, a long commute)"}},
}

SCALES = {
    "need": ("Would a real person in this situation need this answer?",
             {5: "a common, concrete need; the situation is clear and plausible", 3: "plausible, but the need is thin or artificial",
              1: "a quiz question; nobody needs this answer"}),
    "voice": ("Does it read like something a person would say or type?",
              {5: "natural words a person would use", 3: "understandable but stiff, spec-like or padded with definitions",
               1: "a template or a form; no person talks like this"}),
    "clarity": ("Is there exactly one correct answer, or a clear way to check one?",
                {5: "unambiguous; every term defined or obvious", 3: "checkable after one reasonable assumption",
                 1: "ambiguous; several answers could be right"}),
    "value": ("Would the answer change what the person does next?",
              {5: "directly decides an action", 3: "useful background", 1: "trivia; changes nothing"}),
}


def describe() -> str:
    """The taxonomy and the scales as text, for prompts."""
    L = ["Dimensions (label each task with exactly one value per dimension):"]
    for d, spec in DIMENSIONS.items():
        L.append(f"- {d} ({spec['about']}): " + "; ".join(f"{k} = {v}" for k, v in spec["values"].items()))
    L.append("")
    L.append("Scales (1-5, use the anchors):")
    for s, (q, anchors) in SCALES.items():
        L.append(f"- {s}: {q} " + "; ".join(f"{k} = {v}" for k, v in anchors.items()))
    return "\n".join(L)
