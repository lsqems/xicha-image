@echo off
echo 开始打包图片处理器...

REM 清理之前的构建文件
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist 图片处理器.spec del 图片处理器.spec

REM 使用 PyInstaller 打包 gui.py 为 exe 文件
echo 正在打包...
pyinstaller --onefile --windowed  --add-data "replace_file_addon.py;." --add-data "mitproxy_run.py;." --name "图片处理器" gui.py

echo 打包完成！
echo 生成的 exe 文件位置: dist\图片处理器.exe
echo.
echo 注意事项：
echo 1. 运行 exe 时，所有输出信息都会显示在 GUI 界面上
echo 2. 日志文件会保存在 mitmdump-info.log 中
echo 3. 如果程序无法正常运行，请检查是否有防火墙或杀毒软件阻止
echo 4. 修复了打包exe时的终端检测问题（isatty错误）
pause