# 第三方组件与发布范围

- [Strata](https://github.com/Niko1221/Strata) 的上游许可为 [MIT](STRATA-LICENSE.txt)。保留原版权及许可。便携包中包含源自 Strata 的服务、网页、模型准备工具与草稿词表，以及社区修改后的预编译推理程序。目录内的编译路径字符串仅为构建信息。
- 运行库和二进制依赖各自的许可。请随包保留 runtime/bin/licenses 中的 Microsoft Visual C++、NVIDIA CUDA/cuBLAS 和静态组件声明，runtime/python/LICENSE.txt、Python 包的 dist-info 许可，以及网页目录中的 KaTeX、Outfit 字体许可与 runtime/notices。二进制组件未签名或未另行签名，请核对发行文件哈希。
- [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) 及 [Unsloth GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) 由使用者在自己的设备上获取。模型权重、转换结果、聊天记录与机器配置不在发布包内。
- STRATA-LICENSE.txt 适用于 Strata 上游部分。本仓库新增内容未另行指定开源许可。上游许可不会自动为所有第三方运行库或模型授予相同权利。

