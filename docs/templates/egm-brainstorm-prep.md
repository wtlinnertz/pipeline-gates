# EGM brainstorm prep

Fill this in before you run `/egm:egm-brainstorm`, in your own words. EGM asks
open-ended questions on purpose and won't offer answers; this sheet is where your
answers come from. Don't ask an AI to fill it in: an agent's answers here would
anchor the design on its framing, which is what EGM is built to avoid.

Save your copy as `docs/designs/<feature>-prep.md` and keep it with the design.

## The six questions EGM's brainstorm asks first

1. **What specific problem, bottleneck or pain point does this solve?**

2. **Who or what consumes it, under what SLAs or invariants?**

3. **What are the hard, non-negotiable constraints?** (platform, language, data, compliance)

4. **What are the edge cases, and what is explicitly out of scope?**

5. **How is this handled today, and why doesn't that work?**

6. **How will success be measured?**

## Follow-ups it often asks

- Defaults: what happens when optional inputs are missing?
- Duplicates and repeats: what happens when the same thing is submitted twice?
- Lifecycle: what happens to data when it expires, is deleted, or is replaced?
- Access: who can use it, and how are they identified?
- Scale: expected volume, latency, and number of instances.
- Security: what must never happen, even once?

## At the readiness gate

EGM summarises its working hypothesis in 2-3 sentences and asks how to proceed.
Choose "Review with Goldfishes" only if the summary matches your answers above;
otherwise choose "Clarify" and say what's off.
