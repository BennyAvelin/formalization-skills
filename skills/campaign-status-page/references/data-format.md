# Monitoring data

The status exporter writes an object with `rows` and `meta` arrays.
Each row has a `kind`:

| Kind | Main fields |
| --- | --- |
| `summary` | `nodes`, `landed`, `direct`, `open`, `targeted`, `running`, `ready`, `generated_at` |
| `area` | `area`, counts, planner status and round |
| `node` | `node_id`, `title`, `area`, `status`, `targeted`, `deps`, `routes`, `order`, `ready`, `hold`, `running`, `category`, `done` |
| `task` | `task`, `role`, `model`, `minutes` |
| `event` | `time`, `text` |
| `landing` | `commit`, `time`, `subject` |

Dependencies are semicolon-separated node IDs. All ordinary dependencies
must be ready inputs. One completed alternative route suffices when routes
are present. Ordering-only edges can be displayed separately. Preserve
unknown references so incomplete inputs cannot silently turn into ready work.

`category` and `done` normalize the configured status vocabulary for the
viewers; keep the original `status` for display.

The generic defaults distinguish `LANDED`, `DIRECT`, `OPEN` and `ASSUMED`.
Only `LANDED` and `DIRECT` satisfy dependencies by default; use a campaign's
explicit policy when configuring other values. These are source statuses,
not an independent proof check.

The optional statement dataset has one row per node, with `node_id`, `title`,
`kind`, `source`, `tex`, `tex_from`, `hypotheses`, `quantifiers`, `conclusion`,
`lean` and `lean_file`. If `tex_from` is set, display that parent's text with
its identity. Source citations use `relative/file.tex#label@L10-L20`.

Questions use a list of objects:

```json
[{"id":"decision-1","asked_at":"2026-01-01T12:00:00Z",
  "question":"Which proof should we try?","context":"Two possible routes.",
  "options":["Existing library result","A short direct proof"],
  "status":"open","answer":"","answered_at":""}]
```

`status` is `open`, `answered` or `withdrawn`. The viewer's downloaded answer
file must be read by the orchestrator explicitly. It is not a command queue.
