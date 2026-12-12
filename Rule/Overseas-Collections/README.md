# Surge 海外服务分流

## 规则顺序与维护

每天由 GitHub Actions 下载并校验，计划时间为北京时间 04:37，实际启动可能延迟。工作流摘要列出各表新增、删除及代表域名首条命中情况。手动运行可在修改清单后立即同步。脚本仅在本仓库的 Actions 环境将生成文件加入发布步骤，所有变更一次提交。

1. 局域网和 Apple 优先，然后匹配支付、1Password、GitHub API 和 AI，再处理广告选项、Steam 下载、DuckDuckGo、GitHub 和游戏。`dist/paypal.list` 从 [v2fly PayPal](https://github.com/v2fly/domain-list-community/blob/master/data/paypal) 筛选已核对的服务域名，并保留原有营销域名。国内支付核心域名按直连处理。Google Pay 留在 Google，Stripe 仍按 FINAL 组选择。域名分流不验证商家或网站身份。
2. `dist/steam-download.list` 走 DIRECT，先于游戏，客户端保留核心下载域名作为本地备用。`game-downloads.list` 为人工审核的基础项，另根据 [Sukka 下载表](https://ruleset.skk.moe/List/domainset/download.conf) 与 [v2fly Steam](https://github.com/v2fly/domain-list-community/blob/master/data/steam) 筛选具体下载主机。Gemini、Copilot 进 AI，`fast.com` 进测速。Netflix、Spotify、Telegram 在 Google 和 Microsoft 之前。
3. Google 包含 YouTube、YouTube Music、视频、短链和缩略图。`dist/spotify.list` 与 `dist/google.list` 包含域名和应用标识。来源为 [v2fly](https://github.com/v2fly/domain-list-community/tree/master/data) 及手动补充。`dist/microsoft.list` 使用 v2fly 与 [Sukka Microsoft](https://ruleset.skk.moe/List/non_ip/microsoft.conf)，排除整段共享 CDN。专用组之后再依次匹配国内媒体、国际媒体和 Gobal。具体筛选逻辑见 `services.py`，许可见 `LICENSE` 与 `LICENSE-v2fly`。
4. `services.py` 的 `routing_order` 只模拟公开域名顺序，使用已发布的 Apple、本仓库的 1Password 及专用应用规则。`sync.py` 检查首条匹配策略。不读取私人配置，不模拟 IP、应用进程、模块、通配符、DNS 或实际出口。

## 可选轻量广告表

`dist/ads-light.list` 由 [秋风 Only.Ads](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) 修改生成，只保留精确域名，去掉 IP、关键词和后缀规则，排除已知例外与部分登录支付主机。修改源代码见 `services.py`，该表单独沿用 [GPL-3.0](LICENSE-AWAvenue)。默认不启用。编辑 `ads-allow.list` 可排除已确认重试的主机并让其继续正常分流。上游下载或解析异常时，如已有旧版则保留并告警。

## 国际媒体和海外通用

采用仍有更新的 [SukkaW/Surge](https://github.com/SukkaW/Surge)；原样镜像 [stream](https://ruleset.skk.moe/List/non_ip/stream.conf) 和 [global](https://ruleset.skk.moe/List/non_ip/global.conf)，不合并。规则版权、来源与许可证见保留的文件头及 [AGPL-3.0](LICENSE)；对应源代码及构建脚本位于 [上游仓库](https://github.com/SukkaW/Surge)。两张表都是非 IP 类型。

在 Surge 现有专用应用和 Apple 直连之后、`GEOIP` 和 `FINAL` 之前引用：

```ini
RULE-SET,https://raw.githubusercontent.com/SHHBEST/surge/main/Rule/Overseas-Collections/dist/stream.list,国际媒体,extended-matching,no-resolve,update-interval=86400
RULE-SET,https://raw.githubusercontent.com/SHHBEST/surge/main/Rule/Overseas-Collections/dist/global.list,Gobal,no-resolve,update-interval=86400
```

不要把这两条追加在旧版同类规则之后：需要替换旧版两条大表，其余策略组和规则保持原样。`Gobal` 是现有配置中策略组的实际拼写。

工作流每天北京时间 04:37 拉取，也支持手动运行。校验来源标记、完整性、规则类型及代表域名；全部通过才提交。失败不推送，客户端继续使用上一版。媒体与海外通用表保留上游有意的关键词、区域后缀及部分客户端识别条目，具体服务例外应放在两张大表之前。

## 海外 AI

`dist/ai.list` 由 [Sukka AIGC](https://ruleset.skk.moe/List/non_ip/ai.conf)、[v2fly Google DeepMind](https://github.com/v2fly/domain-list-community/blob/master/data/google-deepmind)、[v2fly OpenAI](https://github.com/v2fly/domain-list-community/blob/master/data/openai) 和 `custom-ai.list` 每日生成。只导出精确域名和后缀，保留 `api.github.com` 给 Github。v2fly 按服务名筛选，跳过标记为广告和遥测的条目、正则和共享语音中继。新增专用主机可直接编辑 `custom-ai.list`，提交后等下次定时运行或手动运行工作流。

优先覆盖 ChatGPT、Codex、Gemini、Antigravity、NotebookLM、Flow、AI Studio 和 Workspace 的独立 AI 接口。另有 Claude、Grok、Perplexity、Copilot、Cursor、Windsurf、Mistral 等。参考 [OpenAI 网络说明](https://help.openai.com/en/articles/9247338)、[Google AI Pro](https://support.google.com/googleone/answer/14534406) 及 [Antigravity 网络说明](https://antigravity.google/docs/enterprise/)。企业文档列出的部分 AI 端点不一定被个人订阅使用。共享登录、Google 存储下载、支付和第三方 CDN 不整站并入 AI。域名规则不能区分同一 HTTPS 主机上的不同功能。

发布前模拟 Apple 直连、GitHub API、海外 AI、游戏、国际媒体、Gobal 与后续规则的优先级。覆盖常用应用、重叠域名和未知域名。模拟不上传个人配置，也不测设备匹配、真实 DNS 或节点可用性。

## 海外游戏

`dist/games.list` 由 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) 的平台表与 `custom-games.list` 生成，许可证见 `LICENSE-v2fly`。包含 Steam/Valve、PlayStation、Nintendo、Ubisoft、Blizzard/Battle.net、GOG、Rockstar、CD Projekt Red 与常用补充平台；只导出主机名，不导入上游标记的国区下载、广告或遥测项，也不纳入通用共享 CDN 的整个后缀。建议单行指向既有 `Steam` 组；这不是对所有联机 IP、UDP 或主机连接的覆盖保证。

Steam 下载单独直连。商店、PS5、Switch 和其他发行商仍按游戏策略选择。
