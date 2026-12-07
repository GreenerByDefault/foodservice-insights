# Categorization: GBD's open questions

## Context

GBD's first rulings landed in the prompts and in a 399-row cache fix (`fixes.sql`). The questions
below were left open: GBD's answers were ambiguous or conflicting, or the sweep found cases no
question covered. Everything that names a product lives in the gitignored
`python/lab/client_work/gbd_rulings/`: `answers.md` (GBD's answers), `sweep.py`, `reviewed.csv`
and `fixes.sql`. The repo is public, so this plan holds IDs and rules, never a product name.

## Decisions

### Questions for GBD

Send them with a note that unspecified non-dairy milk has its own factor (P2).

- **Q1. Unspecified non-dairy milk (P2).** GBD wrote "for unspecified non dairy milks, assume
  oat". We kept `Unspecified non dairy milk` (#472), whose factor is the mean of the four named
  plant milks (0.8075 US / 0.6925 Europe, against Oat Milk's 0.89 / 0.62). If they still want oat:
  the match prompt's non-dairy milk line, P2's row, and one dairy-free milk in `sweep.py`'s `X`.
- **Q2. Vegan ice cream.** There is no plant-based ice cream category. About 7 rows are No
  Matches Found, 4 take their milk's category (Oat Milk, Almond/Coconut Milk). Options:
  A, its plant milk's category (our recommendation: it counts toward the plant share); B, No
  Matches Found. Sorbet stays No Matches Found either way.
- **Q3. Cream soups that name a meat.** GBD agreed to S3, which made lobster bisque Milk, but
  chose S1 B (a soup is its meat). Eric ruled that the meat wins: cream of chicken is Poultry,
  every clam chowder Fish & Mollusks, lobster bisque Shellfish. Confirm.
- **Q4. Vegan dishes of rice, noodles, pasta or vegetables.** GBD's V1 makes a vegan main that
  names no protein Plant-based Meats, but their F1.12 and P4 make vegan noodles and vegan fried
  rice No Matches Found. The prompt reconciles them: Plant-based Meats only for a dish that
  usually has meat. Confirm; three verified pasta primavera rows are still Plant-based Meats.
- **Q5. Meat-flavored instant noodles.** Chicken-flavor noodle pots are mostly Poultry, but
  F1.12 suggests a flavor is not meat. Ask whether they are No Matches Found.
- **Q6. Meat loaf GBD labeled Beef.** M3 (Pork for meat loaf that names no meat) moved 8 rows
  GBD had labeled Beef. Rows that hint at beef (grass-fed, wagyu) stayed Beef. Confirm.

### How an answer becomes a change

As in the first round: each answer is a prompt rule and an `UPDATE` over every verified row it
covers. Rows a regex can't pick out go in `sweep.py`'s `NAMED`, under the question's ID.

## PR 1: Apply GBD's answers to the open questions

1. Check `fixes.sql` has run and `just pull-caches` followed: `reviewed.csv`'s products should
   all have their `correct_category` in the pulled cache.
2. Point `sweep.py`'s `CACHE` at the pulled cache, so it emits only new changes.
3. Add each answer to `sweep.py` and run it:
   `uv run python -I python/lab/client_work/gbd_rulings/sweep.py`. Read every row of
   `reviewed.csv`.
4. Generate the SQL, wrapped per `docs/runbooks/write-to-the-database-by-hand.md`:
   `uv run python -m gbd_foodservice_insights_lab.categorization.model_eval fixes
   python/lab/client_work/gbd_rulings/reviewed.csv`. Run it, then `just pull-caches`.
5. `score` the latest run in `client_work/model_eval/` to re-baseline, then edit the prompts
   with generic examples: check none normalizes to a cached product name.
6. `run --models claude-haiku-5-5 claude-sonnet-5-5` (~$1) and compare against step 5.

## Verification

- `just lint && just check && just test`.
- Random-row accuracy holds within a point; the eval's `report.md` goes in the PR description.
