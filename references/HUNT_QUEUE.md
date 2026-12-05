# Hunt queue from the local disclosed corpus

Generated 2026-12-06 from `/home/nobcoder/reference-catalogs/writeup/hackerone-reports/data.csv`
(15491 disclosed reports, corpus commit b9433b58 2026-11-21).
Regenerate with `python3 scripts/build_hunt_queue.py` after a refresh.

Reports per class is a proxy for triage volume, not for your target.
Use it to pick which cards to run first, then read the closest 3-5
writeups for mechanism and impact precedent.

| Rank | Class | Reports | Share | Card | Paid reports | Paid total |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Information Disclosure | 1471 | 9.5% | 13 | 278 | 326596 |
| 2 | Cross-site Scripting (XSS) - Generic | 987 | 6.4% | 3 | 176 | 151568 |
| 3 | Violation of Secure Design Principles | 805 | 5.2% | 8 | 90 | 48983 |
| 4 | Improper Access Control - Generic | 794 | 5.1% | 1 | 167 | 265965 |
| 5 | Improper Authentication - Generic | 794 | 5.1% | 2 | 167 | 231049 |
| 6 | Cross-site Scripting (XSS) - Reflected | 696 | 4.5% | 3 | 117 | 77142 |
| 7 | Cross-site Scripting (XSS) - Stored | 656 | 4.2% | 3 | 200 | 278920 |
| 8 | Uncontrolled Resource Consumption | 536 | 3.5% | 15 | 148 | 304097 |
| 9 | Cross-Site Request Forgery (CSRF) | 516 | 3.3% | 11 | 89 | 67078 |
| 10 | Privilege Escalation | 472 | 3.0% | 1 | 136 | 167504 |
| 11 | Business Logic Errors | 399 | 2.6% | 8 | 86 | 106526 |
| 12 | Insecure Direct Object Reference (IDOR) | 369 | 2.4% | 1 | 85 | 186488 |
| 13 | Open Redirect | 348 | 2.2% | 10 | 69 | 30824 |
| 14 | Code Injection | 347 | 2.2% | 6 | 91 | 282185 |
| 15 | SQL Injection | 324 | 2.1% | 4 | 80 | 169755 |
| 16 | Memory Corruption - Generic | 320 | 2.1% | 6 | 143 | 191250 |
| 17 | Server-Side Request Forgery (SSRF) | 297 | 1.9% | 5 | 93 | 174046 |
| 18 | Path Traversal | 254 | 1.6% | 7 | 44 | 140089 |
| 19 | Command Injection - Generic | 234 | 1.5% | 6 | 36 | 161440 |
| 20 | Cryptographic Issues - Generic | 189 | 1.2% | 10 | 28 | 22245 |
| 21 | Cross-site Scripting (XSS) - DOM | 181 | 1.2% | 3 | 46 | 33450 |
| 22 | UI Redressing (Clickjacking) | 140 | 0.9% | - | 11 | 7640 |

## Reading the queue

- Run cards for the top five classes against every new surface first:
  access control, XSS, authentication, business logic, information disclosure.
- A class with many reports and few payouts is either noisy or hard to
  reproduce; read the paid rows before investing.
- The corpus is prior art, not proof. A match tells you what triagers
  already argued about; it does not tell you the current target is broken.
