# V6 与 V9 的完整调参清单

两套参数均面向 Qwen4-35B-A3B UD-IQ4_XS，统一使用 q4_0 KV。历史 V6 生产配置使用 int8，这里选择的是后来验证过的 V6 + q4_0 组合。四份 JSON 可直接比较。

| 参数预设 | 128K | 256K |
|---|---|---|
| V6 + q4_0 | [完整配置](../profiles/v6-q4_0-128k.json) | [完整配置](../profiles/v6-q4_0-256k.json) |
| V9 + q4_0 | [完整配置](../profiles/v9-q4_0-128k.json) | [完整配置](../profiles/v9-q4_0-256k.json) |

## 先确认跑的是哪个引擎

便携包内置经过 SHA256 校验的 Strata 0.1.78 V9（KI29）。选 V6 时默认在这份程序上套用 V6 的运行参数。这样能在同一程序上单独比较环境开关的影响。V9 编译时的 QSA 优化仍然存在，所以这个模式不能复现历史 V6 二进制的性能。

| 环境变量 | V6 + q4_0 | V9 + q4_0 | 用途 |
|---|---|---|---|
| `CUDA_DEVICE_ORDER` | PCI_BUS_ID | PCI_BUS_ID | 以 PCI 总线顺序编号 |
| `STRATA_L3_PF` | 0 | 0 | 关闭 CPU 池 L3 预取路径 |
| `STRATA_KI7` | 1016 | 1016 | PCIe 专家搬运与计算重叠 |
| `STRATA_KI8` | 2128 | 2128 | 专家结果融合归约 |
| `STRATA_TOPK_SPLIT` | 未设置 | 1 | 分块执行 QSA Top-K |
| `STRATA_SELECT_TWO_PASS` | 未设置 | 1 | 启用两遍选择 |
| `STRATA_ATTN_MERGE_V2` | 未设置 | 1 | 启用第二版注意力合并 |

启动器会从子进程环境移除上表后三项，再写入所选预设。V6 中“未设置”表示使用当前引擎默认行为。无需修改 Windows 系统环境变量。

**编译差异**　历史 V6 使用默认 QSA Top-K 选择路径。V9 沿用 V8 的 QSA 内核，打分使用 `SCORE_WARPS=4`，Top-K 分块使用 `SP_CH=768`。这两个值是构建期常量，写进环境变量不会重编译内核。发布包提供调参脚本及现成的 V9 二进制，未附定制内核的完整构建源码。

## 共有推理参数

| 参数 | 两套预设的值 | 说明 |
|---|---|---|
| `--kv` / `--kv-grow` | q4_0 / 启用 | KV 缓存按需增长，量化有损 |
| `--max-context` | 131072 或 262144 | 输入和输出共用上限 |
| `--gpu` / `gpu` | 0 / [0] | 单卡 |
| `--expert-cache` | auto | 按可用显存确定专家缓存 |
| `--expert-cache-per-layer` | 启用 | 按层分配缓存 |
| `--vram-reserve-mib` | 1536 | 为其他显存需求预留空间，无法保证始终空闲 1536 MiB |
| `--prefill` | auto | 自动选择预填充路径 |
| `--ple-io` | mmap | 内存映射读取第二分片 |
| `--spec` | 3 | MTP 推测解码长度 |
| `--spec-min-p` | 0.5 | 草稿接受流程的最低概率设置 |
| `--pool-workers` | 10 | CPU 工作线程数 |
| `sampling.temperature` / `top_p` / `top_k` | 0.7 / 0.95 / 20 | 客户端可以覆盖 |
| `idle_unload_s` | 300 | 空闲卸载，下一次请求重新加载 |
| `host` / `port` | 127.0.0.1 / 8080 | 本机访问，默认无 API 密钥 |
| `model_name` | qwen4-35b-a3b-iq4xs | API 模型名 |
| `vision.gpu` / `threads` / `max_tokens` | false / 28 / 300 | CPU 视觉组件，BF16 投影 |

早期 128K 原版基线使用 int8 KV、spec 2 和 4096 MiB 预留。两份当前预设都改成 q4_0、spec 3、1536 MiB，增加 spec-min-p 0.5、分层缓存、10 线程和前三个 STRATA 共有开关。256K 也使用这些参数，仅提高上下文上限并隔离会话与日志。没有额外的 `--cpu-moe` 或 `--mtp-depth` 参数。

## 模型和缓存位置

`@runtime`、`@data` 会由启动器展开成解压目录下的绝对路径。每次启动前生成 `data/active.json`，需要持久修改时请编辑对应预设。

| 参数 | 路径或来源 |
|---|---|
| `exe` / `vision.exe` | runtime/bin/strata.exe、strata-vision.exe |
| `--native` / `--native-dense-gguf` / `vision.model` | data/prepared/qwen4-35b-a3b-trunk40.gguf |
| `--pack` / `tokenizer` | data/prepared/pack-trunk40 及其 tokenizer 子目录 |
| `--expert-profile` | data/prepared/expert-profile.bin，40 层 × 256 个专家的中性排序 |
| `--ple-gguf` | data/weights/UD-IQ4_XS 下的第二分片 |
| `--mtp` | data/prepared/mtp-rt-iq4xs，第一分片 blk.40，native 专家，Strata CJK 草稿词表 |
| `vision.mmproj` | data/weights/mmproj-BF16.gguf |
| `slot_save_path` | data/sessions/{v6或v9}-q40-{128k或256k}，原版 V6 另加 -original |
| `log` / `vision.log` | data/logs/qwen4-{预设}-{档位}-engine.log 和 -vision.log |

## 已有原始 V6 的使用方法

仅当你拥有可信的原始 V6 文件时，把它放到 `runtime/v6/strata.exe`，保留内置 V9。打开解压目录的终端执行以下命令。

```bat
runtime\python\python.exe -B launch.py --preset v6 --original-v6 --mode 128k
```

可改用 `--mode 256k`。文件缺失或哈希不符会停止。此模式未随包实测，普通菜单始终使用内置 V9。

| 引擎 | SHA256 |
|---|---|
| V6 原始 | `30baf0345bad8a80a371d2fc09355c4933daacae7a14cb01c745f9ac8e215b03` |
| V9 KI29 | `f5fb874cb53a81f182578e4bef41a164b404ae29c5b4cff225bcf0cfc3890b8a` |

