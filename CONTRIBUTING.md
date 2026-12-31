# Contributing

Thanks for helping keep these lists accurate. Small, verified fixes are the most valuable contribution.

## Ground rules

- **Verify against the official page.** Every offer, date, and age limit must come from the merchant's or sponsor's own page or official rules — not a deal blog. Link the source in your PR description.
- **No personal data.** Never include emails, account numbers, addresses, invite codes tied to your account, or screenshots showing them. Referral links are maintainer-only and must be disclosed as referrals.
- **Free means free.** Sweepstakes entries must not require a purchase. If official rules prohibit automated or robotic entry, the row goes in the manual-only section.
- **Dates in ISO format** (`2027-02-14`), amounts state whether tax is included.

## How review works

Every PR gets an automated check (`scripts/validate_repo.py`: skill frontmatter, table columns, internal links, secret scan) and an AI review from CodeRabbit. Docs-only PRs that pass both can auto-merge. Changes under `.github/` or `scripts/` always need the maintainer's approval.

## Branches and deployment

- `main` is the live site at the repo root. `dev` is the preview at `/dev/`.
- `.github/workflows/pages.yml` builds both branches on every push to `main` or `dev`.
- **Keep `main` and `dev` in sync for workflows and `_config.yml`.** A push to `dev` runs the workflow file on `dev`, not on `main`. Change a workflow on `main` first, then merge `main` into `dev`. Otherwise the dev deploy uses the old workflow (for example, the step that sets the dev `baseurl`).

## Adding a skill

One folder per skill at the repo root, containing `SKILL.md` with frontmatter `name` matching the folder and a double-quoted `description`. No hardcoded personal information, no credentials, and state plainly which steps the user must do themselves.
