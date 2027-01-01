# The rules in English

Claude runs the Korean files in [`skills`](../../skills). These are full English translations for people who want to read or change the rules. If the two differ, the Korean file is the one in use.

| English | Korean file in use |
|---|---|
| [Buffett Village: one company, step by step](village.md) | [`skills/village/references/company.md`](../../skills/village/references/company.md). The door itself, [`skills/village/SKILL.md`](../../skills/village/SKILL.md), is a short table that sends each request to one guide |
| [Qualitative analysis](qualitative-analysis.md) | [`skills/qualitative-analysis/SKILL.md`](../../skills/qualitative-analysis/SKILL.md) |
| [Quantitative analysis](quantitative-analysis.md) | [`skills/quantitative-analysis/SKILL.md`](../../skills/quantitative-analysis/SKILL.md) |
| [Buy/sell](buy-sell.md) | [`skills/buy-sell/SKILL.md`](../../skills/buy-sell/SKILL.md) |
| [ETF analysis](etf-analysis.md) | [`skills/village/references/etf.md`](../../skills/village/references/etf.md) |
| [REITs (Korea and US)](../../skills/village/references/reit-language.md) | [`skills/village/references/reit.md`](../../skills/village/references/reit.md) |
| [Korean preferred shares](../../skills/village/references/preferred-language.md) | [`skills/village/references/preferred.md`](../../skills/village/references/preferred.md) |
| [Korean holding companies](../../skills/village/references/holding-language.md) | [`skills/village/references/holding.md`](../../skills/village/references/holding.md) |
| [Asset-rich stocks](../../skills/village/references/asset-language.md) | [`skills/village/references/asset.md`](../../skills/village/references/asset.md) |
| [Where to look, by question](qualitative-analysis/sources.md) | [`skills/qualitative-analysis/references/sources.md`](../../skills/qualitative-analysis/references/sources.md) |
| [Where each number comes from](quantitative-analysis/sources.md) | [`skills/quantitative-analysis/references/sources.md`](../../skills/quantitative-analysis/references/sources.md) |
| [Industries and peers](quantitative-analysis/industries.md) | [`skills/quantitative-analysis/references/industries.md`](../../skills/quantitative-analysis/references/industries.md) |
| [Industry cycles](buy-sell/cycles.md) | [`skills/buy-sell/references/cycles.md`](../../skills/buy-sell/references/cycles.md) |
| [Choosing a price index](buy-sell/cycle-items.md) | [`skills/buy-sell/references/cycle-items.md`](../../skills/buy-sell/references/cycle-items.md) |

Paths such as `references/five-forces.md` inside the rules are in the folder of the same name here, for example [`qualitative-analysis/five-forces.md`](qualitative-analysis/five-forces.md). `references/language.md` is already in English and lives in each skill. Comments in the Python scripts are still in Korean.

## Making a change
1. Pull requests in English are fine. Edit the English file here, and the Korean one too if you can. If you can't, say so in the pull request.
2. Script checks:
   ```
   python3 skills/quantitative-analysis/scripts/render_report.py --self-test
   python3 skills/qualitative-analysis/scripts/render_quality.py --self-test
   python3 skills/quantitative-analysis/scripts/industry.py --self-test
   python3 skills/buy-sell/scripts/sales_growth.py self-test
   python3 skills/buy-sell/scripts/price_lines.py self-test
   python3 skills/buy-sell/scripts/filings_world.py
   for f in tbv owner_earnings cycle_pick cycle_stage signals render_list; do python3 skills/buy-sell/scripts/$f.py --self-test; done
   ```
3. Don't change formulas or thresholds without saying why in the pull request.
