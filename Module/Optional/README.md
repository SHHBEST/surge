# Surge 可选模块与上游选择

审核日期：2026-12-02（北京时间）。每个模块单独安装、单独开关。模块内容优先于主配置规则；建议一次只试一个，出问题先关闭该模块。不含主配置、凭据、证书或 iPhone 专用 MITM 脚本。

| 模块 | 类型 | 建议 |
| --- | --- | --- |
| [Apple 服务漏分补丁](https://raw.githubusercontent.com/SHHBEST/surge/main/Module/Optional/Apple-Service-Routing.sgmodule) | 固定的 5 条规则；无外部依赖 | 给仍使用旧 Apple 规则集的配置补 iCloud、CloudKit 和部分 App Store 入口。默认使用已存在的 `Apple` 策略，可修改；已加补丁的桌面副本不用再开。 |
| [GitHub API 独立分流](https://raw.githubusercontent.com/SHHBEST/surge/main/Module/Optional/GitHub-API-Routing.sgmodule) | 固定的一条规则；无外部依赖 | 仅当希望 `api.github.com` 跟 GitHub、而不是跟 AI 策略走时启用。默认策略名为 `Github`。若使用 Copilot，先确认 GitHub 和 AI 两个出口的组合是否合适。 |
| [Sukka No-Drop](https://raw.githubusercontent.com/SHHBEST/surge/main/Module/Optional/Sukka-No-Drop.sgmodule) | Mac 可选；规则由 Surge 直接向作者更新（86400 秒） | 有 PCDN 流量干扰时再试；上游也会限制 YouTube 视频 CDN 的 UDP，可能改变 QUIC/视频表现。不镜像、不合包、不运行更新脚本。 |

在 Surge 的「模块」中通过 URL 安装所选 `.sgmodule`，安装后用开关控制。iPhone 和 Mac 的启用状态独立；不需要在 Mac 为这些模块开 MITM。

## 上游审核

| 来源 | 结论 |
| --- | --- |
| [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) | 仓库已归档。现有多条分流仍可用，不全量替换。核对 `Apple.list` 实际响应为 68 行，头部仍声明 1615 条；没有覆盖实测漏分的 iCloud、CloudKit 和 App Store 域名，不以头部数量判断覆盖。 |
| [SukkaW/Surge](https://github.com/SukkaW/Surge) 与 [配置文章](https://blog.skk.moe/post/i-have-my-unique-surge-setup/) | 采用具体规则优先及分开管理的思路。Apple 上游另有 [apple_services.conf](https://ruleset.skk.moe/List/non_ip/apple_services.conf)，含宽泛域名及进程匹配；不直接放到顶部，避免盖过已有推送和 iCloud 内容直连。仅为 No-Drop 提供作者直连包装模块。 |
| [AWAvenue 秋风](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) | 验证 `Only.Ads` 规则文件可下载，版本 `1.7.9-release`、2026-11-23，含域名与 IP 规则。可选 [作者原生模块](https://raw.githubusercontent.com/TG-Twilight/AWAvenue-Ads-Rule/main/Filters/AWAvenue-Ads-Rule-Surge-module-Only.Ads.sgmodule) 不需要 MITM，但包含 `pre-matching`，优先级高，也含 Apple 广告域名。默认不加；如果要保留主配置优先级，优先自行引用 [作者原生 RULE-SET](https://raw.githubusercontent.com/TG-Twilight/AWAvenue-Ads-Rule/main/Filters/AWAvenue-Ads-Rule-Surge-RULE-SET-Only.Ads.list)，放在推送、局域网和明确直连例外之后。不要把模块版和 RULE-SET 版同时装。 |
| [anti-AD](https://github.com/privacy-protection-tools/anti-AD) | 已取到 Surge 版，头部约 10 万条。适合明确需要广覆盖的环境，不与秋风叠加；不是手机 HTTPS 开屏重写的替代品。 |
| [墨鱼](https://github.com/ddgksf2013/ddgksf2013) | 保留 iPhone 上现有模块。README 的开屏链接是 Quantumult X 入口，本次获取已返回 HTML 导航页，不当作 Surge 更新源。没有检查 iPhone 已安装模块的实际订阅 URL，不建议换源。 |
| [deezertidal](https://github.com/deezertidal/Surge_Module) | 索引中的开屏融合模块可下载，含 MITM、响应体重写以及大量脚本；不是墨鱼既有订阅的等价替代，不放进 Mac。 |
| [Rabbit-Spec](https://github.com/Rabbit-Spec/Surge) | 提供面板和专项增强。当前配置已引用其 Flush DNS；不叠加辅助脚本、DNS 或 QUIC 模块，以免覆盖现有网络设置。 |
| [ACL4SSR](https://github.com/ACL4SSR/ACL4SSR) | 以 Clash 配置/规则及模板为主；没有必要为现有 Surge 策略转换整套模板。 |

## 核对分流

[Surge 规则](https://manual.nssurge.com/rules/overview.html)普通规则从上往下，第一个命中生效；`pre-matching`、临时规则和模块顶部注入要另看。查看请求详情时，同时看「匹配规则 / 来源」和「最终策略」：策略组可把流量交给子组或节点，最终节点名称不同并不表示规则被跳过。仅按域名模拟也不能复现所有应用进程、HTTP User-Agent 或 IP-only 连接；iPhone 上以该请求的实际记录为准。
