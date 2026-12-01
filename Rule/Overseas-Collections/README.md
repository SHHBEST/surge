# Surge 海外双规则集

采用仍有更新的 [SukkaW/Surge](https://github.com/SukkaW/Surge)；原样镜像 [stream](https://ruleset.skk.moe/List/non_ip/stream.conf) 和 [global](https://ruleset.skk.moe/List/non_ip/global.conf)，不合并。规则版权、来源与许可证见保留的文件头及 [AGPL-3.0](LICENSE)；对应源代码及构建脚本位于 [上游仓库](https://github.com/SukkaW/Surge)。两张表都是非 IP 类型。

在 Surge 现有专用应用和 Apple 直连之后、`GEOIP` 和 `FINAL` 之前引用：

```ini
RULE-SET,https://raw.githubusercontent.com/SHHBEST/surge/main/Rule/Overseas-Collections/dist/stream.list,国际媒体,extended-matching,no-resolve,update-interval=86400
RULE-SET,https://raw.githubusercontent.com/SHHBEST/surge/main/Rule/Overseas-Collections/dist/global.list,Gobal,no-resolve,update-interval=86400
```

不要把这两条追加在旧版同类规则之后：需要替换旧版两条大表，其余策略组和规则保持原样。`Gobal` 是现有配置中策略组的实际拼写。

工作流每天北京时间 04:37 拉取，也支持手动运行。校验来源标记、完整性、规则类型及代表域名；全部通过才提交。失败不推送，客户端继续使用上一版。媒体与海外通用表保留上游有意的关键词、区域后缀及部分客户端识别条目，具体服务例外应放在两张大表之前。

## 海外 AI

`dist/ai.list` 由 [Sukka AIGC](https://ruleset.skk.moe/List/non_ip/ai.conf) 的原始快照与 `custom-ai.list` 生成。只提取精确域名和后缀，并保留 `api.github.com` 给 GitHub 规则；不使用共享 IP、通用 `google.com` / `microsoft.com` 或宽泛关键词。覆盖 ChatGPT、Claude、Gemini、Grok、Perplexity、Copilot、Cursor、Windsurf、Mistral、Hugging Face 等；不能保证所有 AI 网站及其共享登录或 CDN 域名均被覆盖。建议放在 Google、Microsoft、海外通用之前。

发布前模拟 Apple 直连、GitHub API、海外 AI、游戏、国际媒体、Gobal 与后续规则的优先级。覆盖常用应用、重叠域名和未知域名。模拟不上传个人配置，也不测设备匹配、真实 DNS 或节点可用性。

## 海外游戏

`dist/games.list` 由 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) 的平台表与 `custom-games.list` 生成，许可证见 `LICENSE-v2fly`。包含 Steam/Valve、PlayStation、Nintendo、Ubisoft、Blizzard/Battle.net、GOG、Rockstar、CD Projekt Red 与常用补充平台；只导出主机名，不导入上游标记的国区下载、广告或遥测项，也不纳入通用共享 CDN 的整个后缀。建议单行指向既有 `Steam` 组；这不是对所有联机 IP、UDP 或主机连接的覆盖保证。

`game-downloads.list` 从 [Sukka 大文件下载规则](https://ruleset.skk.moe/List/domainset/download.conf) 选取 Steam、PlayStation、Nintendo、Ubisoft、Battle.net、GOG 和 Rockstar 的下载条目，另补 Steam 国区 CDN 与 [Switch / Switch 2 内容分发后缀](https://github.com/uklans/cache-domains/blob/master/nintendo.txt)。副本将清单内置于 `[Rule]`，置于海外游戏规则之前：已知下载走 `DIRECT`，商店等其他平台域名仍走 `Steam`。直连项不依赖在线订阅，工作流会检查下载与商店域名的匹配优先级。
