---
name: api-contract-check
description: Check cross-service impact before changing a REST route, request or response schema, error code, or RabbitMQ event in CampusEats. Use whenever a ticket or the user adds, renames, removes or changes an endpoint, a JSON field, a header, or an event, or when one service must call another service (for example order calling catalog through CATALOG_URL). Lists every caller or consumer that could break.
---

Run this BEFORE writing any code that changes a contract between services.

1. State the contract being changed in one line: method, path and
   fields, or event name and payload, and the service that owns it.
2. Ask the user to attach (or read through the GitHub connector) every
   other service that could depend on it: calls to the route via
   *_URL variables, the gateway routing and public-route list, and
   consumers of the event. Do not guess; if a file is missing, ask.
3. List what would break, one line each: service, file, what it
   expects (field, status code, error code, header) and what changes.
   If nothing breaks, say so explicitly and why.
4. Check these points every time:
   - the gateway still forwards the path and keeps the public/private
     rule from CLAUDE.md;
   - X-User-Id is still the only identity the service trusts;
   - error format {"error": {"code", "message"}} is unchanged;
   - amounts are still integer centimes;
   - event schema is identical between publisher and consumer.
5. Classify the change: BACKWARD COMPATIBLE (additive) or BREAKING.
   For a breaking change, propose a safe order of changes.
6. Output a short report the user can paste as a Jira comment on the
   ticket. Do not write implementation code in this skill.