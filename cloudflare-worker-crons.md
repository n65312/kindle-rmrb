# Cloudflare dispatch Worker cron 调整（本地未应用）

线上 Worker：`kindle-rmrb-dispatch.niu-nn.workers.dev`

当前 Cloudflare cron 使用 `1=周日 … 7=周六`，但星期缩写写法无歧义；保持 `FRI`。

| 用途 | 原 cron (UTC) | 新 cron (UTC) | 北京时间 |
|---|---|---|---|
| 日报主触发 | `35 22 * * *` | `5 0 * * *` | 08:05 |
| 日报兜底 1 | `35 3 * * *` | 不变 `35 3 * * *` | 11:35 |
| 日报兜底 2 | `35 8 * * *` | 不变 `35 8 * * *` | 16:35 |
| 周刊 | `5 1 * * FRI` | 不变 `5 1 * * FRI` | 周五 09:05 |

Worker 内按 `event.cron` 决定 `target` 的逻辑不变：三条日报 cron 走 `people_daily`，`5 1 * * FRI` 走 `ruanyifeng`；dispatch body 必须继续带 `source: 'cloudflare'`，否则会被当成 UI 手动触发而绕过去重。

因本机没有 Cloudflare API Token 且线上 Worker 源码不在本仓库，此文件只记录应修改的 cron；线上配置尚未更改。
