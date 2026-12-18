# Strata V9 · Qwen4-35B-A3B 本地部署

**Windows x64 · RTX 4070 Ti 12 GB · 128K / 256K · V6 / V9 参数可选**

在自己的电脑上运行 Qwen4-35B-A3B。双击启动器后，它会检查显卡、从 Hugging Face 下载指定版本、核对 SHA256、转换模型，然后打开本地聊天页。无需另装 Python 或 CUDA Toolkit。仓库与便携包均不包含模型权重。

**[下载 Windows 便携包](../../releases/latest/download/Strata-V9-4070Ti-win64.zip)**　·　[查看完整参数](docs/PARAMETERS.md)　·　[性能记录与验证范围](docs/RESULTS.md)　·　[原始模型](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)

## 三步开始

1. 打开仓库的 **Releases → Latest**，下载 `Strata-V9-4070Ti-win64.zip` 和同名 `.sha256`。GitHub 的 **Source code** 只有脚本和配置，不含运行环境。
2. 将 ZIP 完整解压到可写的短路径，例如 `D:\StrataV9`。建议 NVMe 固态硬盘，首次至少准备 **55 GiB** 空间。可先双击 `Check.cmd`，它只检查环境，不下载模型。
3. 双击 **`Start.cmd`** 直接用默认配置，或双击 **`Choose.cmd`** 选择档位。首次会下载约 **32.94 GB**，转换时请保留窗口。出现“服务就绪”后访问 [本地对话](http://127.0.0.1:8080/)。用 Ctrl+C 停止，切换档位前先停掉上一个窗口。

### 选择适合的参数

| 入口 | 参数预设 | 上下文 | 用途 |
|---|---|---|---|
| `Start.cmd` | V9 + q4_0 | 128K | 默认，日常对话和代码 |
| `Start-256K.cmd` | V9 + q4_0 | 256K | 大段文本和长会话 |
| `Start-V6.cmd` | V6 + q4_0 | 128K | 同引擎对比基础参数 |
| `Start-V6-256K.cmd` | V6 + q4_0 | 256K | 长上下文对比 |

四个入口共用一套权重，分别保存会话与日志。**内置引擎为 V9**。选择 V6 时加载 V6 的运行参数，仍保留 V9 的编译优化。已有原始 V6 程序的用户可用[独立入口和哈希校验](docs/PARAMETERS.md#已有原始-v6-的使用方法)。

## 是否适合我的电脑

参考机为 Windows 11 x64、Ryzen 9 7950X3D、48 GB 内存、RTX 4070 Ti 12 GB、驱动 617.42、NVMe SSD。使用 GPU 0。启动时检查 GPU、显存、内存和驱动，应用固定预设，不改 BIOS、显卡功耗、驱动或系统环境变量。

- 默认针对 RTX 4070 Ti 和约 48 GB 以上内存。其他 Ada SM 8.9、12 GB 以上显存的显卡可在解压目录运行 `runtime\python\python.exe -B launch.py --allow-other` 试用，未作性能保证。请使用支持 CUDA 13 的新驱动。
- 模型权重为 **UD-IQ4_XS**，**q4_0** 用于 KV 缓存。它能节约长文本的显存，可能增加首字等待并改变输出。256K 为上下文上限，实际可用长度取决于剩余内存和显存。
- 机器配置接近时可从 128K 开始。显存不足先关闭其他推理程序、游戏或占显存的软件。需要自行调参可编辑 [profiles](profiles) 中对应的 JSON，启动时会生成 `data/active.json`。

## 从源站下载权重

默认脚本按[锁定的清单](weights.json)自动下载并校验。也可以用浏览器下载下表三份文件，按给定目录放好，启动器会核验并复用。请遵守[模型仓库条款](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF)。

| 直链 | 大小 | 放置目录 |
|---|---:|---|
| [第一分片 · 主模型和 MTP](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf) | 20.52 GB | `data/weights/UD-IQ4_XS/` |
| [第二分片 · PLE 表](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf) | 11.52 GB | `data/weights/UD-IQ4_XS/` |
| [视觉投影 · BF16](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/mmproj-BF16.gguf) | 0.90 GB | `data/weights/` |

请保留原文件名。下载中断可重新双击续传。若哈希错误，移走提示中的文件或同名 `.part` 再重试。第一次对话成功后，可移走 **第一分片 00001** 释放约 19.1 GiB。保留第二分片、视觉文件以及整个 `data/prepared`。重做转换时才需要第一分片。

## 接入客户端

- OpenAI 兼容地址为 `http://127.0.0.1:8080/v1`，模型名为 `qwen4-35b-a3b-iq4xs`。
- 健康检查为 `http://127.0.0.1:8080/health`。空闲 300 秒会卸载，下一条消息重新加载。
- 默认仅监听本机，无 API 密钥。请勿直接转发到公网。端口冲突时可在解压目录执行 `runtime\python\python.exe -B launch.py --preset v9 --mode 128k --port 8081`。
- 排错请先查看 `data/logs`。公开反馈时只提供必要的版本、参数和错误摘要，避免上传会话、完整日志或本机路径。

## 发布状态与许可

这是社区调优项目，与 Strata、Qwen 和 Unsloth 官方无隶属关系。便携包附带预编译的改良引擎、运行库及第三方声明。仓库公开启动脚本和完整参数。定制 V9 内核的完整源码未随包提供。已用已有模型验证四种预设的短对话，尚未在空白电脑上完整实测从下载到转换的链路。详见 [第三方说明](THIRD_PARTY.md)。

