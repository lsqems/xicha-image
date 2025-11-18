import asyncio
import sys
import logging
import traceback
import io
import os
from mitmproxy import http, ctx
from mitmproxy import proxy, options
from mitmproxy.script import concurrent
from mitmproxy.tools.dump import DumpMaster

import replace_file_addon


# 配置日志 - 使用追加模式
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('mitmdump-info.log', mode='a', encoding='utf-8')
    ]
)

logger = logging.getLogger(__name__)

# 修复打包exe时的终端检测问题
if getattr(sys, 'frozen', False):
    # 如果是打包的exe，模拟标准输入输出
    sys.stdout = io.StringIO()
    sys.stderr = io.StringIO()
    sys.stdin = io.StringIO()


async def main():
    logger.info("正在启动mitmproxy...")
    
    # 设置证书目录为当前exe所在目录
    current_dir = os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, 'frozen', False) else os.path.dirname(os.path.abspath(__file__))
    confdir = os.path.join(current_dir, 'mitmproxy-certs')
    
    # 确保证书目录存在
    os.makedirs(confdir, exist_ok=True)
    
    # 创建配置选项
    opts = options.Options(
        listen_host='127.0.0.1',
        listen_port=18081,
        confdir=confdir  # 设置证书目录
    )
    
    # 设置ReplaceFileAddon的参数 - 使用命令行参数格式
    sys.argv.extend(['--set', 'replace_file=processed.png'])
    
    logger.info(f"配置: 监听地址 {opts.listen_host}:{opts.listen_port}")
    logger.info(f"证书目录: {confdir}")
    
    # 创建DumpMaster实例
    m = DumpMaster(opts)
    
    # 添加插件
    addon = replace_file_addon.ReplaceFileAddon()
    m.addons.add(addon)
    logger.info("已添加ReplaceFileAddon插件")
    
    try:
        logger.info("开始运行mitmproxy...")
        # 运行mitmproxy
        await m.run()
    except KeyboardInterrupt:
        logger.info("收到中断信号，正在关闭...")
        m.shutdown()
    except Exception as e:
        logger.error(f"运行出错: {e}")
        logger.error(f"详细堆栈信息:\n{traceback.format_exc()}")
        raise


def start():
    try:
        logger.info("使用asyncio.run启动mitmproxy...")
        logger.info("日志将保存到 mitmdump-info.log 文件")
        asyncio.run(main())
    except Exception as e:
        logger.error(f"启动失败: {e}")
        logger.error(f"详细堆栈信息:\n{traceback.format_exc()}")

if __name__ == '__main__':
    start()