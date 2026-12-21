# Original 3D Stickman Character Bible

## Visual target

Create an original cast that preserves the reference's readable stickman silhouette: oversized smooth rounded heads, very slim torsos, thin clearly separated limbs, simple expressive faces, and instantly identifiable clothing/accessories. The default implementation is an articulated 2.5D graphic puppet: shallow independent head/face/body/limb pieces staged in a real 3D environment. The legacy full-3D implementation remains available for controlled comparison. The finish is cinematic; the anatomy remains graphic and deliberately simple. Never drift into anime, realistic human proportions, or generic toy/chibi bodies.

## Lead: Milo

- **Silhouette:** head is about 42% of total standing height; torso is a narrow rounded hoodie shape; upper/lower limbs are slim capsule forms with visible elbows and knees.
- **Face:** warm matte skin, large dark oval eyes, simple curved mouth, separate movable brows. Expressions read at phone size.
- **Signature:** deep charcoal side-swept hair cap with one curved front lock; teal hoodie with a small warm-orange zipper/pocket detail; dark tapered trousers; off-white trainers; one orange wrist band.
- **Palette:** teal, charcoal, warm skin, cream, and a small orange accent. Keep these colors stable across every episode.
- **Acting:** head leads attention; eyes/brows anticipate the action; shoulders and hands communicate intention; torso follows; feet settle last. Use anticipation, clear silhouettes, follow-through, overshoot, and a brief held reaction.
- **Personality:** curious, impulsive, funny, confident enough to try an experiment, and visibly surprised when reality disagrees.

## Supporting character: Nova

- **Silhouette:** same stickman proportions and face language, not a different species or body style.
- **Signature:** violet short bob/rounded hair shape, mustard-yellow jacket, dark trousers, cream shoes, cyan hair clip.
- **Role:** skeptical friend who asks the audience's question, reacts to failed predictions, and helps compare experiments.
- **Palette and costume remain locked between scenes and episodes.**

## Rig specification

Use a reusable hierarchy with root, torso, head, left/right shoulder, elbow, wrist, hip, knee, and ankle controls. Geometry is parented to controls with transforms preserved. The head, brows, eyes, mouth, hands, and feet must be independently addressable. The 2.5D puppet keeps each facial feature and limb segment separate so expressions and acting can be keyed independently. Expose high-level actions (idle, walk, run, jump, fall, stumble, push, pull, throw, catch, brace, point, think, celebrate) that blend rather than snapping between unrelated poses.

## Animation quality rules

1. Anticipate before a jump, throw, catch, collision, or reveal.
2. Show weight: feet plant, knees compress, torso lags, then settles.
3. Use overlapping action; head, arms, torso, and legs should not move in lockstep.
4. Add secondary motion only when motivated (hood strings, hair lock, wrist band, loose props).
5. Keep gestures readable in silhouette; avoid hands hiding the face or the physics prop.
6. Reactions have a readable sequence: notice → focus → anticipate → react → recover.
7. A prop must visibly cause the character's reaction. No unrelated idle wiggle.
8. Every shot has a composition purpose: establish, clarify, compare, reveal, or pay off.

## Environment and lighting

Use a coherent 3D set with foreground, middle-ground, and background layers; bevelled practical props; contact shadows; a warm key, cool fill, and restrained rim light. Use depth of field sparingly so the teaching object and acting face remain sharp. Avoid clutter behind the silhouette and reserve negative space for captions.

## Originality

The reference informs broad principles only: clear stickman acting, strong staging, readable physical comedy, and story-linked camera work. Do not copy another channel's characters, scripts, voice, exact scenes, or assets. All cast, stories, props, and sound design must be original.
