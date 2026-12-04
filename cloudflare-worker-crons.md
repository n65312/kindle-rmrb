# Cloudflare dispatch Worker cron 调整记录

线上 Worker：`kindle-rmrb-dispatch.niu-nn.workers.dev`

当前目标配置（与 GitHub Actions 的两档日报时段对齐）：

| 用途 | cron (UTC) | 北京时间 |
|---|---|---|
| 日报 1 | `35 3 * * *` | 11:35 |
| 日报 2 | `5 9 * * *` | 17:05 |
| 周刊 | `5 1 * * FRI` | 周五 09:05 |

已从配置中移除原日报主触发 `5 0 * * *`（08:05），并把原 `35 8 * * *`（16:35）改为 `5 9 * * *`（17:05）。

Worker 内按 `event.cron` 决定 `target` 的逻辑不变：两条日报 cron 走 `people_daily`，`5 1 * * FRI` 走 `ruanyifeng`；dispatch body 必须继续带 `source: 'cloudflare'`，否则会被当成 UI 手动触发而绕过去重。

因本机没有 Cloudflare API Token 且线上 Worker 源码不在本仓库，此文件只记录应在 Cloudflare 面板中设置的最终 cron；线上配置请以面板实际值为准。
