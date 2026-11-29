# Run a blind statement audit

Prepare a directory from an explicit file list. Include the review brief,
candidate, sources, and any project dependencies or reviewer binaries needed
at runtime. Use a clean runtime configuration, with memory and external
repository connectors disabled. Inspect the packet for prior reports, Git
metadata, and instructions that reveal verdicts. Put reports and logs outside
the packet. Keep system runtime paths free of campaign material.

On Linux with Bubblewrap and user namespaces enabled, launch a fresh CLI
reviewer through the wrapper. For example, with Claude installed at
`/packet/bin/claude` or on the system runtime path:

```sh
python3 skills/lean-statement-audit/scripts/run_blind_review.py "$packet" -- \
  claude -p 'Read /packet/REVIEW.md and report your independent findings.' \
  --strict-mcp-config --mcp-config '{"mcpServers":{}}' \
  > "$report" 2> "$review_log"
```

The wrapper mounts the packet read-only at `/packet`. Home and temporary
storage start empty. Host project directories, home, and other review logs
are outside the filesystem view. Use `/tmp` for scratch Lean probes. The
wrapper passes provider API key variables when present. It never retries
outside the sandbox if setup fails.

The wrapper restricts filesystem access. Network access remains available
to reach the model provider, so use a reviewer without remote tools or
credentials that can retrieve prior reports. Start each reviewer separately
and compare the reports only after the blind passes finish.
