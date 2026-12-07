__English__ · [简体中文](README.zh-CN.md)

---

# Kindle Chinese News Delivery

Scheduled Calibre news delivery to Kindle via GitHub Actions. Two Chinese recipes are included by default: 人民日报 (daily, aggregating 人民日报, 经济日报 and 量子位) and 阮一峰的网络日志 (Ruanyifeng's weekly digest, published on Fridays).

> Based on the [Calibre News Delivery](https://bookfere.com/post/1107.html) template by bookfere.com, distributed under GPL-3.0.

## Shortcut

 __[Upload Recipe](../../upload/master)__ | __[Update Schedule](../../edit/master/.github/workflows/calibre-news.yml)__ | __[Workflow](../../actions/workflows/calibre-news.yml)__ | __[Environments](../../settings/environments)__ | [Enable/Disable](../../settings/actions) | [Destroy](../../settings#danger-zone)

## Setup

1) Fork or clone this repository into your own GitHub account.
2) Navigate to [ [Settings](../../settings) > __[Environments](../../settings/environments)__ ] in your project.
3) Click "__New environment__" to create a new environment named `calibre-news`.
4) Add the required "__environment secrets__" to the environment as follows.

|Name|Required|Description|Example|
|---|---|---|---|
|FROM|Yes|Your email address|xxx@gmail.com|
|TO|Yes|Destination email address|xxx@kindle.com|
|ENCRYPT|Yes|SMTP encryption method|SSL|
|SECRET|Yes|SMTP password|xxxxxxxxxx|
|SMTP|Yes|SMTP server|smtp.gmail.com|
|PORT|Yes|SMTP port|465|
|FORMAT|No|The ebook format (default is epub)|epub|
|SIZE|No|Attachment size limit (default is 25MB)|25|
|DAYS|No|Ebook retention period (default is 90 days)|90|

5) Navigate to "__[Actions](../../actions)__" and click [ __Kindle Chinese News Delivery__ > __Run workflow__ ] to test. Choose the target: `all` builds both recipes, or select a single recipe to test it in isolation.

## Schedule

All automatic scheduling is done by the Cloudflare Worker; GitHub Actions only executes the workflow and no longer declares `on.schedule`. Observed drift for deployed Cloudflare slots is 13–60 seconds, while GitHub schedules were delayed by 13 minutes to 8h46m and once crossed midnight to resend the same weekly issue, so they were removed.

| Purpose | cron (UTC) | Beijing time |
|---|---|---|
| Daily first attempt | `35 3 * * *` | 11:35 daily |
| Daily retry | `5 4 * * *` | 12:05 daily |
| Daily backstop | `5 9 * * *` | 17:05 daily |
| Weekly first attempt | `5 1 * * FRI` | 09:05 Friday |

The same-day weekly backstop `5 9 * * FRI` (17:05 Friday) has been added in the Cloudflare dashboard. It dedupes on the same ISO week and keeps the Friday guard; if delayed to Saturday it skips rather than resending. The Worker's cron→target mapping was deployed in the dashboard on 12-06 (version hash changed); verify it in Workers Logs at the next Friday 17:05 slot. A repository change alone does not deploy it; see `cloudflare-worker-crons.md` for the live status.

Daily slots send `target=people_daily`, weekly sends `target=ruanyifeng`; external dispatches must include `source=cloudflare` to be treated as automatic and deduped. After a successful send the workflow commits a delivery marker: a Beijing calendar day in `.state/daily.txt`, an ISO week such as `2026-W49` in `.state/weekly.txt`. It now also writes `.state/daily.time` / `.state/weekly.time` with the Beijing-time instant in ISO 8601; skip notices render it as `已在 2026 年 12 月 6 日 （11:39:50）投递成功`. If the `.time` file is absent (older records or manual removal), the notice shows only the date: `已在 2026 年 12 月 6 日 投递成功`. A failed send leaves no marker, so the next slot retries. The weekly digest also has a clock guard: **automatic weekly runs are skipped unless it is Friday in Beijing time**. UI dispatches and `force=true` are exempt.

A dispatch from the Actions UI **always runs** (`target=all` sends both books) and ignores the marker. Run names read `Via Cloudflare: master` or `Manual: master`. Every trigger shares the `concurrency: kindle-rmrb-delivery` queue, so a queued run reads the marker only after the running one has written it.

To add another external trigger:

```
POST https://api.github.com/repos/n65312/kindle-rmrb/actions/workflows/calibre-news.yml/dispatches
Authorization: Bearer <token with Actions: write>
{ "ref": "master", "inputs": { "target": "people_daily", "force": "false", "source": "cloudflare" } }
```

Cron expressions use UTC; Beijing time = UTC + 8. Schedules live in the Cloudflare Worker dashboard; the repository only contains the note `cloudflare-worker-crons.md`. You can also trigger the delivery manually on the "__[Actions](../../actions)__" page.

## Recipe

Custom recipes (`*.recipe`) placed in the repository root are processed automatically. Calibre built-in recipes are not used; add a `.recipe` file to the repository root instead.

人民日报 uses a three-tier fallback (`feed_sources.py`): the `feedx.net` RSS mirror, the `plink.anyfeeder.com` mirror, and finally a local RSS generated from the official `paper.people.com.cn` e-paper index. The recipe records a `人民日报@source` row per candidate in `article_dates.txt`; the workflow accepts the edition if **any** People's Daily source has articles dated today, and uses the first fresh source for the EPUB.

A cover image can be placed in the "__covers__" folder and a style file in the "__styles__" folder; both filenames must match the recipe **filename** without its extension (for example `people_daily.recipe` → `covers/people_daily.png`), not its `Title` attribute. Note that `generate_cover.py` regenerates both covers on every run: `covers/people_daily.png` uses the Beijing calendar day, while `covers/ruanyifeng.png` uses the Friday of the current ISO week (the issue date), so a delayed backstop cannot label an old issue with the following day's date. The style may be ignored by the Send to Kindle service.

Covers use a light background with dark ink text. The colour pair is chosen from sixteen hand-tuned palettes, seeded by the date, so each day looks different while every combination keeps a contrast ratio above 4.5:1. The two covers are always picked from different hues. The People's Daily brush masthead is stored as white strokes and recoloured to the palette ink at render time.

Test recipes locally before uploading them to avoid failed conversions.

## Storage

Each run uploads only a `books.txt` manifest to Actions artifacts, listing the generated ebook filenames; EPUB binaries are no longer stored. Files are retained for up to 90 days by default.

You can change the retention period in "__[Artifact and log retention](../../settings/actions#retention-header)__" or through the `DAYS` environment secret (see [Setup](#setup)). EPUBs are delivered by email to Kindle only; there is no R2 or OPDS channel. Artifacts no longer contain downloadable books, including files exceeding the attachment size limit.

## Notice

Recipes fetch third-party RSS feeds; availability depends on the source websites.

## Links

* [API documentation for recipes](https://manual.calibre-ebook.com/news_recipe.html)
* [Calibre recipe repository](https://github.com/kovidgoyal/calibre/tree/master/recipes)
* [Adding your favorite news website](https://manual.calibre-ebook.com/news.html)

## License

[GNU General Public License v3.0](LICENSE)
