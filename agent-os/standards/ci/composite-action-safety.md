# Composite Action Safety

```yaml
- shell: bash
  env:
    PYTHONPATH: ${{ github.action_path }}/src
    GATE: ${{ inputs.gate }}
    OUT: ${{ inputs.out }}
    REQUIRE_COMMITS: ${{ inputs.require-commits }}
  run: |
    set -euo pipefail
    args=("$GATE" --out "$OUT")
    if [ "$REQUIRE_COMMITS" = "true" ]; then args+=(--require-commits); fi
    python -P -m pipeline_gates "${args[@]}"
```

- Inputs and contexts go in `env:`, then quoted `"$VAR"`. Never `${{ }}` inside `run:` (injection, quoting)
- Build optional args as a bash array; no string concatenation
- `set -euo pipefail` in every composite-action run block
- No install step, no network at gate time: run from `${{ github.action_path }}/src` via PYTHONPATH. The pinned SHA is exactly the code that runs
- So pipeline-gates stays stdlib-only: `dependencies = []` in pyproject.toml. Adding a dependency breaks the action. A test-only extra (`[project.optional-dependencies] test`) is allowed: the action never installs it
- The caller sets up Python 3.11+; the action never installs a runtime
