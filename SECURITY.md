# Security policy

## Reporting a vulnerability

Please don't open a public issue for security problems. Report them privately through
[GitHub's private vulnerability reporting](https://github.com/Joaquincuevas/ridgehop/security/advisories/new).
Include what you found, how to reproduce it and the impact you expect.

You'll get a reply within a week. We'll keep you posted while it's fixed and credit you in the advisory, unless you'd
rather stay anonymous.

## Supported versions

Only the latest release on [PyPI](https://pypi.org/project/ridgehop/) gets security fixes.

## Scope

ridgehop runs locally: the MCP server talks over stdio, and it only downloads public terrain and land-cover tiles from
AWS Open Data. Useful reports include anything that lets a crafted MCP request, field report, mesh file or web-map
input read or write files outside the cache, run code, or make ridgehop fetch arbitrary URLs.
