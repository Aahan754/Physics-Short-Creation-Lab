# Free, credit-aware Google Flow bridge

## What this is

Google Flow has no published public API. This bridge does not use an API key,
private endpoints, browser cookies, or automated Google sign-in. It prepares
short, shot-specific prompts and a credit plan, then assembles clips you
manually download from Flow.

Google currently documents 50 Flow credits per day for non-subscribers. Costs
depend on model, resolution, and duration; verify the live estimate in Flow
before every generation:
- https://support.google.com/flow/answer/16526234
- https://support.google.com/flow/answer/16352836
- https://support.google.com/flow/answer/16353333

## Credit strategy

The default profile is **Veo 3.1 Lite at 720p**:
- For non-Ultra users, Google currently lists 10 credits per generation.
- It supports 4s, 6s, and 8s clips.
- Ingredients/References-to-Video is currently listed as 8 seconds only.
- Five 8-second reference-led shots fit within the 50-credit daily allowance.

Alternative profiles:
- \`omni_flash_1_2_360p\`: 1 credit/second, 3–10 seconds. Lowest credit use, but visibly softer output.
- \`omni_flash_1_2_720p\`: 3 credits/second, 3–10 seconds. Higher resolution, faster credit burn.

The bridge defaults to Veo 3.1 Lite 720p because character consistency and
usable resolution matter more than maximizing raw seconds. For a zero-cost
preview or longer rough sequence, explicitly select Omni 360p. Google can
change prices and eligibility, so the in-product estimate always wins.

**Prompt length is not what Google bills for video generations.** The prompt
writer is concise to reduce ambiguity and conflicting instructions; credits
are charged per generation according to the selected model, resolution, and
duration. The generated \`credit_plan.json\` is an estimate, not a reservation
or a connection to your live Flow balance. The estimate covers video generations only; it excludes any separately charged reference-image creation. Reuse an existing approved character image when possible, and check the displayed image-generation price before creating a new one.