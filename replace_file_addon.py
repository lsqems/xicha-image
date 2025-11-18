import mitmproxy.http
from mitmproxy import ctx
from mitmproxy import options
import os
import sys
import traceback
import mimetypes
from urllib3.filepost import encode_multipart_formdata

from io import BytesIO

class ReplaceFileAddon:
    def __init__(self):
        self.replace_file_path = 'processed.png'
        

    def request(self, flow: mitmproxy.http.HTTPFlow) -> None:
        target_url = "https://go.heytea.com/api/service-cps/user/diy"
        replace_file_path = self.replace_file_path

        if not flow.request.pretty_url.startswith(target_url):
            return

        if flow.request.method != "POST" or "multipart/form-data" not in flow.request.headers.get("content-type", ""):
            return

        try:
            # --- 1. 解析原始 multipart 数据 ---
            boundary = flow.request.headers['Content-Type'].split("boundary=")[1]
            original_body = flow.request.content
            
            # 使用 MultipartEncoder 解析原始数据
            # 首先提取所有字段
            fields = {}
            
            # 手动解析 multipart 数据来提取字段
            parts = original_body.split(f'--{boundary}'.encode())
            
            for part in parts[1:-1]:  # 跳过第一个空部分和最后一个结束部分
                if not part.strip():
                    continue
                    
                # 分割头部和内容
                header_end = part.find(b'\r\n\r\n')
                if header_end == -1:
                    header_end = part.find(b'\n\n')
                    if header_end == -1:
                        continue
                
                headers = part[:header_end].decode('utf-8', errors='ignore')
                content = part[header_end + 4:] if part[header_end:header_end + 4] == b'\r\n\r\n' else part[header_end + 2:]
                
                # 移除末尾的边界标记
                if content.endswith(b'\r\n'):
                    content = content[:-2]
                elif content.endswith(b'\n'):
                    content = content[:-1]
                
                # 提取字段名
                name_match = None
                for line in headers.split('\n'):
                    if 'name=' in line:
                        name_start = line.find('name="') + 6
                        name_end = line.find('"', name_start)
                        if name_start > 5 and name_end > name_start:
                            name_match = line[name_start:name_end]
                            break
                
                if name_match:
                    if name_match == 'file':
                        # 提取文件名
                        filename = None
                        for line in headers.split('\n'):
                            if 'filename=' in line:
                                filename_start = line.find('filename="') + 10
                                filename_end = line.find('"', filename_start)
                                if filename_start > 9 and filename_end > filename_start:
                                    filename = line[filename_start:filename_end]
                                    break
                        
                        # 读取替换文件
                        if not os.path.exists(replace_file_path):
                            ctx.log.error(f"替换文件不存在: {replace_file_path}")
                            flow.kill()
                            return
                        
                        with open(replace_file_path, 'rb') as f:
                            new_file_content = f.read()
                        
                        # 获取原始文件名或使用新文件名
                        original_filename = filename or os.path.basename(replace_file_path)
                        
                        # 创建文件字段
                        fields['file'] = (original_filename, new_file_content, 'image/png')
                        ctx.log.info(f"替换了 'file' 字段，文件名: {original_filename}")
                    else:
                        # 其他字段保持原样
                        fields[name_match] = content
            
            # --- 2. 使用 urllib3.filepost 构建新的请求 ---
            body, content_type = encode_multipart_formdata(fields, boundary=boundary)
            
            # --- 3. 更新请求 ---
            flow.request.content = body
            flow.request.headers['Content-Type'] = content_type
            ctx.log.info("成功使用 urllib3.filepost 更新了请求体。")

        except Exception as e:
            ctx.log.error(f"手动替换文件失败: {str(e)}\n{traceback.format_exc()}")
            flow.kill()

addons = [ReplaceFileAddon()]

