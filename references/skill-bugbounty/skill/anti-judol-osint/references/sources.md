# Public sources

Use these as seeds. They are not a license to attack the hosts.

## Community blocklists (Indonesia-weighted)

- `https://raw.githubusercontent.com/alsyundawy/TrustPositif/main/gambling_indonesia_domainonly.txt`
- `https://raw.githubusercontent.com/BrigsLabs/judol/main/judol_domains.txt`
- Mirror: `https://repo.beat.net.id/TrustPositif/gambling_indonesia_domainonly.txt`

Global gambling hosts files (StevenBlack, hagezi, blocklistproject) are too
wide. Prefer the Indonesia-only files, then freshness sources.

## Freshness (higher contest value)

- urlscan public search, e.g. `page.country:ID` combined with title/url
  tokens `slot`, `judi`, `togel`, `gacor`. Unauthenticated search is recent
  and size-capped.
- crt.sh JSON (`?q=KEYWORD&output=json`) for Indonesian-brand tokens:
  `slotgacor`, `situsslot`, `judionline`, `togelonline`, `bandarslot`.
- Public HTML search snippets (DuckDuckGo HTML). Do not loop Google.

## Liveness

Probe with ProjectDiscovery `httpx` GET/HEAD, modest threads and rate.
Keep status, final URL, and title. Do not follow into authenticated areas
and do not enable nuclei/ffuf templates.
