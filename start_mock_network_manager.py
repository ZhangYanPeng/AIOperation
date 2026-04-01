#!/usr/bin/env python3
"""
启动模拟网管系统服务
"""
import os
import sys
import subprocess
import time
import requests

def check_port_available(port: int) -> bool:
    """检查端口是否可用"""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('localhost', port))
            return True
        except OSError:
            return False

def wait_for_service(url: str, timeout: int = 30) -> bool:
    """等待服务启动"""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get(url, timeout=2)
            if response.status_code == 200:
                return True
        except requests.RequestException:
            pass
        time.sleep(1)
    return False

def main():
    print("启动模拟网管系统...")
    
    # 检查端口
    port = 8080
    if not check_port_available(port):
        print(f"端口 {port} 已被占用，尝试停止现有服务...")
        # 尝试杀死占用端口的进程 (Linux/Mac)
        try:
            subprocess.run(f"lsof -ti:{port} | xargs kill -9", shell=True, stderr=subprocess.DEVNULL)
        except:
            pass
        
        time.sleep(2)
        
        if not check_port_available(port):
            print(f"无法释放端口 {port}，请手动停止占用该端口的进程")
            return 1
    
    # 启动服务
    script_dir = os.path.dirname(os.path.abspath(__file__))
    mock_service_path = os.path.join(script_dir, "mock_services", "network_manager.py")
    
    if not os.path.exists(mock_service_path):
        print(f"找不到模拟服务文件: {mock_service_path}")
        return 1
    
    print(f"在端口 {port} 上启动模拟网管系统...")
    
    try:
        # 使用 python -m uvicorn 启动
        env = os.environ.copy()
        env['PYTHONPATH'] = script_dir
        
        cmd = [
            sys.executable, "-m", "uvicorn",
            "mock_services.network_manager:app",
            "--host", "0.0.0.0",
            "--port", str(port),
            "--reload"
        ]
        
        process = subprocess.Popen(
            cmd,
            cwd=script_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True
        )
        
        # 等待服务启动
        print("等待服务启动...")
        service_url = f"http://localhost:{port}/"
        
        if wait_for_service(service_url, timeout=30):
            print(f"✅ 模拟网管系统已成功启动")
            print(f"📍 API基础URL: http://localhost:{port}/api/v1")
            print(f"📖 API文档: http://localhost:{port}/docs")
            print(f"🔧 停止服务请按 Ctrl+C")
            
            # 持续运行，显示日志
            try:
                while True:
                    output = process.stdout.readline()
                    if output:
                        print(output.strip())
                    elif process.poll() is not None:
                        break
            except KeyboardInterrupt:
                print("\n正在停止服务...")
                process.terminate()
                process.wait()
                print("服务已停止")
        else:
            print("❌ 服务启动失败，超时")
            process.terminate()
            return 1
            
    except Exception as e:
        print(f"启动服务时出错: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())