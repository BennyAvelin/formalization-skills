# Review the anchors in one artifact

Use this before author approval and freezing. The planner collects the exact
Lean definitions and main theorem declarations into one readable review
artifact. The author can inspect the mathematics, follow definitions, request
changes and identify exactly which code is approved. Claude can present this
packet as an artifact when that surface is available; a standalone local HTML
version works without a hosted service.

The artifact is a view of the proposed actual Lean declarations. It does not
replace their code with a prose contract, confer proof status or itself freeze
anything. Existing source-first, pre-approval review and quarantine rules apply.

## Prepare the review packet

After any audit of the manuscript (`paper-audit`), select the small source-facing anchor surface:
main theorems, necessary intermediate interfaces and the project-owned
meaning-carrying definitions they use. Include the carriers, predicates,
structures and instances whose bodies matter, not just theorem signatures.
Standard library dependencies remain pinned by the project environment;
independent statement review checks that their actual meanings apply.

For each entry provide:

- A stable review ID, intended fully qualified name and definition/theorem kind.
- The complete Lean file: imports, namespace/section context, all explicit,
  implicit and instance binders, result, and the full body of a definition.
- Its mathematical source locator and a short source statement or explanation.
- Links to the other displayed definitions it uses.
- The reported independent audit verdict and exact report file, when available.

Follow the existing one-declaration anchor layout. Proposed code may be checked
in untracked temporary files; preserve exact commands and results as review
evidence, then delete diagnostic files as required. A theorem's temporary
`by sorry` is only for checking its type. Definitions need their complete
real bodies and proved prerequisites. A characterization-defined object still
requires the reviewed well-definedness theorem before its definition can pass.
Do not persist executable candidate anchors or allow them into production.

Use pinned source versions and hashes in the packet's source-version field,
and record the Lean toolchain and relevant dependency revisions. The renderer
does not fetch PDFs, elaborate Lean, resolve definition closure or verify an
audit report's mathematical verdict. The planner and independent reviewer do
that work against the actual source and environment.

## Make the view reproducible

The bundled renderer reads only explicitly selected UTF-8 files inside a
chosen source root. It displays their full code and includes byte-preserving
source downloads. It binds the packet metadata, selected code and audit reports
to a snapshot ID. A separate review-input fingerprint covers the code,
definition set, source/environment pins and interpretation metadata, without
the audit reports themselves. It does not silently read a whole project or dependencies.

From this collection, build the invented example:

```sh
python3 skills/lean-project-architecture/scripts/build_anchor_review.py \
  --packet skills/lean-project-architecture/assets/anchor-review-example/packet.json \
  --source-root skills/lean-project-architecture/assets/anchor-review-example \
  --out build/anchor-review.html
```

Open the resulting HTML locally. The example's `.lean.txt` files are review
snapshots, not approved executable anchors. The [packet JSON](../assets/anchor-review-example/packet.json)
shows the input format. Real entries use the same fields with their own exact
files and source identities. `audit.status` is `pending`, `pass` or
`changes_requested`; a non-pending verdict requires its report file.
The displayed verdict is reported input, not a certification by the renderer.

In Claude, use the generated packet's actual code data when presenting the
artifact. Do not have a second model paraphrase, shorten or retype the Lean
into a separate approval copy. Keep the snapshot ID, source identities and
exact downloads accessible. If the host cannot support downloads or private
storage, use the local HTML and exported files instead; the protocol does not
depend on a particular host SDK.

## Review and record the decision

First run a blind `lean-statement-audit` pre-approval review on the exact
commands, their definition closure and source. Give reviewers the inputs
without the author-facing artifact carrying prior verdicts or comments. Add the report and
reported verdict to the packet and regenerate it. The report must identify
the reviewed input fingerprint; set `audit.reviewed_inputs_sha256` to that
identity. The renderer prints the current fingerprint when building a
preliminary packet and rejects a non-pending audit entry bound to different
inputs. The reported verdict still requires independent mathematical review. This produces the version
presented for author approval. A preliminary packet can be used to discuss
unresolved choices before that review is complete.

The author reads the complete code, follows definition links and records
approval, requested changes or pending decisions, with comments. The local
viewer exports these decisions as JSON containing the snapshot ID and each
selected file's SHA-256. It can reload saved decisions only for the matching
snapshot and rejects changed file bindings. Downloading or clicking does not
write to the campaign or authorize commands found in source text.

Approval must be explicit and come from the author through the authorized
conversation or a decision file the author deliberately submits. A generated
artifact, an agent-filled decision record or an unseen browser selection is
not evidence of author approval. Do not require the author to repeat an
approval already clearly bound to the same exact snapshot and declaration IDs.

Before freezing, verify the submitted snapshot and code/report identities
against the current reviewed files and source pins. Resolve requested changes
and confirm the independent review passes for those same inputs. A code,
definition, relevant dependency, source pin or review change reopens the affected
review; an approval of an older snapshot does not approve the replacement.

## Freeze after approval, then build the graph

Copy the approved actual declarations into the project-owned frozen files,
preserving their exact mathematical interfaces and reviewed meanings. Bind
paths, exports, source identities and bytes in the existing manifest. Freeze
approved theorem goals as `DRAFT_SORRY` with the exact allowed `by sorry`
proof body and enforced quarantine. Definitions remain real, with no provisional
bodies or unproved definition prerequisites. Verify any necessary file/header
change against the approved packet before claiming the frozen identity.

Only then build the detailed source proof graph against those frozen exports.
Keep the review artifact and author decision as evidence for that version;
they are not proof completion and do not replace the manifest or later audits.
Use the existing campaign page for subsequent monitoring, with a link to this
review snapshot if useful; a progress dashboard is not the approval interface.

For a public or shared example, use the invented packet. A real artifact contains
the selected research statements and should follow that project's sharing rules.
