# Security Policy

## Reporting a Vulnerability

Please report security vulnerabilities privately to [mlinchun@icloud.com](mailto:mlinchun@icloud.com) with the subject `[OmniDCC Security] <short summary>`. Include affected versions, reproduction steps, potential impact, and sanitized evidence. Do not post credentials, exploit payloads, or private scenes in public issues before maintainers confirm disclosure.

OmniDCC is in early development. Fixes are prioritized on the `main` branch with no guaranteed SLA or backport window for older versions.

## Operational Boundaries

OmniDCC bridges can execute in-app DCC operations and code. Expose them only to trusted local hosts bound to loopback (`127.0.0.1`), and never expose them directly to a LAN or the public internet. OmniDCC does not provide public-facing authentication or sandboxed multi-tenant isolation.

Task gates enforce production workflow rules and are not a security sandbox for arbitrary Python, third-party plugins, or DCC operations. Review the origin and impact of external skills, scene scripts, or model-generated commands before execution.

Runtime data and archives may contain client materials, absolute paths, reference images, and production notes. Audit contents and permissions before sharing logs, demos, or reproductions. If credentials are accidentally committed, revoke or rotate them immediately before cleaning Git history—deleting a file in a later commit does not invalidate leaked secrets.
