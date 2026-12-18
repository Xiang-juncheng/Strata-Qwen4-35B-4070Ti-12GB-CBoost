# 维护者发布指南

## 首次发布

1. 在 GitHub 创建空仓库，例如 `Strata-V9-4070Ti`。只上传源码包解压后的文件，确保 README.md 和 launch.py 直接位于仓库根目录。不要上传整个本机项目目录。
2. 确认你对自定义改动拥有发布权，并核对 [第三方组件许可](THIRD_PARTY.md)。选择希望授予他人的自有脚本使用许可。当前 STRATA-LICENSE.txt 是上游的 MIT 声明。
3. 在 GitHub 点 **Releases → Draft a new release**。建议标签 `v9.0.0`，标题 `Windows x64 · V9 / V6 presets · q4_0`。上传以下两个附件，保留文件名。
   - `Strata-V9-4070Ti-win64.zip`
   - `Strata-V9-4070Ti-win64.zip.sha256`
4. 将此版本设为 Latest。仓库首页的下载链接指向 Latest 同名附件。若站点不支持相对链接，请改为 `https://github.com/你的账号/仓库名/releases/latest/download/Strata-V9-4070Ti-win64.zip`。用未登录窗口确认能打开下载页。仓库的 Code → Download ZIP 只提供源代码。
5. 建议请另一台 Windows 机器验证首次下载、转换和对话，再标记为已完成独立冷安装验证。勿将历史 KI27 数据用作 V6 参数与 V9 参数对比。

## 建议的 Release 正文

> Windows 11 x64，参考显卡 RTX 4070 Ti 12 GB，参考内存 48 GB。下载 win64.zip 并完整解压，双击 Start.cmd 使用 V9 + q4_0，或 Choose.cmd 选择 V6 / V9 参数与 128K / 256K 档位。V6 参数默认使用 V9 内核。权重在使用者的电脑上自 Hugging Face 下载，约 32.94 GB，建议准备 55 GiB 可用空间。首次请看 README 和第三方声明。使用 PowerShell 的 Get-FileHash 核对压缩包与同名 .sha256 文件。

## 复核与重新打包

```powershell
python -B -m unittest discover -s tests
Get-FileHash ..\Strata-V9-4070Ti-win64.zip -Algorithm SHA256
```

更新脚本后，可以把原便携包里的 runtime 目录解压到源码根目录，使用 Python 3.12 运行 `python package_release.py`。压缩包和 SHA256 文件会写到仓库上一级。只使用可信、未混入本机私有数据的 runtime 目录。请勿将个人 V6 程序、权重、缓存或日志放入 runtime。

若从原构建机重新收集依赖，准备干净的源码目录，先运行 `python package_release.py "盘符:\路径\strata-community"`，再运行 `python package_release.py`。第一条命令要求有原始 KI29 二进制、匹配的 Python 环境和 Strata 源树，不能从普通上游代码重建改良内核。

