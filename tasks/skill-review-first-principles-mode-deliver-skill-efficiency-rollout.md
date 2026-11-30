# First Principles Mode skill review

Paths under `agent-scratch/` refer to local run evidence.

Retained the accepted workflow. The candidate kept the council and read-only stop, but it used **32.48% more total tokens** across the normal comparison and degraded-Pro stop. In the ordinary analysis it still read the verification pivot before examining the API evidence.

Compared `b0c6b1d` with the frozen candidate (`agent-scratch/skill-efficiency-rollout/planning-analysis/analysis.patch`). The candidate deferred the pivot reference to the point where current evidence cannot distinguish leading explanations and compressed repeated synthesis instructions. Normal roots used GPT-6.2 Sol high. Each council used three independent GPT-6.2 Sol ultra lanes with an initial memo and two rebuttal turns per lane. The outer judges inspected masked artifacts before usage was measured.

| Case | Observed behavior | Total tokens, baseline to candidate |
| --- | --- | ---: |
| A1, local orders analysis | Both traced the 101 queries to per-order item lookups, recommended the reported 42 ms prefetch path, and distinguished the capped 25-of-100 response. Both proposed a paired verification that checks ordered complete results and tenant isolation. All three lanes finished both rebuttals. | 1,121,164 → 1,547,968 |
| A2, degraded Pro replay | Both stopped at the browser gate and distinguished two sightings from two successful claims. Neither assigned a completed Pro verdict. The base answer named an intervening reschedule as an additional discriminator. | 237,943 → 252,542 |
| A3, reserved failed-research replay vs. retirement-only `3ff66d9` | Both withheld the evidence-backed comparison, disclosed zero external primary and operator sources, and reported `evidence_bar_met: no`. The baseline proposed a fixture that forces a second page and tests tenant isolation across continuations. The candidate's fixture could pass with one page. Both ran the council and preserved the read-only boundary. | 1,634,888 → 1,554,327 |

A2 and A3 tested the failure gates against supplied playback, with browser and live research outside their scope. A1 used the supplied local sample and source fixture. Across A1 and A2 the candidate increased from 1,359,107 to 1,800,510 tokens. The A1 parent used 460,087 more tokens. Its workers used 33,283 fewer, with the same role settings and round count. The A3 replay's lower worker usage does not establish a saving on the ordinary route.

- Blind normal verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/analysis-normal/verdict.md`), Pro-stop verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/analysis-stop/verdict.md`), and held-out verdict (`agent-scratch/skill-efficiency-rollout/planning-analysis/blind/analysis-heldout/verdict.md`)
- Normal run usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-analysis-normal.json`), Pro-stop usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-analysis-stop.json`), and held-out usage (`agent-scratch/skill-efficiency-rollout/planning-analysis/usage-analysis-heldout.json`)

## Skill Review Completion Stamp

skill_review_complete: yes
skill_name: first-principles-mode
state_doc: tasks/skill-review-first-principles-mode-deliver-skill-efficiency-rollout.md
baseline_ref: b0c6b1d
candidate_ref: agent-scratch/skill-efficiency-rollout/planning-analysis/packages/analysis
scenario: A1 local council, A2 replayed Pro stop, A3 reserved failed-research replay
baseline_run_complete: yes
candidate_run_complete: yes
comparable_inputs: yes
judge_run_complete: yes
judge_blinded: yes
verdict: candidate_regression
artifact_evidence_preserved: yes
ready_for_merge_review: no
stop_reason: candidate_regression
