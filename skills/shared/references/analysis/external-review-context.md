# External Review Context

Inspect the repository locally before selecting evidence for an external reviewer.

Prefer curated context for narrow implementation plans and filtered whole-repo context only when the repo is small or the question is broad, architectural, product-level, or cross-cutting.

Include enough context for a fresh model to reason without the local workspace:

- concise project briefing and current goal
- relevant repo map and validation commands
- entrypoints, config, public interfaces, representative tests, and the failing or controversial flow
- constraints, non-goals, and what output is needed

Do not include generated/vendor/build output, secrets, `.env` files, private keys, binary assets unless specifically relevant, or unrelated large fixtures.

For a Deliver plan review, include the current execution plan and the relevant implementation notes it links. Include relevant applied research findings where they affect the decision. Expose only the material authorized for the selected review.
