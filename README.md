# muse-skills

A collection of Muse skills shared by TigerKingLovesPython. Each skill is a self-contained folder — grab it and use it, no directory listing required.

[中文版](README_CN.md)

**[Free Sweepstakes List](free-sweepstakes-list.md)** — current free-to-enter US sweepstakes, sorted into "Muse can enter these for you" and "manual only", updated every Tuesday, Thursday, and Saturday. Watch this repository to get notified when the list changes.

**[Freebies](freebies.md)** and **[Money Makers](money-makers.md)** — current retail freebies (net $0) and money-maker deals (coupons + rebates exceed what you pay), curated from my deals board, updated every Tuesday, Thursday, and Saturday. Amounts are tax excluded — you may still pay the sales tax.

**[Deals](deals.md)** — short-lived hot deals that fit neither list above: price glitches and stacking promotions with the method, the deadline, and the math. Currently: Costco.com pharmacy supplements, buy 5 save $60 via Safari web checkout (glitch, YMMV, promotion ends 2026-12-27).

**[Birthday Freebies](birthday-freebies.md)** — free birthday food, drinks, and gifts from major US chains, verified against official rewards pages, with signup lead times (most require registering before your birthday).

**[Student Discounts](student-discounts.md)** — free and discounted offers for US students: AI and developer tools, software, streaming, shopping, travel, student bank accounts and cards, with verification method for each.

**[Cashback Portals](cashback-portals.md)** — US cashback portals compared: general portals, airline-mile portals, card-linked offers, and receipt/gas apps, with payout thresholds and stacking/tracking pitfalls.

**[Year-End Benefits Checklist](year-end-benefits-checklist.md)** — use-it-or-lose-it checklist before December 31: FSA, card credits, points expiry, retail certificates — plus what does *not* expire, so you do not panic-spend.

**[Bank & Credit Card Bonuses](bank-bonuses.md)** — current US bank account and credit card sign-up bonuses (Chase, BofA, SoFi, Ink, Sapphire, and more) plus what existing customers earn for referring friends, with the direct-deposit, fee, and tax fine print that decides whether a bonus is actually worth it.

## Skills

| Skill | Category | Description |
| --- | --- | --- |
| [microsoft-rewards-daily-tasks](microsoft-rewards-daily-tasks/) | Deals / Automation | Has Muse complete all Microsoft Rewards web tasks every day: Daily Set, Explore on Bing, the monthly punch card, Keep earning quizzes, and ready-to-claim points, then fills the Bing search cap by typing queries into the search box one at a time, and sends a daily report. Includes hard-won lessons (search last, read the cap from the Points breakdown, don't rush searches) and red lines (no redemptions, no sweepstakes entries, no referrals by the agent). |
| [microsoft-rewards-total-prize-drop](microsoft-rewards-total-prize-drop/) | Deals / Sweepstakes | How Microsoft Rewards' "Total Prize Drop" million-dollar promotion works and the daily participation flow: the free entry form, the 636-entry cap and points-redemption math, drawing dates, and compliance notes. Includes a section for mainland China and other Instant-Win-only markets. |
| [free-sweepstakes-scan-and-auto-entry](free-sweepstakes-scan-and-auto-entry/) | Deals / Sweepstakes | Free Sweepstakes Scan and Auto-Entry: Muse scans for new free sweepstakes on a schedule (default Wednesday and Sunday, adjustable), sorts them into automatable vs manual-only, and keeps scheduled entry jobs running for the automatable ones. Personal information is used only as confirmed with the user first; SSN and other sensitive identifiers are never entered; paid or purchase-required promotions are skipped; account-bound games are reported for the user to enter by hand. No personal information is hardcoded. |
| [steam-free-game-claim](steam-free-game-claim/) | Deals / Gaming | Steam Free Game Claim: Muse claims a free Steam game (or a key earned through a Steam-linked promotion) end to end — existing Steam account first, Muse-registered account if none, OpenID linking, wishlist/follow tasks, badge claim, and key-delivery follow-up. Includes verified quirks: Steam Guard code boxes that reject automated entry, the Game-details privacy setting that silently blocks badges, and registration CAPTCHA fallbacks. Free only; one account, one claim. |
| [costco-price-drop-adjustment](costco-price-drop-adjustment/) | Shopping / Deals | Watches recent Costco purchases for a price drop inside the 30-day price-adjustment window and prepares the claim: purchase ledger from receipts and order mail, same-channel price checks (online price never proves a warehouse claim), dated-promotion deadlines, online form or warehouse returns-counter packet, and refund tracking until the credit lands. Includes field lessons: fresh and by-weight items are not worth a trip, small drops only when already going. |
| [free-trial-tracker](free-trial-tracker/) | Shopping / Deals | Tracks free trials and discounted intro offers (Audible, streaming, software) so you extract full value and cancel before auto-renew: offer ledger with intro price schedule and bonus-credit spend-by dates, value-extraction plan, T-7/T-2/day-before reminders, cancel-vs-keep math, and retention-offer check. |
| [home-auto-insurance-comparison](home-auto-insurance-comparison/) | Insurance | Compare home + auto (+ umbrella) bundles on equal coverage: baseline from your current declarations pages, same target spec at every carrier, deductible variants with wind/hail scope in writing, pay-in-full and telematics conditions surfaced, totals annualized before ranking, and a no-gap switching checklist. Muse never binds or cancels. |
| [term-life-insurance-comparison](term-life-insurance-comparison/) | Insurance | Compare individual term life across captive agents, brokers, no-exam online underwriting, and employer group term: coverage sized from the household, health class stated on every quote, riders stripped before comparing, age-basis and borderline-lab underwriting mapped per carrier, and application gates that keep health answers, signing, and payment in the user's hands. |

## Install

**Fastest way:** send this repository's link to your Muse and say which skill you want — for example, "Install the microsoft-rewards-daily-tasks skill from https://github.com/ynorvo/muse-skills". Muse fetches the files and saves them as a custom skill for you.

Or do it manually:

1. Download the skill folder you want (`SKILL.md`, plus `skill.yaml` if present).
2. Send the files to your Muse and ask it to save them as a custom skill, or place them yourself under `~/workspace/custom-skills/<skill-name>/`.
3. Ask Muse in chat to run the skill. Each skill spells out which steps you must do yourself (first sign-in, mobile-app approvals); Muse never enters your password.

## Notes

- The Credit section in each skill is author attribution plus optional invite info. It doesn't affect any functionality; using it is entirely up to you.
- Automating Microsoft Rewards carries account risk; the skills state this plainly. Weigh it yourself before use.
