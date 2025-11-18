import tkinter as tk
from tkinter import filedialog, ttk
from PIL import Image, ImageTk
import os
import subprocess
import threading
import winreg
import ctypes

class ImageProcessorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("图片处理器")
        self.root.geometry("600x700")
        
        # 代理状态
        self.proxy_enabled = False
        self.mitmproxy_process = None
        
        # 设置窗口关闭事件处理
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # 启动mitmproxy
        self.start_mitmproxy()
        
        # 创建主框架
        self.main_frame = ttk.Frame(root, padding="10")
        self.main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 创建按钮框架
        self.button_frame = ttk.Frame(self.main_frame)
        self.button_frame.grid(row=0, column=0, pady=10)
        
        # 导入按钮
        self.import_btn = ttk.Button(self.button_frame, text="导入图片", command=self.import_image)
        self.import_btn.grid(row=0, column=0, padx=5)
    
        
        
        # 代理控制按钮
        self.proxy_btn = ttk.Button(self.button_frame, text="开启代理", command=self.toggle_proxy)
        self.proxy_btn.grid(row=0, column=3, padx=5)
        
        # 图片显示区域
        self.image_label = ttk.Label(self.main_frame)
        self.image_label.grid(row=1, column=0, pady=10)
        
        # 状态标签
        self.status_label = ttk.Label(self.main_frame, text="等待导入图片...")
        self.status_label.grid(row=2, column=0, pady=5)
        
        # 代理状态标签
        self.proxy_status_label = ttk.Label(self.main_frame, text="系统代理: 关闭")
        self.proxy_status_label.grid(row=3, column=0, pady=5)
        
        # 代理验证按钮
        self.verify_proxy_btn = ttk.Button(self.main_frame, text="代理验证", command=self.verify_proxy, state="disabled")
        self.verify_proxy_btn.grid(row=0, column=2, pady=15)
        
        # 安装证书按钮
        self.install_cert_btn = ttk.Button(self.main_frame, text="安装证书", command=self.install_certificate)
        self.install_cert_btn.grid(row=0, column=3, padx=5, pady=15)
        
        # 配置网格权重
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        self.main_frame.columnconfigure(0, weight=1)
        
    def import_image(self):
        # 文件选择对话框
        file_path = filedialog.askopenfilename(
            title="选择图片文件",
            filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp *.gif"), ("所有文件", "*.*")]
        )
        
        if file_path:
            try:
                # 打开并处理图片
                original_image = Image.open(file_path)
                
                # 转换为黑白并调整尺寸
                processed_image = original_image.convert('L')  # 转换为灰度图
                processed_image = processed_image.resize((596, 832), Image.Resampling.LANCZOS)
                
                # 生成保存文件名
                base_name = os.path.splitext(os.path.basename(file_path))[0]
                save_name = f"processed.png"
                
                # 保存处理后的图片
                processed_image.save(save_name, 'PNG')
                
                # 显示处理后的图片
                self.display_image(processed_image)
                
                # 更新状态
                self.status_label.config(text=f"图片已处理并保存为: {save_name}")
                
            except Exception as e:
                self.status_label.config(text=f"处理图片时出错: {str(e)}")
    
    
    def display_image(self, image):
        # 调整显示大小以适应界面
        display_image = image.copy()
        display_image.thumbnail((400, 600), Image.Resampling.LANCZOS)
        
        # 转换为PhotoImage
        photo = ImageTk.PhotoImage(display_image)
        
        # 更新图片标签
        self.image_label.config(image=photo)
        self.image_label.image = photo  # 保持引用防止被垃圾回收
    
    def start_mitmproxy(self):
        """启动mitmproxy代理服务器"""
        def run_mitmproxy():
            import mitproxy_run
            mitproxy_run.start()
        
        # 在新线程中启动mitmproxy，避免阻塞GUI
        mitmproxy_thread = threading.Thread(target=run_mitmproxy, daemon=True)
        mitmproxy_thread.start()
        
    
    def start_mitmproxy_fallback(self):
        """备用方法：使用命令行方式启动mitmproxy"""
        try:
            with open('mitmdump-info.log', 'w', encoding='utf-8') as log_file:
                self.mitmproxy_process = subprocess.Popen(['mitmdump', '-s', 'replace_file_addon.py', '-p', '18081'], 
                                                           stdout=log_file, 
                                                           stderr=log_file)
            # print("mitmproxy已启动在端口18081，日志保存到mitmdump-info.log")
        except FileNotFoundError:
            # print("错误: 未找到mitmdump命令，请确保已安装mitmproxy")
            pass
        except Exception as e:
            # print(f"启动mitmproxy时出错: {e}")
            pass
    
    def set_system_proxy(self, enable=True):
        """设置系统代理"""
        try:
            # 打开Internet Settings注册表项
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                               r'Software\Microsoft\Windows\CurrentVersion\Internet Settings', 
                               0, winreg.KEY_ALL_ACCESS)
            
            if enable:
                # 启用代理
                winreg.SetValueEx(key, 'ProxyEnable', 0, winreg.REG_DWORD, 1)
                winreg.SetValueEx(key, 'ProxyServer', 0, winreg.REG_SZ, '127.0.0.1:18081')
                winreg.SetValueEx(key, 'ProxyOverride', 0, winreg.REG_SZ, '<local>')
            else:
                # 禁用代理
                winreg.SetValueEx(key, 'ProxyEnable', 0, winreg.REG_DWORD, 0)
            
            winreg.CloseKey(key)
            
            # 通知系统代理设置已更改
            INTERNET_OPTION_REFRESH = 37
            INTERNET_OPTION_SETTINGS_CHANGED = 39
            internet_set_option = ctypes.windll.Wininet.InternetSetOptionW
            internet_set_option(0, INTERNET_OPTION_REFRESH, 0, 0)
            internet_set_option(0, INTERNET_OPTION_SETTINGS_CHANGED, 0, 0)
            
            return True
        except Exception as e:
            # print(f"设置系统代理时出错: {e}")
            return False
    
    def toggle_proxy(self):
        """切换代理状态"""
        self.proxy_enabled = not self.proxy_enabled
        
        if self.proxy_enabled:
            if self.set_system_proxy(True):
                self.proxy_btn.config(text="关闭代理")
                self.proxy_status_label.config(text="系统代理: 开启 (127.0.0.1:18081)访问：http://mitm.it/")
                self.status_label.config(text="系统代理已开启")
                self.verify_proxy_btn.config(state="normal")  # 启用验证按钮
            else:
                self.proxy_enabled = False
                self.status_label.config(text="开启代理失败")
                self.verify_proxy_btn.config(state="disabled")  # 禁用验证按钮
        else:
            if self.set_system_proxy(False):
                self.proxy_btn.config(text="开启代理")
                self.proxy_status_label.config(text="系统代理: 关闭")
                self.status_label.config(text="系统代理已关闭")
                self.verify_proxy_btn.config(state="disabled")  # 禁用验证按钮
            else:
                self.proxy_enabled = True
                self.status_label.config(text="关闭代理失败")
    
    def verify_proxy(self):
        """代理验证 - 打开浏览器访问 http://mitm.it/"""
        try:
            import webbrowser
            # 打开默认浏览器访问 mitm.it
            webbrowser.open('http://mitm.it/')
            self.status_label.config(text="已打开浏览器访问 http://mitm.it/ 进行代理验证")
            # print("已打开浏览器访问 http://mitm.it/ 进行代理验证")
        except Exception as e:
            self.status_label.config(text=f"打开验证页面失败: {str(e)}")
            # print(f"打开验证页面失败: {e}")
    
    def install_certificate(self):
        """自动打开 mitmproxy 证书（使用系统证书导入向导）"""
        try:
            import os
            import sys
            import subprocess
            
            # 获取证书目录路径
            if getattr(sys, 'frozen', False):
                # 如果是打包的exe
                current_dir = os.path.dirname(os.path.abspath(sys.executable))
            else:
                # 如果是脚本运行
                current_dir = os.path.dirname(os.path.abspath(__file__))
            
            cert_dir = os.path.join(current_dir, 'mitmproxy-certs')
            cert_file = os.path.join(cert_dir, 'mitmproxy-ca-cert.p12')
            
            # 检查证书文件是否存在
            if not os.path.exists(cert_file):
                self.status_label.config(text="证书文件不存在，请先开启代理让mitmproxy生成证书")
                return
            
            # 自动打开证书文件，让系统的证书导入向导处理安装
            self.status_label.config(text="正在打开证书文件...")
            
            try:
                # 使用 os.startfile 打开证书文件，这会启动系统的证书导入向导
                os.startfile(cert_file)
                self.status_label.config(text="已打开证书文件，请按照系统向导完成安装")
                
                # 显示简化的安装指导
                message = """证书文件已自动打开！

请按照系统证书导入向导完成安装：(PS： 一路下一步直到完成安装.)

1. 在证书导入向导中，选择"当前用户"或"本地计算机"
2. 选择"自动证书类型"
3. 点击自动检测证书类型
4. 点击"下一步"完成安装

安装完成后，访问 http://mitm.it/ 验证证书安装成功"""
                
                # 创建指导窗口
                cert_window = tk.Toplevel(self.root)
                cert_window.title("证书安装指导")
                cert_window.geometry("450x300")
                cert_window.transient(self.root)
                
                # 添加说明文本
                text_widget = tk.Text(cert_window, wrap=tk.WORD, padx=10, pady=10)
                text_widget.pack(fill=tk.BOTH, expand=True)
                text_widget.insert(1.0, message)
                text_widget.config(state=tk.DISABLED)
                
            except Exception as open_error:
                os.startfile(cert_dir)
                self.status_label.config(text="已打开证书目录，请手动双击 mitmproxy-ca-cert.p12 文件")
                
                # 显示详细的安装说明
                message = """无法自动打开证书文件，请手动安装：

1. 双击 mitmproxy-ca-cert.p12 文件
2. 在证书导入向导中，选择"当前用户"或"本地计算机"
3. 选择"将所有的证书放入以下存储"
4. 点击"浏览"，选择"受信任的根证书颁发机构"
5. 点击"下一步"完成安装

安装完成后，访问 https://mitm.it/ 验证证书安装成功"""
                
                # 创建指导窗口
                cert_window = tk.Toplevel(self.root)
                cert_window.title("证书安装指导")
                cert_window.geometry("500x350")
                cert_window.transient(self.root)
                
                # 添加说明文本
                text_widget = tk.Text(cert_window, wrap=tk.WORD, padx=10, pady=10)
                text_widget.pack(fill=tk.BOTH, expand=True)
                text_widget.insert(1.0, message)
                text_widget.config(state=tk.DISABLED)
                
        except Exception as e:
            self.status_label.config(text=f"打开证书时出错: {str(e)}")
            print(f"打开证书时出错: {e}")
    
    def cleanup_mitmproxy(self):
        """清理mitmproxy进程"""
        if self.mitmproxy_process:
            try:
                # 终止mitmproxy进程
                self.mitmproxy_process.terminate()
                self.mitmproxy_process.wait(timeout=5)  # 等待最多5秒
                # print("mitmproxy进程已终止")
            except subprocess.TimeoutExpired:
                # 如果进程没有正常终止，强制杀死
                self.mitmproxy_process.kill()
                # print("mitmproxy进程已强制终止")
            except Exception as e:
                # print(f"终止mitmproxy进程时出错: {e}")
                pass
            finally:
                self.mitmproxy_process = None
    
    def on_closing(self):
        """窗口关闭时的处理"""
        try:
            # 如果代理已开启，先关闭系统代理
            if self.proxy_enabled:
                self.set_system_proxy(False)
                # print("系统代理已关闭")
            
            # 清理mitmproxy进程
            self.cleanup_mitmproxy()
            
            # print("程序正在关闭...")
        except Exception as e:
            # print(f"关闭程序时出错: {e}")
            pass
        finally:
            # 确保窗口被销毁
            self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ImageProcessorGUI(root)
    root.mainloop()