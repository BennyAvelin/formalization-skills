# Lean Guidance Sources

This file records public sources credited by the retained Lean references. It is an attribution map; validate current APIs against the project's pinned Lean and Mathlib versions.

- Mathlib contributor documentation on naming, style, declarations, linters, and pull-request review.
- [Mathlib API documentation](https://leanprover-community.github.io/mathlib4_docs/).
- [Mathematics in Lean](https://leanprover-community.github.io/mathematics_in_lean/) by Jeremy Avigad and Patrick Massot.
- [Theorem Proving in Lean 4](https://lean-lang.org/theorem_proving_in_lean4/).
- [Functional Programming in Lean](https://lean-lang.org/functional_programming_in_lean/).
- [Lean community Zulip](https://leanprover.zulipchat.com/).
- Lake's build timing and log formatting implementations:
  [Common.lean](https://github.com/leanprover/lean4/blob/master/src/lake/Lake/Build/Common.lean)
  and [Run.lean](https://github.com/leanprover/lean4/blob/master/src/lake/Lake/Build/Run.lean).
  These distinguish elapsed build-action durations from measured CPU time;
  inspect the target project's pinned revision when parsing logs.
- [cameronfreer/lean4-skills](https://github.com/cameronfreer/lean4-skills), cited by the inherited math-to-Lean and operational workflow references (MIT; notice reproduced in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)).
- [leanprover/skills](https://github.com/leanprover/skills), cited by the inherited workflow references (Apache-2.0; see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)).
- Terence Tao's public Lean proof tours, cited by the inherited search and tactic references.

When a task relies materially on one of these sources, verify the current primary page or repository and cite the exact declaration, section, or revision used. The collection's maintained guidance lives in [`INDEX.md`](INDEX.md) and the corresponding skill directory.

## Related collections

- Scott Armstrong's public collection: <https://github.com/scottnarmstrong/LeanAutoformalizationSkills>.
  Twelve of the Lean skills are adapted from revision
  `d063321ae8c005aa482ad973dd5403591a1fae61` (CC BY 4.0); see
  [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
- Scott Armstrong and Amélie Loher's public mathematical-paper skills: <https://github.com/amelieloher/math-paper-skills>.
  `paper-audit` adapts the mathematical contract, reverse viability audit,
  reviewer, citation, record, final-audit and correspondence controls
  of its `math-paper-campaign` skill at revision
  `4ec9c7bf76f0bdf931a00134cefe1f8ab7548e02` (CC BY 4.0). The other skills
  there are useful alongside this collection and are not copied.
- Temml: <https://github.com/ronkok/Temml>, MIT license, used by the optional
  hosted monitoring template.

The examples in this collection are invented synthetic data.
