# Hosted dashboard adapter

The assets in `assets/hosted/` are a template for a host that supplies the
`dash` dashboard SDK and its data-store integration. They are not standalone
HTML. For a local browser, use `assets/local/index.html` instead.

Use the host's currently documented tools and read its type instructions
before creating a page. Do not reuse someone else's page, type identifier,
asset URL or credentials. No live instance identifiers are included here.

The template expects:

- A `status` file dataset with the exporter JSON `{rows, meta}`.
- An optional `statements` file dataset with the same envelope.
- A `questions` dataset backed by the selected host's question store.
- The page files `index.html`, `graph.js`, `statement.js` and `temml.js`.

`datasets.json` describes the dataset documents; supply the new page's own
asset URLs and update timestamps through the host's data tools. Set its
title and the HTML heading. The file paths in that template are generic data
contracts, not references to an existing page.

For refresh, obtain the current dataset version and update conditionally so
that another writer's change is not overwritten. Each refresh uploads a new
blob and repoints the dataset at it, so a frequent sweep leaves many
unreferenced blobs a day. Make deleting the superseded blob part of every
refresh, but only after the replacement is installed and checked, and list
the asset store now and then to remove leftovers from failed refreshes.
Set the dataset's stale-after interval to a few sweep intervals, so that one
missed sweep does not mark the page stale but a stopped orchestrator does.

The host's data store may hand nested objects to the page as JSON text rather
than as objects. A panel that reads a nested field of a row, or a nested
top-level key such as a usage report, then sees a string and silently shows
nothing or wrong values. Either flatten such data into rows of scalar
fields in the exporter, or parse defensively in the page (accept an object or a
JSON string). Numbers and dates may arrive as text as well; convert them before
comparing or adding.

The hosted question UI records answers in the page store. Read them on the
next campaign sweep and apply only the decision that was asked. The local
viewer uses a downloaded questions file instead; it has no host credentials
or automatic synchronization with the orchestrator.

Temml 0.13.5 is vendored for mathematical statements, under the MIT notice
in the collection's `LICENSES/Temml-MIT.txt`. Statement and Lean text is
inserted as text, with trusted-HTML rendering disabled for mathematics.
