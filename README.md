# loon-modules

把上游 Loon 模块自动转换后托管在这里，给 App 的模块「链接」使用，可远端更新。

## 模块地址（Siri 大模型）

```
https://raw.githubusercontent.com/CJM-Mr/loon-modules/main/Siri.LLM.module
```

GitHub 直连不稳时可用镜像：

```
https://ghfast.top/https://raw.githubusercontent.com/CJM-Mr/loon-modules/main/Siri.LLM.module
https://gh-proxy.com/https://raw.githubusercontent.com/CJM-Mr/loon-modules/main/Siri.LLM.module
```

## Siri 大模型

- 上游：`https://raw.githubusercontent.com/githubdulong/Script/master/BabyBackup/siri-llm/Siri.LLM.lpx`
- 转换：`scripts/sync.py` 把旧版 `http-request ... script-path=...` 写法转成 Loon 3.5.1(983+) 新版 `request if ... then script(...)` 语法
- 脚本本体（`dist/SiriLLM.*.js`）仍由上游托管，不在本仓库；运行时需要能访问 raw.githubusercontent.com
- 自动同步：需要 `.github/workflows/update.yml`（当前 token 无 workflow 权限，需在 GitHub 网页上手动创建，内容见仓库 Issue / 说明）
