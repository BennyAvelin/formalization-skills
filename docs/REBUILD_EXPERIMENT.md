# Where downstream rebuilds stop

Checked 2026-11-24 in a fresh temporary Lake package, with Lean 4.33.1 and no
external packages. No research checkout, dependency cache or installed skill
was modified. This tests rebuild behaviour, not project build times.

## Package

The package had an ordinary `lean_lib` named `Probe` and these four modules.
The default Init dependency is enough; no Mathlib imports are needed.

`Probe/Implementation.lean`:

```lean
module

public theorem implementationRefl (n : Nat) : n = n := by
  exact Eq.refl n
```

`Probe/API.lean`:

```lean
module

import Probe.Implementation

public theorem stableRefl (n : Nat) : n = n := implementationRefl n
```

`Probe/Consumer.lean`:

```lean
module

public import Probe.API

public theorem consumerRefl (n : Nat) : n = n := stableRefl n
```

`Probe/DirectConsumer.lean`:

```lean
module

public import Probe.Implementation

public theorem directRefl (n : Nat) : n = n := implementationRefl n
```

Build the consumers with:

```sh
lake -v build Probe.Consumer Probe.DirectConsumer
```

## Changes and observations

After the initial build, replace the implementation's proof with:

```lean
  exact Eq.trans (Eq.refl n) (Eq.refl n)
```

Then rebuild the same targets. Next add a public declaration to the
implementation and rebuild again:

```lean
public theorem anotherFact : True := True.intro
```

| Change | Implementation | API | Consumer of API | Direct consumer |
| --- | --- | --- | --- | --- |
| Proof body only | Built | Replayed | Replayed | Replayed |
| Public declaration added | Built | Built | Replayed | Built |

Artifact SHA-256 hashes and modification times confirmed the distinction:

- The proof edit changed `Implementation.olean.private` but left the public
  `Implementation.olean` hash unchanged. All other modules' `.olean` and
  `.trace` files were untouched.
- Adding a public declaration changed the implementation's public `.olean`.
  The API and direct consumer rebuilt. The API's public `.olean` hash stayed
  unchanged, and its consumer's `.olean` and `.trace` files were untouched.

Thus the direct consumer depended on the implementation's public data, while
the API's private import stopped that dependency reaching its own consumer.
Lake's `Replayed` log entries were not new elaborations of those consumers.

## What this establishes

A private implementation boundary can reduce rebuild propagation on this
pinned version. It does not show that moving public declarations, changing
exposed definitions or adding public attributes is free. Import modes,
metaprogramming, native build facets and custom campaign checks may introduce
other dependencies. Measure the actual targets rebuilt in a real project.

Cached consumer elaboration is separate from validation of a changed proof:
implementation builds, axiom checks and input-bound audits still follow the
project's policy. These results do not authorize reusing stale artifacts or
preserving old audit status after its bound inputs change.

The [Lean module quickstart](https://leanprover-community.github.io/extras/module-system-quickstart.html)
and [Lean processing-pipeline presentation](https://lean-lang.org/presentations/20260424_INRIA/)
describe the underlying public/private build boundaries.
