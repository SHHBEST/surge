# 常用海外 · Surge 规则集

这是一个可直接订阅的 Surge `RULE-SET`，不是完整配置，也不是 Clash YAML：

```ini
RULE-SET,https://raw.githubusercontent.com/SHHBEST/surge/main/Rule/Popular-Overseas/dist/merged.list,常用海外,no-resolve,update-interval=86400
```

`常用海外` 必须是主配置中已有的策略组。将已知 Apple 直连和国内例外放在这条前面；保留 `GEOIP,CN,DIRECT` 和 `FINAL` 在末尾。本表有意不使用 `GlobalMedia_All` 或 `Proxy_All`。没有命中的应用仍按其他规则或 `FINAL` 处理，不等于首次失败后自动切换到 `FINAL`。

- `custom/first.list` 放自定义域名；`custom/sources.json` 定义允许的上游分类及最低覆盖要求，两者都可单独维护。
- `sources/` 原样保存上游快照。`dist/merged.list` 从自定义条目和 15 个分类抽取域名规则并去重，排除广泛关键词、IP、进程和 URL 规则。`dist/source-status.json` 记录各源的摘要和数量。
- Actions 每周一北京时间 04:37 检查，也支持手动运行。下载失败、格式异常或条目数异常时，作业失败，保留上一版；无更改不提交。
- 上游 [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) 已归档；此作业只检查可用文件，不会凭空更新规则。如需更换上游，应先确认来源、语法和许可证。
- 生成的列表是上游规则的改编，修改日期 2026-12-02；上游原始文件与 [GPL-2.0 许可证](sources/LICENSE) 一起保留。
