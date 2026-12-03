__English__ · [简体中文](README.zh-CN.md)

---

# Kindle Chinese News Delivery

Scheduled Calibre news delivery to Kindle via GitHub Actions. Two Chinese recipes are included by default: 人民日报 (daily, aggregating 人民日报, 经济日报 and 量子位) and 阮一峰的网络日志 (Ruanyifeng's weekly digest, published on Fridays).

> Based on the [Calibre News Delivery](https://bookfere.com/post/1107.html) template by bookfere.com, distributed under GPL-3.0.

## Shortcut

 __[Upload Recipe](../../upload/master)__ | __[Add Built-in Recipe](../../edit/master/recipe_list.txt)__ | __[Update Schedule](../../edit/master/.github/workflows/calibre-news.yml)__ | __[Workflow](../../actions/workflows/calibre-news.yml)__ | __[Environments](../../settings/environments)__ | [Enable/Disable](../../settings/actions) | [Destroy](../../settings#danger-zone)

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

Six cron entries are configured in the workflow file (cron uses UTC):

* Daily at 22:30 UTC (06:30 Beijing time): 人民日报, 经济日报 and 量子位.
* Daily at 03:30 UTC (11:30 Beijing time): backstop slot, runs only when that day's edition has not been delivered yet.
* Daily at 08:30 UTC (16:30 Beijing time): second backstop, same rule.
* Weekly on Friday at 01:00 UTC (09:00 Beijing time): 阮一峰的网络日志.
* Weekly on Friday at 03:00 UTC (11:00 Beijing time): first weekly backstop, runs only when that week's digest has not been delivered yet.
* Weekly on Friday at 08:00 UTC (16:00 Beijing time): second weekly backstop, same rule.

GitHub drops scheduled events from time to time (for example during the Actions incident on 2026-12-02), so both the daily edition and the weekly digest have two backstop slots. After a successful send the workflow commits the date to `.state/daily.txt` (`.state/weekly.txt` for the weekly digest); the later slots read that file and exit immediately, so nothing is delivered twice. A failed send leaves no marker, so the next slot retries.

A dispatch from the Actions UI **always runs** (`target=all` sends both books) and ignores the marker. Schedules and external dispatches are deduped; an external caller must send `source=cloudflare` in the inputs so it is treated as automatic and cannot double-send. Run names read `Scheduled: master`, `Via Cloudflare: master` or `Manual: master`, which makes the origin visible in the list — the event column shows `schedule` or `workflow_dispatch` but cannot identify which caller sent a dispatch. Every trigger shares the `concurrency: kindle-rmrb-delivery` queue, so only one run executes at a time and a queued run reads the marker only after the running one has written it.

To add an external trigger that does not depend on GitHub's scheduler:

```
POST https://api.github.com/repos/n65312/kindle-rmrb/actions/workflows/calibre-news.yml/dispatches
Authorization: Bearer <token with Actions: write>
{ "ref": "master", "inputs": { "target": "people_daily", "force": "false", "source": "cloudflare" } }
```

Offset it from the GitHub schedule by at least five minutes (for example 06:35 Beijing time) to avoid pointless queuing.

You can change them here:

```
/.github/workflows/calibre-news.yml
```

Please refer to the "__[schedule](https://docs.github.com/en/actions/using-workflows/events-that-trigger-workflows#schedule)__" documentation to specify an appropriate time. The cron expression uses UTC; for example, to deliver at 06:00 Beijing time (UTC+8) every day, use `0 22 * * *`, calculated as `UTC Time = Local Time − Offset`.

You can also trigger the delivery manually on the "__[Actions](../../actions)__" page.

## Recipe

Custom recipes (`*.recipe`) placed in the repository root are processed automatically. For Calibre built-in recipes, add their titles (found in the `Title` attribute of the recipe file) to __[recipe_list.txt](recipe_list.txt)__, one title per line.

A cover image can be placed in the "__covers__" folder and a style file in the "__styles__" folder; both filenames must match the recipe **filename** without its extension (for example `people_daily.recipe` → `covers/people_daily.png`), not its `Title` attribute. Note that `generate_cover.py` regenerates `covers/people_daily.png` and `covers/ruanyifeng.png` with the current date on every run; the style may be ignored by the Send to Kindle service.

Covers use a light background with dark ink text. The colour pair is chosen from sixteen hand-tuned palettes, seeded by the date, so each day looks different while every combination keeps a contrast ratio above 4.5:1. The two covers are always picked from different hues. The People's Daily brush masthead is stored as white strokes and recoloured to the palette ink at render time.

Test recipes locally before uploading them to avoid failed conversions.

## Storage

All converted ebooks are stored as Actions artifacts; find and download them in the job details of each workflow record. Files are retained for up to 90 days by default.

You can change the retention period in "__[Artifact and log retention](../../settings/actions#retention-header)__" or through the `DAYS` environment secret (see [Setup](#setup)). Files exceeding the attachment size limit are not sent by email and must be downloaded from Artifacts manually.

## Notice

Recipes fetch third-party RSS feeds; availability depends on the source websites.

## Links

* [API documentation for recipes](https://manual.calibre-ebook.com/news_recipe.html)
* [Calibre recipe repository](https://github.com/kovidgoyal/calibre/tree/master/recipes)
* [Adding your favorite news website](https://manual.calibre-ebook.com/news.html)

## License

[GNU General Public License v3.0](LICENSE)
