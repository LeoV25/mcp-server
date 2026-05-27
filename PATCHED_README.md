# Patched QuantConnect MCP Server

This is a fork of [QuantConnect/mcp-server](https://github.com/QuantConnect/mcp-server) with [PR #53](https://github.com/QuantConnect/mcp-server/pull/53) applied at Docker build time.

## What's fixed

The upstream MCP server has a Pydantic schema bug where `list_projects`, `read_project`, `read_file`, and `create_project` fail with validation errors because the QC API returns Python booleans for `liveForm.notifyInsights`, `liveForm.notifyOrderEvents`, and `liveForm.autoRestart` but the schema expects string-literal enums `'true'`/`'false'`.

This fork adds `apply_pr53_fix.py` which is run during the Docker build to patch `src/models.py` with the fix from PR #53.

## Build

```bash
docker build -t quantconnect-mcp-patched .
```

## Use

Update `claude_desktop_config.json` to use `quantconnect-mcp-patched` instead of `quantconnect/mcp-server`.

## When PR #53 merges upstream

Delete this fork and go back to `docker pull quantconnect/mcp-server`.
