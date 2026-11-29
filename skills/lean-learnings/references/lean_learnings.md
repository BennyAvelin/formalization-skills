# Portable Lean and Mathlib lessons

The theorem names below are useful search seeds. Verify signatures in the
project's pinned Mathlib version.

## Preserve dependencies and quantifier order

The allowed dependencies of a public constant are part of the theorem. These
statements differ:

```lean
-- The witness may depend on `x`.
theorem pointwise (x : X) : ∃ C : ℝ, P x C := by ...

-- One witness works for every `x`.
theorem uniform : ∃ C : ℝ, ∀ x : X, P x C := by ...
```

Audit every binder before an existential, including type indices, instance
arguments, record witnesses, and `let` bindings. If `h : R x` precedes `∃ C`,
then the witness may depend on both `x` and the proof or data `h`, even if only
some fields of `h` are meant to be permitted dependencies.

For every source-facing estimate:

1. copy the complete permitted dependency set from the source;
2. inspect Lean's binder order and implicit parameters;
3. inspect types and indices of bundled hypotheses;
4. inspect the actual witness used by the proof;
5. prove any local constant is bounded by a uniform one;
6. obtain an independent statement audit.

Monotonicity in a displayed constant helps only after the local witness has a
uniform upper bound. Keep branch-specific work constants separate until the
matching exponent or prefactor absorbs them.

Do not repair a dependency mismatch by adding assumptions that encode proof
steps. Change the statement's binder structure or prove the missing uniform
bound.

## Package PDE solvers in layers

For a variational PDE, a stable sequence is:

1. define the weak formulation;
2. prove invariance under any gauge or constant shift;
3. prove the energy identity and coercive lower bound;
4. prove uniqueness at the weakest useful level, often gradient equality;
5. build existence with the appropriate Hilbert-space theorem;
6. choose a canonical solution only after existence and uniqueness are clear.

For a closed constraint space, transport a closed submodule into an existing
Hilbert carrier rather than recreating the full Banach/Hilbert API. To prove a
generated submodule lies in an orthogonal or zero-integral constraint, define a
continuous linear functional, place generators in its kernel, package the
kernel as closed, and apply `Submodule.closure_le`.

When an integrability goal contains a coefficient acting on a gradient, first
obtain an `L²` bound for the coefficient-field product, then combine two `L²`
facts with the appropriate dot-product integrability lemma. This is often more
stable than proving the quadratic integrand directly.

## Small algebra beats global normalization

- For cancellation involving division, prove the exact small equality with
  `field_simp` under explicit nonzero hypotheses, then rewrite the inequality.
- For successor sums, use `Finset.sum_range_succ` in a local lemma and `ac_rfl`
  for reassociation.
- For finite nonnegative `ℓᵖ` estimates, search around
  `Real.rpow_add_rpow_le_add` and `Real.rpow_inv_rpow` before rebuilding a
  finite-dimensional norm proof.
- Write `Finset.sum` explicitly when notation at the end of a `calc` causes
  parser ambiguity.
- Give `Finset.sup'` its finset, nonempty witness, and function explicitly when
  the semilattice metavariable is stuck.
- Keep `Real.exp`, `Real.log`, and `Real.rpow` outside `ring_nf` and nonlinear
  arithmetic. Prove an algebraic lemma over named real variables.

Use `linarith only [...]` when a short linear certificate exists. Use
`nlinarith` only when products of hypotheses are essential, and keep its input
set explicit.

## Matrix and finite-dimensional APIs

For square real matrices, `Matrix.inv_def` expresses the inverse through the
determinant and adjugate. This often supports continuity or measurability using
`Continuous.matrix_det`, `Continuous.matrix_adjugate`, and `measurable_inv`.
Useful search seeds include:

- `Matrix.transpose_nonsing_inv`;
- `Matrix.inv_smul`, `Matrix.inv_diagonal`;
- `Matrix.nonsing_inv_mul`, `Matrix.mul_nonsing_inv`;
- `Matrix.mulVec_injective_iff_isUnit`;
- `Matrix.diagonal_mul`, `Matrix.mul_diagonal`;
- the `Matrix.swap_*` family.

Make matrix types explicit around overloaded inverse and entry projections:

```lean
Measurable (fun x => (((A x : Matrix (Fin d) (Fin d) ℝ)⁻¹) i j))
```

For matrix-valued Bochner integrals, remember that a matrix is an iterated Pi
type. Use `Integrable.eval`, `Integrable.of_eval`, and `eval_integral`
entrywise. Check both normed-space and Borel-space instances before debugging
the proof term.

To prove a matrix is scalar under symmetries, a direct route is: sign changes
kill off-diagonal entries, coordinate swaps identify diagonal entries, and
`ext` finishes.

## Measurability, locality, and transport

Keep these claims distinct:

- a deterministic observable depends only on a restriction;
- it is measurable for a restriction-generated sigma-algebra;
- compositions with a random field are measurable on the sample space;
- observables on separated regions are independent.

A semantic locality proof does not supply joint measurability. Define the
restriction map and its comap sigma-algebra, prove the observable measurable
there, then pull it back along the random field. Push independence to smaller
comap sigma-algebras with `indep_of_indep_of_le_left` and
`indep_of_indep_of_le_right` rather than unfolding independence on sets.

For finite families, build a measurable tuple, compose with a measurable sum or
average, and transport independence with `IndepFun.comp`. For an a.e. version
of a deterministic theorem, use:

```lean
filter_upwards [hAE] with x hx
exact deterministic_theorem hx
```

For measure-preserving transformations, package set membership, measure, and
integral transport once. Law invariance is often most reusable as a
Banach-valued integral statement; scalar entry corollaries can follow.

## Function spaces and limits

Bundled `Lp` elements are valuable when completeness and normed-space algebra
drive the proof. Bare functions plus `eLpNorm` can avoid difficult coercion
bridges. Keep both options available and cross the boundary in a small helper.

Useful patterns:

- `eLpNorm_mono` compares norms; `eLpNorm_mono_real` accepts a real majorant.
- `tendstoInMeasure_of_tendsto_eLpNorm` and
  `TendstoInMeasure.exists_seq_tendsto_ae` can turn norm convergence into an
  a.e.-convergent subsequence.
- `aestronglyMeasurable_of_tendsto_ae` supplies measurability of an a.e. limit.
- `MemLp.exists_boundedContinuous_eLpNorm_sub_le` supports density arguments:
  prove convergence for bounded continuous tests, then control approximation
  errors by Hölder.
- Restrict `MemLp` to a subset before transporting it across a scalar multiple
  or an explicitly equal measure.

Do not add unconditional shift-invariance simp lemmas for totalized integrals
or `eLpNorm.toReal`; state the required integrability hypotheses.

In `Lp.ext` proofs, first show the explicit pointwise identity, then convert it
to an a.e. equality. Broad `simp` across coercions and quotient representatives
is fragile.

## Default values and the guards that exclude them

Mathlib's total functions return a default outside the intended domain:
`x / 0 = 0`, `∫ f = 0` for non-integrable `f`, `(⊤ : ℝ≥0∞).toReal = 0`,
`sInf ∅ = 0` in `ℝ`, an unbounded real `iSup` is `0`, and `fderiv`, `deriv`
and `gradient` are `0` where the function is not differentiable. A statement
or proof whose content rests on one of these values elaborates and passes
`#print axioms`, so only review catches it.

- **Keep a ledger of defaults.** For every frozen or shared definition, list
  its default outside the source domain and the hypotheses that exclude it,
  for example `0 < ε`, positivity of a radius, local Lipschitz regularity or
  integrability. Give the ledger to planners, provers and reviewers. A
  reviewer then rejects a target that drops a needed guard, or a proof whose
  consumer can reach a default through it.
- **Establish before reading.** Prove integrability, a nonzero denominator,
  finiteness or nonemptiness before using a Bochner integral, quotient,
  `toReal` or real `sInf`/`iSup`. A proof that reads an integral's nonzero
  value to deduce integrability is correct, but fragile; prove integrability
  directly.
- **Derivative bounds of Lipschitz functions.**
  `norm_fderiv_le_of_lipschitzOn` and `norm_deriv_le_of_lipschitzOn` hold at
  every point. At a nondifferentiable point they hold only because
  `fderiv = 0` there (`fderiv_zero_of_not_differentiableAt`). A pointwise
  bound "everywhere" for a merely Lipschitz function is therefore a bound on
  a junk value. Bound the derivative only at differentiability points with
  `HasFDerivAt.le_of_lipschitzOn` (or `HasDerivAt.le_of_lipschitzOn`), and
  state the consumed bound almost everywhere, using Rademacher's theorem to
  obtain the good set: Mathlib's `LipschitzWith.ae_differentiableAt` and
  `LipschitzOnWith.ae_differentiableWithinAt_of_mem`
  (`Mathlib/Analysis/Calculus/Rademacher.lean`). On an open set the
  within-derivative upgrades to `DifferentiableAt`
  (`DifferentiableWithinAt.differentiableAt` with the set a neighbourhood).
  A locally Lipschitz variant exists in at least one external library. Pull
  the good set back along projections with a measure-preserving or
  quasi-measure-preserving map before `filter_upwards`. This is a robustness
  rule, not a soundness fix: the pointwise bound is true, and the final `L²`
  or integrability result is unchanged because the exceptional set is null.
  The point is that no content rests on a default value.
- **`∃!` over raw functions.** If the solution class is invariant under
  changes on null sets, `∃! u : X → ℝ, IsSolution u` is false: modifying a
  solution on a null set gives another. State uniqueness a.e., or bind the
  claim to a specified representative, such as a continuous version or an
  `L²`-continuous time curve. Pointwise conclusions likewise need an explicit
  continuous representative with an a.e.-agreement clause.

Version: Lean `v4.36.0-rc2`, Mathlib `048fffa1`. Evidence: in one large analysis
campaign, independent reviewers flagged the unguarded Lipschitz derivative bound
as a MINOR guard finding in about 15 proof reviews; the exported results were
unaffected. Each fix used `HasFDerivAt.le_of_lipschitzOn` plus Rademacher and
was checked in a reviewer probe. Planner targets of the form `∃! u` over raw
functions failed plan review by explicit counterexample.

## Dimension guards

A statement quantified over every `d : ℕ` includes `d = 0`, where
`Fin 0`-indexed spaces are trivial (a single point), a ball of positive radius
is that point, volumes of unit balls are `1`, and dimension-dependent
exponents such as `1 / d` or `2 / d` become `0` through `x / 0 = 0`. Some
statements become false there, others unprovable from dependencies that assume
`0 < d`. The symptom is a proof that is stuck only on the `d = 0` case.

The guards `hd : 0 < d` and `hd : 1 ≤ d` are definitionally equal on `ℕ`
(`0 < d` unfolds to `0 + 1 ≤ d`): a direct test in Lean `v4.36.0-rc2` showed
`exact`, `simp` discharge and `rw [lemma (by assumption)]` accepting either.
Still use the spelling of the dependency being applied, so that statements
read uniformly and named binders match. Adding a guard to a frozen or approved
statement is a statement change, allowed only under an explicit (possibly
standing) author ruling; see "Dimension guards under a standing ruling" in
`lean-orchestrator/references/proof-iteration.md`.

Version: Lean `v4.36.0-rc2`, Mathlib `048fffa1`. Evidence: in one campaign, many
proofs blocked only on `d = 0` until their targets received the guard.

## Smoothness order in recent Mathlib

In Mathlib versions where the `ContDiff` order lives in `WithTop ℕ∞`, written
`ℕ∞ω`, `⊤` means analytic, not `C^∞`. `ContDiff ℝ ⊤ f` together with compact
support forces `f = 0` on a nontrivial real normed space, so a test-function
class defined with `⊤` is empty apart from zero. Write `ContDiff ℝ ∞ f` with
`open scoped ContDiff`, or `((⊤ : ℕ∞) : WithTop ℕ∞)`. A landing lint that
rejects a bare `⊤` smoothness order (`ContDiff`, `ContDiffOn`, `ContDiffAt`,
`ContDiffWithinAt`, `ContMDiff`) is cheap. Version: Lean `v4.36.0-rc2`, Mathlib
`048fffa1`. Evidence: a frozen test-function class written with `⊤` admitted
only the zero function, which made statements quantified over it vacuous. A
foundations review found it; the author-approved
successor uses `∞` and is checked against a nonzero smooth bump.

## Useful analysis idioms

- For finite maxima of measurable real functions, search for
  `Finset.measurable_sup'`, `Finset.sup'_apply`, `Finset.mul₀_sup'`, and
  `Finset.sup'_mul₀`.
- Convert `gamma`-style real powers at natural exponents with
  `Real.rpow_natCast` when needed.
- Change tail-event membership to its underlying inequality before arithmetic.
- Recover a finite-measure instance from integrability of the constant-one
  function when the available hypothesis implies it indirectly.
- Pull constants through real integrals with the lemma matching the expression
  orientation, often `integral_const_mul`.
- For shifted derivatives, state the intermediate composition in the exact
  form Lean inferred, then normalize with `simpa [Function.comp]`.
- When a norm theorem leaves an implicit ambient space unresolved, supply the
  vector argument explicitly.

## Elaboration and module hygiene

When a theorem becomes slow after adding a proof-carrying index, avoid threading
that proof through a large dependent expression. Build a lightweight adapter or
a nondependent view near the boundary.

Avoid partial application of very large theorems while pinning only late
implicit parameters. Supply the main data explicitly or introduce small
constructor lemmas. Giant abbreviations that pre-wire dozens of arguments can
be more expensive than an explicit final application.

Narrow imports are a proof-engineering tool. If a large file is split, keep
shared definitions genuinely upstream and elementary cleanup lemmas in leaves.
Profile every new child; splitting without reducing repeated imports or local
contexts may only redistribute cost.

If typeclass synthesis dominates, test a scoped private cache for the recurring
head class. Do not cache derived classes indiscriminately. Validate the owning
file and downstream consumers, since instance placement can change exported
elaboration behavior.

Large assembly proofs that compose many helper exports, with integrability side
goals and sign algebra in one body, hit the heartbeat limit or elaborate very
slowly. Split them into private lemmas, one per mathematical step, so each
elaborates within the default budget, and keep the export a short composition.
For scoping and justifying any remaining override, see "Conditional `set_option`
usage" in `lean-proof-patterns/references/tactics-and-automation.md` and the
heartbeat notes in `lean-elaboration`. Two additions: the
`linter.style.maxHeartbeats` linter warns on an override without an explanatory
comment, and a final audit should inventory every override in the anchor
closure. Version: Lean `v4.36.0-rc2`, Mathlib `048fffa1`. Evidence: a final
audit of an anchor closure of over a thousand modules found well over a hundred
scoped overrides, most of them at `400000`; some lacked the comment. Reviews
often asked for an extraction into private lemmas instead.

Name every `instance` and `local instance` explicitly, with a name unique to the
module. An anonymous instance still gets a global auto-generated name, such as
`instDecidablePredSpaceMemSetCarrier_2`, and two modules written in parallel can
generate the same name. The collision appears only when both are imported
together, typically at integration. Version: Lean `v4.36.0-rc2`, Mathlib
`048fffa1`. Evidence: such a collision at landing led to a campaign-wide naming
rule in the proof brief.

`lake env lean File.lean` does not apply the lakefile's `leanOptions`, for
example `autoImplicit := false`. A file that passes it can fail
`lake build Module`. Make the worker's final check `lake build` of its own
module, or pass every option of `leanOptions` explicitly with `-D`, including
`weak.`-prefixed linter options such as `-Dweak.linter.mathlibStandardSet=true`.
Version: Lean `v4.36.0-rc2`, Mathlib `048fffa1`. Evidence: worker files that
passed `lake env lean` failed the landing build until the brief required
`lake build` of the owned module.

## Public theorem surfaces and proof status

Separate internal recovery, transport, and witness theorems from source-facing
endpoints. Freeze the intended endpoint statement before polishing its backend.
Audit source binders, carriers, definitions, constant dependencies, and
consumption independently of compilation.

Compilation and `#print axioms` cannot detect a theorem that is true but weaker
than its source because of quantifier order. Conversely, a source dependency
edge does not assert that a Lean theorem exists or is proved. Maintain separate
records for source topology and Lean proof status.

Temporary hypothesis-driven scaffolding must have a discharge pass. If caller
surfaces keep growing, stop adding wrappers and decide which assumptions should
be proved, bundled as genuine standing data, made definitional, or removed.
Never treat aliases or theorem-shaped proposition packages as proof progress.

Unused source premises in a frozen signature are covered in
`lean-proof-patterns` (statement binders). One addition: renaming the premise
`_h` to silence the unused-variable linter changes the binder name, so
named-argument applications written against the approved spelling break, and a
`rfl` check of the type does not notice, because binder names do not affect
definitional equality. Keep the approved name and consume it with `have _ := h`
at the start of the proof, or scope `set_option linter.unusedVariables false in`
to that declaration. Version: Lean `v4.36.0-rc2`, Mathlib `048fffa1`. Evidence:
several reviews required restoring graph binder names this way.

Private helper lemmas cannot be reused across modules. Campaign workers who need
one re-derive it, and reviewers then find two or more copies of the same
integrability, support or kernel argument that would need coordinated edits if a
convention changes. When a second module needs a private helper, promote it to a
public lemma in its owning module (or a shared lower module) rather than copying
it. Version: Lean `v4.36.0-rc2`, Mathlib `048fffa1`. Evidence: in one campaign,
reviews named a duplicated private or landed argument at least 15 times.

## Recording new lessons

A portable entry should include:

- the pinned Lean and Mathlib versions;
- a minimal code shape or theorem-name search seed;
- the observed profile phase or error;
- the intervention and why it is mathematically sound;
- an A/B check and any downstream regression check;
- limitations and conditions under which the advice should not be applied.

Exclude workstation paths, personal names, private project history, model
instructions, and campaign-specific timing claims.
