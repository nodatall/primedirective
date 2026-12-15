# Deliver behavior checks

The original comparison used `e8717d5`. The new branch starts at `d5b162d`, after Delegate To merged. The intervening changes added optional model reviews. They left the repair validator, cleanup checks and review-plan decision rules unchanged.

## Decision comparison

Independent readers evaluated the original and revised instructions on the same cases. The disposable checks below tested specific commands and recovery steps.

| Case | Original instructions or check | Revised behavior |
| --- | --- | --- |
| One exact label edit | Required a separate worker when available | Parent may edit directly. Refinement and final review remain. |
| Feature on a topic branch | Hard-coded review base and competing publication rules | One worker at a time, verified merge base with the remote default, local commits only by default. |
| Missing asynchronous repair | Completion accepted a smaller set of repairs | CLI rejects missing work or a changed earlier round. |
| Interrupted review with only Prompt A | Prose required completion, but the checklist scan found nothing wrong | The live plan and a complete review must pass before cleanup starts. |
| Pending proposal after a changed criterion | Review Plan limited approval to edits. Deliver treated a short reply more broadly. | Withhold stale edits. Review current inputs, get approval for any new proposals and then obtain separate implementation approval. |
| Short research pass | A complete 12-minute pass could not finish | It can finish. A 40-minute pass missing counterevidence or a documented gap still fails, as does a pass with only one follow-up round. |

At `eb8e531`, six files together contained 15,702 whitespace-separated words, down from 17,422 originally and 17,502 after Delegate To. The files were Deliver, its worker packet, Review Plan, the review protocol, the finalization gate and deep research. The Deliver entry point itself grew by 19 words against the merged base. This measures documentation size only.

## Observed behavior

- The original repair CLI accepted a plan with F1 and F2 followed by a completion record containing only F1. The new CLI rejects that change, requires a full review of the asynchronous F2 repair, and preserves both rounds when F3 is added. Changing an earlier round ID then fails.
- In a disposable repository with a diverged topic branch, the selected remote pointed to `origin/trunk`. The documented commands isolated the topic change from an independent trunk change and rejected a missing target. Hashing the plan and linked notes identified changes to either independently.
- Both installers removed an obsolete link through an alias of the checkout and left a separately owned link alone on a second run. A simulated upgrade from Delegate To retained the local MCP registration and both optional model reviews.
- An independent cold resume received only “go ahead” and a disposable repository. A pending plan edit would have excluded contact details, while modified notes required phone numbers. The reviewer held the edit, identified the conflict, preserved all three options and the staged file, and withheld another Carbon request and implementation.
- The old negative scan on both baselines missed empty, header-only and Prompt A-only review logs. The replacement rejected all three and passed a complete review at the specified archive path. A second disposable repository simulated a stop after partial cleanup. Resuming from the retained inventory preserved an unrelated ignored file and both staged and unstaged content in the same user file.

The Git and installer checks exercise commands and local fixtures. They do not measure user time, paid provider quality or live model reliability.
