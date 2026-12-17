GitHub Actions 自动构建（无需你本地安装 Python/Inno Setup）
=======================================================

此项目包含 .github/workflows/build-windows.yml。
上传到你自己的 GitHub 仓库后，在仓库 Actions 页面运行
“Build Jackson VPN Windows Installer”，GitHub 的 Windows 构建机将生成安装程序。

产物名称：JacksonVPN-Setup-2.0.0.exe
下载位置：Actions -> 对应运行记录 -> Artifacts -> JacksonVPN-Windows-Setup

注意：首次仍需要你把本工程上传/推送到自己的 GitHub 仓库，并在 Actions 页面启动构建。
这是未签名安装程序；Windows SmartScreen 可能显示未知发布者。
