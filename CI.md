# 在 CI 上跑 arm64e 内核构建

本仓库本身不含工作流。构建由 **UniXNU 仓库的 `macOS build` 工作流**
(`.github/workflows/macos.yml`) 完成：它跑在 `macos-26` 上，用 Xcode 26.6 的 Apple clang，
而 Apple clang 是唯一支持四参数 `__ptrauth` 的编译器（见本机 `ios27/TOOLCHAIN-RESEARCH.md`）。

## 前提

1. 把本仓库推到 GitHub（公开仓库最省事）。
2. fork `UniXNU/UniXNU` 并在 fork 上启用 Actions。
3. 如果本仓库是**私有**的，在 fork 里加 secret `UNIXNU_DEVICE_TOKEN`（能读本仓库的 token）；
   公开仓库不需要。
4. 本仓库的 workflow 权限必须是 read（工作流本身就是 `permissions: contents: read`）。

## 运行参数

在 fork 的 **Actions → macOS build → Run workflow** 里填：

| 输入 | 值 |
|---|---|
| `device_repository` | `<你的账号>/UniXNU-chenfeng27` |
| `device_ref` | `main` |
| `defconfig` | `chenfeng27_defconfig` |
| `steps` | `kernel` |
| `xcode` | `26.6`（默认值，必须保持）|
| 其它 | 留空 |

## 当前状态与期待的结果

SM8635 平台源已发布并 pin 在 [feeds.toml](feeds.toml)（`AodingGHS/UniXNU-sm8635-common`），
board.toml 默认 OS profile 也已切到 `ios-27.0.1-24A446`。因此构建**不再停在 fetch**，
而是：补丁应用 → arm64e 编译 → 链接 → prelink。

当前（待 H1 修复）会停在 prelink 的回归策略检查：板级 `package/prelink-regression.json`
仍绑定 iPadOS 摘要 `38e6d9fa…`，与 iPhone 摘要 `fa07057b…` 不符。用 `prelink-logged.py`
导出的记录重新生成 iPhone 策略后即可通过。之后的下一个已知阻塞是 payload/ADT 阶段缺根级
`/memory` 节点（见 `ios27/check_adt_memory.py`）。

工作流只上传**脱敏文本日志**，所以在 "Run ./unixnu build kernel" 步骤里直接读错误；
下载 artifact 也只能拿到 `*.log`。

## 本地等价命令（Linux，用于复现到同一个错误）

```sh
cd ../UniXNU
./unixnu defconfig chenfeng27_defconfig -D ../device-repos/UniXNU-chenfeng27
./unixnu build kernel -D ../device-repos/UniXNU-chenfeng27 -j 16
```

本机（Linux）会在四参数 `__ptrauth` 处停止；CI 的 Apple clang 会越过它，因此 CI 的日志
才有价值——它给出**下一个**错误。
