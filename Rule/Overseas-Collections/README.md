# Surge 海外双规则集

采用仍有更新的 [SukkaW/Surge](https://github.com/SukkaW/Surge)；原样镜像 [stream](https://ruleset.skk.moe/List/non_ip/stream.conf) 和 [global](https://ruleset.skk.moe/List/non_ip/global.conf)，不合并。规则版权、来源与许可证见保留的文件头及 [AGPL-3.0](LICENSE)；对应源代码及构建脚本位于 [上游仓库](https://github.com/SukkaW/Surge)。两张表都是非 IP 类型。

在 Surge 现有专用应用和 Apple 直连之后、`GEOIP` 和 `FINAL` 之前引用：

```ini
RULE-SET,https://raw.githubusercontent.com/SHHBEST/surge/main/Rule/Overseas-Collections/dist/stream.list,国际媒体,extended-matching,no-resolve,update-interval=86400
RULE-SET,https://raw.githubusercontent.com/SHHBEST/surge/main/Rule/Overseas-Collections/dist/global.list,Gobal,no-resolve,update-interval=86400
```

不要把这两条追加在旧版同类规则之后：需要替换旧版两条大表，其余策略组和规则保持原样。`Gobal` 是现有配置中策略组的实际拼写。

工作流每天北京时间 04:37 拉取，也支持手动运行。校验来源标记、完整性、规则类型、变化幅度及代表域名；两份都通过才提交。失败不推送，客户端继续使用上一版。上游保留有意的关键词、区域后缀及部分客户端识别条目，具体服务例外应放在本列表之前。
