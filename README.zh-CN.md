[English](README.md) · __简体中文__

---

# Kindle 人民日报投递

利用 GitHub Actions 定时运行 Calibre，将《人民日报》和《阮一峰的网络日志》投递到 Kindle 邮箱。默认包含两个中文 Recipe：人民日报每天更新，聚合人民日报、经济日报与量子位；阮一峰周刊每周五更新。

> 本项目基于 bookfere.com 的 [Calibre News Delivery](https://bookfere.com/post/1107.html) 模板修改，遵循 GPL-3.0 许可。

## 快捷入口

 __[上传 Recipe](../../upload/master)__ | __[添加内置 Recipe](../../edit/master/recipe_list.txt)__ | __[更新定时](../../edit/master/.github/workflows/calibre-news.yml)__ | __[工作流](../../actions/workflows/calibre-news.yml)__ | __[环境变量](../../settings/environments)__ | [开启/关闭](../../settings/actions) | [删除](../../settings#danger-zone)

## 使用说明

1) 将本仓库 Fork 或克隆到自己的 GitHub 账号。
2) 进入 [设置](../../settings) > [Environments](../../settings/environments)，点击 "__New environment__"，创建名为 `calibre-news` 的环境。
3) 在该环境中添加以下 "__environment secrets__"。

|名称|必填|说明|示例|
|---|---|---|---|
|FROM|是|发件邮箱地址|xxx@gmail.com|
|TO|是|收件邮箱地址（Kindle 邮箱）|xxx@kindle.com|
|ENCRYPT|是|SMTP 加密方式|SSL|
|SECRET|是|SMTP 密码|xxxxxxxxxx|
|SMTP|是|SMTP 服务器|smtp.gmail.com|
|PORT|是|SMTP 端口|465|
|FORMAT|否|电子书格式（默认 epub）|epub|
|SIZE|否|附件大小上限，单位 MB（默认 25）|25|
|DAYS|否|构建产物保留天数（默认 90）|90|
|CF_ACCOUNT_ID|否|Cloudflare 账户 ID；配置后可向 R2 附加发布 EPUB|xxxxxxxx|
|CF_API_TOKEN|否|具备 R2 对象写入权限的 Cloudflare API Token|xxxxxxxx|
|R2_BUCKET|否|R2 存储桶名（默认 `kindle-rmrb`）|kindle-rmrb|

4) 在 "__[Actions](../../actions)__" 页面点击 [ __Kindle Chinese News Delivery__ > __Run workflow__ ] 测试。`target` 选择 `all` 会构建两个 Recipe，也可只选其中一个单独测试。

## 定时任务

工作流配置了两条 GitHub 定时（cron 使用 UTC）：

* 每天 03:30（北京时间 11:30）：人民日报、经济日报、量子位。
* 每天 09:00（北京时间 17:00）：当天最后时段，仅当尚未投递成功时执行，也覆盖量子位当天多批发布。

周报的定时在 Cloudflare Worker 面板：周五 01:05 UTC（北京时间 09:05），是周报唯一自动触发通道。原先 GitHub 的三条周报兜底（09:00 / 11:00 / 16:00）已删除：2026-12-05 周五 16:00 的兜底被延迟到周六 00:46，按新日期误判为新一期并重发；保留 Cloudflare 单一通道可以避免这类跨零点事故。

GitHub 的定时触发偶发丢失事件（例如 2026-12-02 的 Actions 故障），所以日报设了 11:30 和 17:00 两档，另有 Cloudflare 的 11:35 / 12:05 / 17:05 三档。投递成功后工作流写入投递标记：`.state/daily.txt` 是北京时间日期，`.state/weekly.txt` 是 ISO 周（如 `2026-W49`），后续时段读到相同键就立即退出，不会重复发信。投递失败不会写入标记，后续时段会重新执行一次。周报另有时钟校验：**北京时间不是周五时，自动触发的周报直接跳过**；UI 手动触发和 `force=true` 不受此限制。

从 Actions 页面手动触发**永远执行**（`target=all` 会发两本），不受标记影响。定时触发与外部派发才参与去重；外部派发必须在 inputs 里带 `source=cloudflare`，才会被按自动触发处理、不会重复发信。运行名称会显示 `Scheduled: master`、`Via Cloudflare: master` 或 `Manual: master`，便于在列表里区分来源——GitHub 的事件列只显示 `schedule` 或 `workflow_dispatch`，无法识别派发方是谁。所有触发方式共用 `concurrency: kindle-rmrb-delivery` 队列，同一时刻只允许一个运行，后到的运行在排队结束后才读取标记，因此多条触发通道并存也不会重复发信。

如需增加一条不依赖 GitHub 调度器的外部触发通道，可让外部定时器调用：

```
POST https://api.github.com/repos/n65312/kindle-rmrb/actions/workflows/calibre-news.yml/dispatches
Authorization: Bearer <具备 Actions: write 权限的 token>
{ "ref": "master", "inputs": { "target": "people_daily", "force": "false", "source": "cloudflare" } }
```

建议与 GitHub 定时错开 5 分钟以上：首发 11:35，另加 12:05 重试（若首发成功并写入标记，重试会被跳过），最后 17:05 兜底。12:05 重试用于应对 RSS 镜像在 11:35 尚未发布当日稿件的情况；具体 cron 见 `cloudflare-worker-crons.md`。

定时配置位于：

```
/.github/workflows/calibre-news.yml
```

cron 表达式使用 UTC 时间；例如希望每天北京时间 06:00 投递，应设置为 `0 22 * * *`，换算公式为 `UTC 时间 = 本地时间 − 时区偏移`。也可在 "__[Actions](../../actions)__" 页面手动触发。

## Recipe

放在仓库根目录的自定义 Recipe（`*.recipe`）会被自动处理。使用 Calibre 内置 Recipe 时，将标题（Recipe 文件中的 `Title` 属性）逐行写入 __[recipe_list.txt](recipe_list.txt)__。

封面图片放在 "__covers__" 目录，样式文件放在 "__styles__" 目录，文件名需与 Recipe 标题或文件名一致。注意 `generate_cover.py` 每次运行都会重新生成 `covers/people_daily.png`（北京时间当天）和 `covers/ruanyifeng.png`（所在 ISO 周的周五，即期次日期）；样式文件可能被 Send to Kindle 服务忽略。建议先在本地测试 Recipe 再上传。

封面采用浅色底、深色字。配色从十六套人工调校的色板中按日期确定性抽取，因此每天视觉上都有变化，而任意组合的文字对比度均不低于 4.5:1；两张封面始终取不同色相。人民日报的书法标题原为白色笔画，渲染时会重新着色为当前色板的墨色。

## 存储

每次运行只上传一个 `books.txt` 文件名清单到 Actions Artifacts，记录当期生成的电子书文件名；**不再保存 EPUB 二进制文件**，默认保留 90 天。可在 "__[Artifact and log retention](../../settings/actions#retention-header)__" 或通过环境变量 `DAYS` 修改保留期限。EPUB 仍通过 `calibre-smtp` 发到 Kindle；Artifacts 不再提供电子书下载，超过附件大小限制的文件也不会被保存。

## 邮件主通道 + R2 附加书架

邮件仍是唯一的主投递通道：`.state/daily.txt` / `.state/weekly.txt` 只表示「邮件已投递」，R2 上传是**幂等附加动作**，不参与去重，失败也不会触发邮件重发。R2 使用按期的稳定键 `daily/YYYY-MM-DD.epub`（日报日期）、`weekly/YYYY-Www.epub`（周刊 ISO 周），重跑覆盖同一对象，不会产生重复书。

配置上面的 `CF_ACCOUNT_ID`、`CF_API_TOKEN`（可选 `R2_BUCKET`）后，每次发信成功后会把 EPUB 同步到 R2。未配置这两个 secret 时，工作流只输出警告并跳过 R2，不影响邮件。

`opds-worker/` 提供动态 OPDS 目录：它每次请求都实时列出 R2 中现存的 EPUB，因此 90 天生命周期删除旧对象后，目录不会出现死链。部署方式：

```
cd opds-worker
npx wrangler login
npx wrangler deploy
```

R2 生命周期（按 90 天自动清理旧对象）：

```
npx wrangler r2 bucket lifecycle set kindle-rmrb --file r2-lifecycle.json
```

KOReader 订阅地址是 Worker 的 `/opds.xml`。OPDS 属于**拉取**通道：默认需要手动点下载；若要自动拉取，可在 KOReader 中安装支持 auto-sync 的 OPDS 插件。

## 稿件日期校验

人民日报采用三级降级链（`feed_sources.py`）：`feedx.net` RSS → `plink.anyfeeder.com` 镜像 → 抓取 `paper.people.com.cn` 官方电子版版面索引并生成临时 RSS。配方会为每个候选源在 `article_dates.txt` 写入 `人民日报@源名` 的「当日文章数」和「最新文章日期」，发信时只使用第一个有当天稿件的源。工作流在发信前校验：**任一人民日报来源有当天文章即通过**；全部来源都没有时本次不发信、不写投递标记，12:05 重试与 17:05 最后时段会自动再试，避免把昨天的报纸当成今天的推送。

## 说明

Recipe 依赖第三方 RSS 源，可用性取决于对应网站。

## 相关链接

* [Recipe API 文档（英文）](https://manual.calibre-ebook.com/news_recipe.html)
* [Calibre 内置 Recipe（英文）](https://github.com/kovidgoyal/calibre/tree/master/recipes)
* [如何编写 Recipe（英文）](https://manual.calibre-ebook.com/news.html)

## 许可证

[GNU General Public License v3.0](LICENSE)
