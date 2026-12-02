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

4) 在 "__[Actions](../../actions)__" 页面点击 [ __Kindle RMB News Delivery__ > __Run workflow__ ] 测试。`target` 选择 `all` 会构建两个 Recipe，也可只选其中一个单独测试。

## 定时任务

工作流配置了两个定时：

* 每天 UTC 22:30（北京时间 06:30）：人民日报、经济日报、量子位。
* 每周五 UTC 01:00（北京时间 09:00）：阮一峰的网络日志。

定时配置位于：

```
/.github/workflows/calibre-news.yml
```

cron 表达式使用 UTC 时间；例如希望每天北京时间 06:00 投递，应设置为 `0 22 * * *`，换算公式为 `UTC 时间 = 本地时间 − 时区偏移`。也可在 "__[Actions](../../actions)__" 页面手动触发。

## Recipe

放在仓库根目录的自定义 Recipe（`*.recipe`）会被自动处理。使用 Calibre 内置 Recipe 时，将标题（Recipe 文件中的 `Title` 属性）逐行写入 __[recipe_list.txt](recipe_list.txt)__。

封面图片放在 "__covers__" 目录，样式文件放在 "__styles__" 目录，文件名需与 Recipe 标题或文件名一致。注意 `generate_cover.py` 每次运行都会重新生成带当天日期的 `covers/people_daily.png` 和 `covers/ruanyifeng.png`；样式文件可能被 Send to Kindle 服务忽略。建议先在本地测试 Recipe 再上传。

封面采用浅色底、深色字。配色从十六套人工调校的色板中按日期确定性抽取，因此每天视觉上都有变化，而任意组合的文字对比度均不低于 4.5:1；两张封面始终取不同色相。人民日报的书法标题原为白色笔画，渲染时会重新着色为当前色板的墨色。

## 存储

所有转换后的电子书会打包存放在 Actions 的 Artifacts 中，可在每次工作流记录的详情页下载，默认保留 90 天。可在 "__[Artifact and log retention](../../settings/actions#retention-header)__" 或通过环境变量 `DAYS` 修改保留期限。超过附件大小限制的文件不会通过邮件发送，需要从 Artifacts 手动下载。

## 说明

Recipe 依赖第三方 RSS 源，可用性取决于对应网站。

## 相关链接

* [Recipe API 文档（英文）](https://manual.calibre-ebook.com/news_recipe.html)
* [Calibre 内置 Recipe（英文）](https://github.com/kovidgoyal/calibre/tree/master/recipes)
* [如何编写 Recipe（英文）](https://manual.calibre-ebook.com/news.html)

## 许可证

[GNU General Public License v3.0](LICENSE)
