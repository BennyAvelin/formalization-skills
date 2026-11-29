# Refactor one build frontier at a time

Checked 2026-11-24 in a fresh temporary package on Lean 4.33.1, with no
external packages. The theorem names below are unfrozen example helpers.
No research code, dependency caches, installed skills or campaign schedulers
were changed. This checks target selection, not a project speedup.

## Starting package

Use this `lean-toolchain`:

```text
leanprover/lean4:v4.33.1
```

And this `lakefile.toml`:

```toml
name = "migrationprobe"
version = "0.1.0"

[[lean_lib]]
name = "Migration"
```

`Migration/Base.lean`:

```lean
module

public theorem baseRefl (n : Nat) : n = n := Eq.refl n
public theorem baseTrue : True := True.intro
```

`Migration/Mid.lean`:

```lean
module

public import Migration.Base

public theorem midRefl (n : Nat) : n = n := baseRefl n
```

`Migration/Top.lean`:

```lean
module

public import Migration.Mid

public theorem topRefl (n : Nat) : n = n := midRefl n
```

`Migration/Unchanged.lean`:

```lean
module

public import Migration.Base

public theorem unchangedTrue : True := baseTrue
```

`Migration.lean`:

```lean
module

public import Migration.Top
public import Migration.Unchanged
```

Run `lake -v build Migration` to establish the baseline. The changed path
will be Base → Mid → Top. Unchanged is an affected consumer of Base whose
source will stay unchanged, so it needs a separate check.

## Migration and observed builds

| Step | Source action | Command | Modules newly built |
| --- | --- | --- | --- |
| R1 | Rename Base's `baseRefl` to `coreRefl` | `lake -v build Migration.Base` | Base only |
| R2 | In Mid, use `coreRefl` and rename `midRefl` to `liftedRefl` | `lake -v build Migration.Mid` | Mid only |
| U | Leave Unchanged's source alone and check it | `lake -v build Migration.Unchanged` | Unchanged only |
| R3 | In Top, use `liftedRefl` | `lake -v build Migration.Top` | Top only |
| Final | Complete the package check | `lake -v build Migration` | The root aggregator `Migration` only |

Lake replayed already-current prerequisites in each targeted build. The final
build replayed Base, Mid, Top and Unchanged, and built the root aggregator.
Per-module trace-file hashes and modification times agreed with the logs:
each intermediate build rewrote only its selected module's trace; the final
build left those four traces untouched.

Mid still referred to the old Base name immediately after R1, and Top still
referred to the old Mid name immediately after R2. Those sources were pending
migration, not valid final consumers. Building an upstream target did not
compile them or establish their correctness; their earlier artifacts were
not treated as evidence for the changed source tree. This is why intermediate
work belongs in an isolated migration workspace until the checks are complete.

The unchanged consumer was not silently omitted. It was checked explicitly
once Base was ready, before final integration. The package root imported all
four modules, so the final target covered this example's full source inventory.
Real projects must check their own target coverage and required guards/audits.

See the [refactoring graph procedure](../skills/lean-project-architecture/references/refactoring-graph.md)
for ownership, prerequisite admission, invalidation and acceptance rules.
[Lake's build documentation](https://lean-lang.org/doc/reference/latest/Build-Tools-and-Distribution/Lake/)
describes explicit targets and their dependency-driven builds.
