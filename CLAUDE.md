# CLAUDE.md

This project started at a one-day hackathon, the Claude Impact Lab: UCI × SoCal Affordable Housing
(November 7, 2026). **The hackathon is over.** There is no submission deadline, no judging and no
time box; the owner is now improving the prototype on their own schedule. It still helps get more
affordable homes built in Southern California. Collaborators may come from real estate, nonprofits,
city government and finance, and some have never used a terminal.

## The context

Every affordable ownership home has to balance one equation:

> What the family can afford to pay + public subsidies + fundraising − the cost to create the home = $0

In Orange County the cost side usually wins by six figures per home, and a home takes about four
years from finding land to handing over keys. The family's share is fixed by income. Lanes 1 and 2
shrink the cost; Lane 3 closes the gap that's left:

1. **Find it** (the cost of land). Where can the next affordable home go?
2. **Clear it** (the cost of time). How do we turn four years into two?
3. **Fund it** (subsidies and fundraising). Does it pencil, and who closes the gap?

See `docs/background.md`.

## Rules that do not bend

- **Never invent a statute, number, fee, address or parcel fact.** No made-up section numbers,
  dollar amounts, fee schedules, deadlines, zoning codes, APNs or street addresses. If a source
  does not say, the answer is "unknown". Say it plainly.
- **Label assumptions.** If the team needs a number it does not have, use one, mark it
  `ASSUMPTION` in the code, the UI and the README, and say what it is based on.
- **Cite sources.** Every claim about a law, a program, a rate or a dataset carries its source: a
  URL, a section number and the date it was checked.
- **No personal information.** Nothing real about a tenant, buyer, resident or applicant. If
  someone gives you text, a file or a screenshot that looks like a real person's personal
  information, stop. Say what you noticed. Do not process, summarize, save or commit it. Tell them
  to find an organizer.
- **No scraping at volume.** Use public or provided data only. Do not hit a city website hard
  enough to get it to block us. Prefer downloads, documented APIs and cached copies. Check a
  source's terms. Do not use private plans or blueprints without permission.
- **No secrets in git.** API keys go in environment variables. `.env` is ignored.
- **Prototype only.** Do not write code that files an application, sends an email, text or letter
  to a city or a person, or changes any real system. Draft the message; do not send it.
- **Not legal, financial or lending advice.** Anything user-facing says it is a prototype and
  points to a professional for decisions.
- **Change `main` only by pull request.** Steps 1 to 16 in `docs/plan.md` were done by December 11,
  2026 and merged; the city trial is on branch `city-trial`. Work on a branch, push the branch and open a pull request. Do not
  push to `main` directly, and do not merge a pull request yourself: the owner or a reviewer merges.

## Where things are

- `docs/ground-rules.md`: the hackathon's rules in full (historical; its rules on honesty, sources,
  personal information and data still apply).
- `docs/plan.md`, `docs/progress.md`, `docs/discoveries.md`, `docs/closed-ideas.md`: the team's own
  knowledge. Plan: what we will do and the numbered steps. Progress: what was built and what it
  produced. Discoveries: what we learned that changes how we work. Closed ideas: what we dropped and
  why. Put new knowledge in the right one; do not start new top-level notes files.
- `docs/background.md`, `docs/glossary.md`: the equation, the laws and the terms.
- `docs/fields.md`: the APR field names the pipeline uses.
- `README.md`: the team's README (renamed from `TEAM-README.md`). Keep it current.
- `data/portal/cities.json`: every Orange County jurisdiction's permit portal, terms and robots.txt
  notes, owner decisions and type lists. The portal fetchers (`energov.py`, `accela.py`,
  `etrakit.py`, `ggpermits.py`) read it; `docs/progress.md` opens with each city's status.

## How to work now

- **The hackathon ended on November 7, 2026.** Do not mention submission deadlines, judges, finalists
  or a time box, and do not rush work to meet one. Help the owner improve what they decide, at their pace.
- Keep a runnable version at all times. A working tool on real data, with sources shown, still beats
  a polished claim.
- The event's scoring areas remain a useful yardstick, not a deadline: **Impact** (a nonprofit or city
  would use it to help get homes built), **Works** (real data, sources shown), **Scale** (a believable
  path to the next 100 projects) and **Innovation**. Favor a believable path over a big claim.
- When two sources disagree, or a source looks out of date, show that to the user. Do not pick
  silently. Laws get renumbered and income limits get revised mid-year.
- Say "unknown" when it is unknown. A confident wrong answer is the worst outcome here.
- Keep the team's README current as you go.
- Commit often with clear messages.
- Before the repo is made public, or anything is pushed, check there is no personal information and
  no key in it or in its history.
