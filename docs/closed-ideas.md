# Closed ideas

Ideas we tried or considered and decided against, so nobody spends time on them twice. One row per
idea, with the date and the reason. An idea can be reopened: say what changed.

| Idea | Closed | Why |
|---|---|---|
| Reuse the EnerGov scraper for every Orange County city. | November 15, 2026 | The second city we tried, Yorba Linda, is on Accela, a different system. See `docs/discoveries.md`. |
| Quote the proposed "Applied status" sentence as Laguna Beach's definition. | November 15, 2026 | We could not find it on either page given as its source. "Applied" is treated as submittal and marked `ASSUMPTION`. See Step 2 in `docs/plan.md`. |
| Get past the HTTP 403 on `www.lagunabeachcity.net` by imitating a browser. | November 15, 2026 | The ground rules say not to push a city site into blocking us, and a refusal is a decision by the site. A person reads the page instead. |
| Use the median across all permits as a city's wait. | November 10, 2026 | Over half of Laguna Beach's issued permits were issued the day they were applied for (reroofs, electrical, plumbing), so the median is 0 days and says nothing about housing. See `docs/progress.md`. |
| One combined score per city. | November 10, 2026 | A city can be quick to approve and slow to permit. Two rankings, side by side. See Decisions in `docs/plan.md`. |
| Blend APR and portal data into one number. | November 10, 2026 | They cover different projects and define dates differently. Each row is labeled with its source. |
| Rank build time and occupancy, or go statewide, now. | November 10, 2026 | Out of scope until both Orange County rankings hold up. See "Out of scope for now" in `docs/plan.md`. |
| Page through Yorba Linda's Building permit list to cover a date range. | November 15, 2026 | The tab has no date filter and the list is not in date order: 212 permits and about 790 requests never got past October 2025. Look up parcels instead. See `docs/discoveries.md`. |
| Scrape through a VPN, or with "stealth" fetchers that get past anti-bot checks (as in Scrapling). | November 20, 2026 | Getting around a block is what the ground rules rule out. At 8 seconds per request no portal has blocked us; if one does, we stop and ask. Scrapling's layout-tolerant selectors are still worth borrowing. |
| Search Laguna Beach by record number prefix (`R26-`, `ZPC-`). | November 20, 2026 | Its date search already returns every record, and `R26-` covers reroofs and fences too. Could help a city whose portal has no date filter; check the format by hand first. |
| Filter an Accela parcel search by record type. | November 15, 2026 | The filter hid most matching permits on Yorba Linda. Search unfiltered and keep types by name. |
| Use publicrecordsdata.us as Fountain Valley's permit search. | December 14, 2026 | A third-party property-records site, not the city's own records; its terms are unread, and such sites can carry owners' names. The city's own system is CityTech (`cities.json`). |
| Post a new eTRAKiT search from the last results page to save a request. | December 14, 2026 | The portal keeps the results page number, so the new search opens mid-list and skips records silently (San Clemente). Each search now loads a fresh form. See `docs/discoveries.md`. |
