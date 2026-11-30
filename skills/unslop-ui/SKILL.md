---
name: unslop-ui
description: Improve the design and usability of an existing interface. Use when the user asks to unslop, polish, or redesign a screen that looks generic or has inconsistent styling, clutter, weak typography, or confusing interactions.
license: CC-BY-4.0
---

# Unslop UI

Make the interface easier to read and use. Give it a visual direction that fits the product and the people using it.

## Look at the screen

1. Open the app and try the affected interaction yourself before changing it. Use representative data and reproduce the reported conditions when possible. Capture the starting view if you can. If you only have a screenshot or a live preview, audit what you can see and identify which interactions you could verify.
2. Find the code that renders the screen and read the project's design guidance when present. Check which styles and controls are shared and where else they appear.
3. List the issues you can point to, where they happen, and what they make harder to read or do. Use the [design passes](references/design-passes.md) to catch visual problems and try the relevant interactions to catch behavior problems. If the screen already works well, report that and stop. Fix isolated issues in place. Use the full sequence when problems span several parts of the design.

## Set the direction

For a focused fix, work from the parts of the current design that hold up well. For a broader redesign, state who the screen is for, what they need to do, and how the design should feel. Draw the palette, type, and imagery from the product's brand or subject. Identify the content that deserves emphasis and one distinctive detail if it fits. Compare options in a small preview when the choice is hard to judge in prose. Confirm a major direction change when the user has left that decision open.

## Make the changes

- Use the relevant [design passes](references/design-passes.md). For a full pass, work through spacing, color, icons, copy, typography, layout, details, visuals, and motion in that order.
- Reuse established styles and controls where they serve the screen. If the product has no design system, choose a few reusable defaults for type, spacing, color, and controls, starting from existing patterns that work. Apply them to the screens in scope. Fix recurring problems in the shared styles or components.
- Preserve business rules and required information. Make it clear which records, selections, or areas an action affects. Flag changes that depend on new API behavior, data, permissions, or server rules before expanding the scope.
- Match the user's request. An audit or proposal calls for findings and direction. An implementation request calls for changes and verification.

## Check it in the app

- Repeat the affected steps. Check the states the change touches, such as hover, keyboard focus, selection, disabled controls, loading, success, and errors. Where you changed a shared style or control, check its other affected uses.
- Compare before and after with matching data, state, theme, and viewport. Include a phone view when the mobile layout changes. Use a short recording or trace when a jump, flash, or transition is the issue. Use a staged before-and-after video when the user asks for a showcase.
- Report what changed, how to see it, and what you verified. If the app or a state was unavailable, name the gap and describe the evidence you could inspect.

## Attribution

Adapted from [Unslop by Damir Sokolovsky](https://github.com/heydamir/unslop), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This adaptation keeps the visual audit, direction, and design passes and adds guidance for shared styles, interaction checks, and before-and-after evidence in a working app.
