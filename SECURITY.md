# Security Policy

## Reporting a Vulnerability

Report suspected vulnerabilities privately through the GitHub repository Security Advisories tab (`Yhyb24P/research-figure-skills`). Do not open public issues for security bugs, and never attach unpublished research datasets or identifiable clinical/patient images to reports.

## Local-First & Integrity Guarantees

- Core figure compilation, auditing, and MCP execution run locally with no telemetry and no network calls by default.
- Primary research image operations fail closed on prohibited edits (`healing`, `clone`, `content_aware`, `object_removal`, `generative_fill`, `ai_denoising`, `ai_super_resolution`) and preserve original SHA-256 digests.
- The local MCP server (`rfig mcp`) communicates exclusively over stdio and operates only on user-specified local file paths.
