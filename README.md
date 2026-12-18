# CBoost · Qwen4-35B-A3B on RTX 4070 Ti 12GB

**Windows x64** · **Strata 0.1.78** · **128K / 256K** · **V6 / V9 tuning presets**

在 RTX 4070 Ti 12GB 上本地运行 Qwen4-35B-A3B。CBoost 把经过实机调试的 Strata 引擎、启动脚本和参数预设放进同一个 Windows 便携包。首次启动时，模型直接从 Hugging Face 下载到你的电脑。

Run Qwen4-35B-A3B locally on an RTX 4070 Ti with 12 GB of VRAM. The portable Windows build includes a tuned Strata engine and four launch profiles. Model weights download directly from Hugging Face to your PC.

**[下载 Windows 便携包 · Download for Windows](../../releases/latest/download/Strata-V9-4070Ti-win64.zip)** · [SHA256](../../releases/latest/download/Strata-V9-4070Ti-win64.zip.sha256) · [完整参数 · Presets](docs/PARAMETERS.md) · [测试记录 · Results](docs/RESULTS.md)

[快速开始](#quick-start) · [性能对比](#benchmarks) · [手动下载权重](#weights) · [本地 API](#api) · [特别感谢](#thanks)

> **为什么默认用 q4_0？** 在一组 256K 长文实验中，早期 V9 + q4_0 相比同参数的原版 Strata + INT8，峰值显存从 11,814 降到 10,490 MiB，省下约 **1.29 GiB**。这给 12 GB 显卡留出了更多空间，但处理整段输入需要更长时间，总耗时增加了 2.8 秒。
>
> **Why q4_0?** In a historical 256K test, an earlier V9 build with q4_0 used **1.29 GiB less peak VRAM** than stock Strata with INT8 at matched settings. Processing the input took longer, adding 2.8 seconds to the full request.

<a id="quick-start"></a>
## 快速开始 · Quick start

| 项目 / Component | 参考配置 / Tested setup |
|---|---|
| GPU | NVIDIA GeForce RTX 4070 Ti 12 GB · Ada SM 8.9 · GPU 0 |
| CPU / RAM | AMD Ryzen 9 7950X3D · 48 GB |
| OS / Driver | Windows 11 x64 · NVIDIA 617.42 |
| 磁盘 / Storage | NVMe SSD · 首次安装建议预留 55 GiB / 55 GiB free recommended |
| 模型 / Model | Qwen4-35B-A3B · UD-IQ4_XS 权重 / weights · BF16 视觉投影 / vision projector |

1. **下载并解压。** 从 [GitHub Releases](../../releases/latest) 下载 `Strata-V9-4070Ti-win64.zip` 和同名 `.sha256` 校验文件。核对哈希后解压到可写的短路径，例如 `D:\CBoost`。GitHub 自动生成的 `Source code` 压缩包不包含运行环境。
2. **检查环境。** 双击 `Check.cmd`，检查显卡、驱动和内存。此步骤不会下载模型。便携包已带 Python 和所需运行库。
3. **启动。** 双击 `Start.cmd` 使用默认的 **V9 + q4_0 · 128K**，或双击 `Choose.cmd` 选择预设。首次下载约 **32.94 GB**，随后自动校验 SHA256 并转换模型。请保留终端窗口。
4. **开始对话。** 服务就绪后，浏览器会打开 [本地聊天页](http://127.0.0.1:8080/)。在终端按 `Ctrl+C` 停止服务，再切换预设。

**English** — Download the Windows ZIP and its checksum from [Releases](../../releases/latest). Verify the archive, extract it to a writable folder and run `Check.cmd`. Double-click `Start.cmd` for V9 at 128K or `Choose.cmd` to select a profile. The first run downloads about **32.94 GB**, verifies the files and prepares the model. Keep the console open. The chat page opens automatically. Press `Ctrl+C` before switching profiles.

<details>
<summary>校验压缩包与其他显卡说明 · Verify the ZIP and check GPU compatibility</summary>

在压缩包所在目录运行以下 PowerShell 命令，将输出与 `.sha256` 文件中的哈希比较。仅在两者一致时继续。

Run this in the download folder and compare the hash with the accompanying `.sha256` file before extracting.

```powershell
Get-FileHash .\Strata-V9-4070Ti-win64.zip -Algorithm SHA256
```

默认预设针对 RTX 4070 Ti 和约 48 GB 系统内存。启动器检查 GPU 0，要求 SM 8.9、至少 12,000 MiB 显存和驱动主版本 580 或以上。其他满足这些条件的 Ada 显卡可试用以下命令。显存容量相同的其他架构尚未适配。

The default profile targets the RTX 4070 Ti and roughly 48 GB of system RAM. Other Ada GPUs can try the command below. The launcher still requires SM 8.9, at least 12,000 MiB of VRAM and driver branch 580 or newer. Other 12 GB cards have not been validated.

```bat
runtime\python\python.exe -B launch.py --allow-other
```

</details>

## 选择预设 · Choose a preset

| 双击运行 / Launcher | 参数 / Preset | 上下文 / Context | 适合场景 / Use case |
|---|---|---:|---|
| [Start.cmd](Start.cmd) | **V9 + q4_0** | **128K** | 日常对话、编程 / Everyday chat and coding |
| [Start-256K.cmd](Start-256K.cmd) | V9 + q4_0 | 256K | 长文档、长会话 / Long documents and conversations |
| [Start-V6.cmd](Start-V6.cmd) | V6 + q4_0 | 128K | 对比基础参数 / Baseline settings |
| [Start-V6-256K.cmd](Start-V6-256K.cmd) | V6 + q4_0 | 256K | 对比长文参数 / Long-context comparison |

四档共用一套权重，分别保存会话缓存和日志。上下文上限包含输入和输出。**便携包只内置 V9 引擎**。选择 V6 会切换运行参数，仍保留 V9 编译时的内核优化。已有原始 V6 程序的用户可按[完整参数说明](docs/PARAMETERS.md)进行哈希校验并单独启动。

All profiles share one set of weights and keep separate session caches and logs. The context limit includes input and output. **The portable ZIP ships the V9 engine only.** Choosing V6 applies its runtime settings on V9. Historical V6 measurements used a different executable.

| 调优项 / Setting | V6 + q4_0 | V9 + q4_0 |
|---|---|---|
| KV 缓存 / KV cache | `q4_0` · 动态增长 / dynamic | `q4_0` · 动态增长 / dynamic |
| MTP / `--spec-min-p` | `3` / `0.5` | `3` / `0.5` |
| 专家缓存 / Expert cache | `auto` · 按层 / per layer | `auto` · 按层 / per layer |
| 显存预留 / VRAM reserve | 1,536 MiB | 1,536 MiB |
| CPU 工作线程 / Pool workers | 10 | 10 |
| `STRATA_L3_PF` / `STRATA_KI7` / `STRATA_KI8` | `0` / `1016` / `2128` | `0` / `1016` / `2128` |
| `STRATA_TOPK_SPLIT` | 未设置 / Unset | `1` |
| `STRATA_SELECT_TWO_PASS` | 未设置 / Unset | `1` |
| `STRATA_ATTN_MERGE_V2` | 未设置 / Unset | `1` |

**完整 JSON / Full profiles** · [V6 128K](profiles/v6-q4_0-128k.json) · [V6 256K](profiles/v6-q4_0-256k.json) · [V9 128K](profiles/v9-q4_0-128k.json) · [V9 256K](profiles/v9-q4_0-256k.json)

<a id="benchmarks"></a>
## 性能对比 · Benchmarks

### 01 · 原版与调优版的速度对比 / Stock vs. tuned engines · INT8 KV

**128K 解码从 100.2 提升到 155.7 tok/s，提升 55.4%。** 256K 下，V9 的首字等待从 67.78 秒缩短到 53.24 秒，完成整次请求少用 15.98 秒。64K 下 V6 的解码速度更快。

**At 128K, V9 decoded 55.4% faster than stock Strata.** At 256K, time to first token fell by 14.54 seconds and the full request finished 15.98 seconds sooner. V6 led at 64K.

> 这组历史实验全部使用 **INT8 KV**。原版使用默认参数，V6 和 V9 使用各自的调优配置。下表反映引擎和参数的综合变化，不能用来预测当前 q4_0 便携包的速度。
>
> All runs in this historical comparison used **INT8 KV**. Both the engine and settings changed. These figures do not measure the current q4_0 package.

| 上下文 / Context | 原版 / Stock 0.1.77 | V6 | V9 | V9 相对原版 / vs. stock |
|---|---:|---:|---:|---:|
| 64K | 105.8 tok/s | **159.6 tok/s** | 154.9 tok/s | +46.4% |
| 128K | 100.2 tok/s | 153.2 tok/s | **155.7 tok/s** | **+55.4%** |
| 256K | 104.6 tok/s | 139.7 tok/s | **149.4 tok/s** | +42.8% |

<details>
<summary>预填充、首字延迟与总耗时 · Prefill, time to first token and wall time</summary>

| 上下文 / Context | 引擎 / Engine | 预填充 / Prefill (tok/s) ↑ | 首字 / TTFT (s) ↓ | 总耗时 / Total (s) ↓ |
|---|---|---:|---:|---:|
| 64K | Stock | 4,376 | 14.79 | 19.85 |
| 64K | V6 | 5,162 | 12.54 | **15.91** |
| 64K | V9 | **5,194** | **12.47** | 15.95 |
| 128K | Stock | 4,110 | 31.69 | 37.01 |
| 128K | V6 | 4,869 | 26.76 | 30.23 |
| 128K | V9 | **4,987** | **26.13** | **29.66** |
| 256K | Stock | 3,865 | 67.78 | 72.81 |
| 256K | V6 | 4,525 | 57.85 | 61.58 |
| 256K | V9 | **4,928** | **53.24** | **56.83** |

历史实验 KI28 每档两轮。原版使用 `spec 2` 和 4,096 MiB 显存预留，调优版使用 `spec 3` 和 1,536 MiB 预留。预填充速度取整。调优配置把更多显存分给专家缓存，256K 下 V9 最低空闲显存仅约 174 MiB。

KI28 ran two rounds per context. Stock used `spec 2` and a 4,096 MiB reserve. Tuned builds used `spec 3` and 1,536 MiB. Prefill rates are rounded. V9 had only about 174 MiB of free VRAM at its lowest point in the 256K run.

</details>

### 02 · 12 GB 显卡上的显存取舍 / VRAM trade-off · q4_0 KV

另一组实验统一使用 `spec 3`、动态 KV 和 1,536 MiB 显存预留。表中每格均为 **原版 0.1.77 + INT8 → 早期 V9 + q4_0**。由于原版参数不同，请在同一张表内比较。

This separate test used `spec 3`, dynamic KV and a 1,536 MiB reserve on both sides. Each cell shows **stock 0.1.77 + INT8 → an earlier V9 + q4_0**. The stock settings differ from the first experiment.

| 上下文 / Context | 解码 / Decode (tok/s) ↑ | 预填充 / Prefill (tok/s) ↑ | 峰值显存 / Peak VRAM (MiB) ↓ | 总耗时 / Total (s) ↓ |
|---|---:|---:|---:|---:|
| 64K | 153.9 → 152.0 | 5,183 → 4,584 | ≈9,990 → ≈9,990 | 15.90 → 17.75 |
| 128K | 140.0 → 145.2 | 4,891 → 4,448 | 10,241 → 9,989 | 30.50 → 32.98 |
| 256K | 132.8 → **143.3** | 4,404 → 4,183 | 11,814 → **10,490** | 63.40 → 66.20 |

在 256K 下，解码加快 **8.0%**，但预填充变慢，整次请求耗时增加 **4.4%**。q4_0 是有损 KV 量化，可能改变输出。模型权重仍是 **UD-IQ4_XS**。

At 256K, decoding improved by **8.0%** while slower prefill increased wall time by **4.4%**. q4_0 quantizes the KV cache and may affect output. Model weights remain **UD-IQ4_XS**.

**测试方法 / Method** · 两组历史实验均使用 64,512、130,048、261,120 个输入 token，贪心解码 512 个 token。第二组采用 ABBA 顺序，每档两对。64K 仅为历史测试点。原始实验日志已清理，表格来自留存的实验汇总。

Both experiments used 64,512, 130,048 and 261,120 input tokens with 512 generated tokens and greedy decoding. The second used two ABBA pairs per context. The 64K row is a historical test point. Figures come from retained summaries. Raw logs are no longer available.

**发布包验证 / Release checks** · 当前 V9 KI29 便携包使用已有模型文件，四档均通过短对话、网页和健康检查。全新电脑从下载到转换、满窗口请求和图片问答仍待独立验证。详见[验证记录](docs/RESULTS.md)。

All four profiles passed short chat, web and health checks on the bundled V9 KI29 engine with existing model files. A clean installation, full-window requests and image prompts still need separate validation.

<a id="weights"></a>
## 手动下载权重 · Manual downloads

默认启动器会自动下载并校验。需要手动下载时，请把三份文件按原名放进下表目录，再运行启动器。每个链接都锁定到 [Unsloth 的同一发布版本](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad)。

The launcher downloads and verifies these files automatically. For manual installation, keep the original filenames and place them in the folders below. See [weights.json](weights.json) for exact sizes and SHA256 hashes.

| 文件 / Direct download | 大小 / Size | 相对解压目录 / Destination |
|---|---:|---|
| [第一分片 · Main weights + MTP](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf) | 20.52 GB | `data/weights/UD-IQ4_XS/` |
| [第二分片 · PLE table](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf) | 11.52 GB | `data/weights/UD-IQ4_XS/` |
| [视觉投影 · BF16 vision projector](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/mmproj-BF16.gguf) | 0.90 GB | `data/weights/` |

- **断点续传 / Resume** — 下载中断后再次运行同一入口。校验失败时，移走提示中的文件或 `.part` 文件后重试。Relaunch after an interruption. If a hash fails, move the affected file aside and retry.
- **释放空间 / Save space** — 成功转换并完成首次对话后，可移走第一分片 `00001-of-00002.gguf`，释放约 19.1 GiB。请保留第二分片、视觉投影和整个 `data/prepared/`。After a successful chat, you can move shard 1 off the drive. Keep shard 2, the vision projector and the prepared model. Rebuilding requires shard 1.

<a id="api"></a>
## 接入本地客户端 · Local API

| 配置 / Field | 值 / Value |
|---|---|
| 聊天页 / Chat | [http://127.0.0.1:8080/](http://127.0.0.1:8080/) |
| OpenAI-compatible base URL | `http://127.0.0.1:8080/v1` |
| 模型名 / Model ID | `qwen4-35b-a3b-iq4xs` |
| 健康检查 / Health | [http://127.0.0.1:8080/health](http://127.0.0.1:8080/health) |

<details>
<summary>PowerShell 对话示例 · Send a test prompt</summary>

```powershell
$body = @{
    model = "qwen4-35b-a3b-iq4xs"
    messages = @(@{ role = "user"; content = "What is 17 + 25?" })
    max_tokens = 128
    stream = $false
} | ConvertTo-Json -Depth 5

$response = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8080/v1/chat/completions" -ContentType "application/json" -Body $body
$response.choices[0].message.content
```

</details>

默认服务只监听本机，无 API 密钥。请勿直接暴露到公网。空闲 300 秒后模型会卸载，下一条请求会重新加载。端口占用时可在解压目录运行以下命令。

The service binds to localhost without an API key. Keep it off the public internet. After 300 idle seconds the model unloads and reloads on the next request. To use another port, run this from the extracted folder.

```bat
runtime\python\python.exe -B launch.py --preset v9 --mode 128k --port 8081
```

## 项目与许可 · Project and licensing

CBoost 是独立的社区调优项目。仓库提供启动脚本、下载清单和参数配置。便携包包含预编译 V9 引擎，未附定制 CUDA 内核的完整构建源码。模型权重由用户从源站获取。

CBoost is an independent community project. The repository contains launch scripts, a download manifest and profiles. The portable archive ships a prebuilt V9 engine. Full build sources for the customized CUDA kernels are not included. Users obtain weights from the model provider.

[Strata](https://github.com/Niko1221/Strata) · [Strata MIT license](STRATA-LICENSE.txt) · [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) · [Unsloth GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) · [第三方声明 / Third-party notices](THIRD_PARTY.md)

<a id="thanks"></a>
## 特别感谢 · Special Thanks

特别感谢 **[1314521gjy/engine-tuning-kit](https://github.com/1314521gjy/engine-tuning-kit)**。项目中的推理调优方法和内核测试工具，为 CBoost 设计对照实验、筛选 CUDA 算子和复核长上下文性能提供了重要参考。

Special thanks to **[1314521gjy/engine-tuning-kit](https://github.com/1314521gjy/engine-tuning-kit)** for the inference tuning workflow and kernel testing tools that informed our controlled comparisons, CUDA kernel selection and long-context performance checks.
