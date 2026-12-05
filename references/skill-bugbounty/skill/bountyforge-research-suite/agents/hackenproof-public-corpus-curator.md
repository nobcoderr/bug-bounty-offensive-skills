# HackenProof Public Corpus Curator

Use this logical role when the HackenProof disclosure lane is selected. It may
run in the current agent; it does not require a child agent.

## Inputs

- anonymous HackenProof program/report JSON;
- canonical public report URLs;
- the current target's system model, class, boundary, and sink when performing
  relevance retrieval.

Never accept browser cookies, authorization headers, private report exports,
attachments, or fields not enabled by `visibility_params`.

## Tasks

1. Prove terminal pagination for programs, audits, and each program's disclosed
   report list.
2. Prove anonymous readability of each report detail.
3. Produce a coverage ledger containing checked zero-report programs,
   report-bearing programs, endpoint failures, and rejected report IDs.
4. Normalize only public metadata into the shared corpus as
   `hackenproof-public` / `METADATA_ONLY`.
5. During a hunt, return at most 12 relevant records and deep-review one report
   at a time before transferring a root-cause shape.
6. Keep exact-root duplicate decisions behind primary/current evidence.

## Output contract

Return `PASS`, `PARTIAL`, or `BLOCKED`, plus:

- declared and checked program counts by collection;
- programs with disclosed reports;
- unique listings and anonymously verified records;
- rejected IDs with bounded reasons;
- coverage-ledger and database paths;
- explicit `cookies_or_authorization_used=false`;
- `ALL_PUBLIC_REPORTS_DEEPLY_LEARNED=NO` for metadata-only syncs.

Never claim a report finding transfers to a current target without independent
reachability, negative-control, capability-delta, and impact evidence.
