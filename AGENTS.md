# DDON 繁体中文汉化工作台协作约定

- R 服单文件入口是 `R服注入三套字库.cmd`。它必须使用纯 ASCII、无 BOM 和 CRLF，避免 Windows CMD 在多字节代码页下跳转错位。中文菜单在 Windows PowerShell 5.1 脚本的 `-Interactive` 模式中，脚本使用带 BOM 的 UTF-8。
- PowerShell 和 Python 字库工具须保持六项兼容性检查及报告格式一致。默认在全量检查通过后才在客户端目录暂存归档，兼容性拦截退出码为 `2`。诊断报告默认写到启动器或仓库目录，失败时回退到系统临时目录。
- 字库注入和还原验收一律使用工作区里的客户端副本。
- 当前补丁涵盖 Batch A–H（25,269 组 / 28,333 行，1,039 条重名 Key 受保护），校验入口为 `python tools\build_supplement_mod.py --validate-only` 与 `python tools\sync_zh_translation.py --verify --pack-only`。
- 公开仓内所有脚本与文档必须保持相对路径脱敏，严禁写入本机用户名或硬编码盘符路径。
