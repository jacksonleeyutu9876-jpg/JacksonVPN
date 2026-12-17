Jackson VPN 2.0 - Windows 安装包工程

本工程用于在 Windows 10/11 上生成真正的安装程序：
Output\JacksonVPN-Setup-2.0.0.exe

在 Windows 构建机上：
1. 安装 Python 3.10+（仅构建时需要）：https://www.python.org/downloads/windows/
2. 安装 Inno Setup 6：https://jrsoftware.org/isdl.php
3. 解压整个工程文件夹。
4. 双击“生成安装包.bat”。
5. 等待完成，安装程序在 Output 文件夹。

用户安装：
1. 双击 JacksonVPN-Setup-2.0.0.exe
2. 按安装向导选择安装位置
3. 可选择创建桌面快捷方式
4. 安装完成后启动 Jackson VPN
5. 首次运行在软件内下载 Mihomo 官方内核，再添加 Clash 兼容订阅

重要限制：
- 当前交付的是 Windows 安装包构建工程，不是已经编译/签名/实机测试的最终安装程序。
- 当前执行环境为 Linux，不能在这里声称已生成 Windows Setup.exe。
- 安装后的程序首次使用需要网络访问 MetaCubeX 官方 GitHub 下载 Mihomo 内核。
- 客户端不附带节点或订阅服务；用户需自备可信、合法的 Clash 兼容订阅。
- 安装器目前不捆绑驱动，不自动启用 TUN。现有应用版本使用本机系统代理功能。
- 如 Windows SmartScreen 提示未知发布者，这是因为尚未购买并配置代码签名证书；不要对来源不明的 EXE 忽略安全警告。
