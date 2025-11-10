#!/usr/bin/env python3
"""
Ollama 502 错误修复脚本
用于诊断和修复 Ollama 服务返回 502 Bad Gateway 错误的问题
"""
import subprocess
import time
import sys
import requests
import json
from typing import Dict, Any


def print_step(msg: str, step_type: str = "info"):
    """打印步骤信息"""
    symbols = {
        "info": "ℹ️",
        "success": "✅",
        "error": "❌",
        "warning": "⚠️",
        "working": "🔧"
    }
    print(f"{symbols.get(step_type, 'ℹ️')} {msg}")


def check_ollama_container() -> Dict[str, Any]:
    """检查 Ollama 容器状态"""
    print_step("检查 Ollama 容器状态...", "working")
    
    try:
        result = subprocess.run(
            ["docker", "ps", "-a", "--filter", "name=ollama", "--format", "{{.Names}}\t{{.Status}}"],
            capture_output=True,
            text=True,
            check=True
        )
        
        output = result.stdout.strip()
        if not output:
            print_step("未找到 Ollama 容器", "error")
            return {"found": False, "running": False}
        
        lines = output.split('\n')
        for line in lines:
            if 'ollama' in line.lower():
                parts = line.split('\t')
                container_name = parts[0]
                status = parts[1] if len(parts) > 1 else ""
                
                is_running = "Up" in status
                print_step(f"容器名称: {container_name}", "info")
                print_step(f"运行状态: {status}", "success" if is_running else "warning")
                
                return {
                    "found": True,
                    "running": is_running,
                    "name": container_name,
                    "status": status
                }
        
        return {"found": False, "running": False}
        
    except subprocess.CalledProcessError as e:
        print_step(f"检查容器失败: {e}", "error")
        return {"found": False, "running": False}


def check_ollama_api() -> bool:
    """检查 Ollama API 是否响应"""
    print_step("检查 Ollama API 响应...", "working")
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            models = data.get("models", [])
            print_step(f"API 正常响应，已安装 {len(models)} 个模型", "success")
            for model in models:
                print(f"  - {model.get('name', 'unknown')}")
            return True
        else:
            print_step(f"API 返回异常状态码: {response.status_code}", "warning")
            return False
    except requests.exceptions.RequestException as e:
        print_step(f"API 连接失败: {e}", "error")
        return False


def restart_ollama_container(container_name: str) -> bool:
    """重启 Ollama 容器"""
    print_step(f"重启 Ollama 容器: {container_name}...", "working")
    
    try:
        subprocess.run(["docker", "restart", container_name], check=True, capture_output=True)
        print_step("容器重启成功", "success")
        return True
    except subprocess.CalledProcessError as e:
        print_step(f"容器重启失败: {e}", "error")
        return False


def wait_for_ollama(timeout: int = 60) -> bool:
    """等待 Ollama 服务就绪"""
    print_step(f"等待 Ollama 服务就绪 (最多等待 {timeout} 秒)...", "working")
    
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get("http://localhost:11434/api/tags", timeout=2)
            if response.status_code == 200:
                elapsed = int(time.time() - start_time)
                print_step(f"Ollama 服务就绪 (耗时 {elapsed} 秒)", "success")
                return True
        except:
            pass
        
        # 每 5 秒打印一次进度
        elapsed = int(time.time() - start_time)
        if elapsed % 5 == 0 and elapsed > 0:
            print_step(f"等待中... ({elapsed}/{timeout} 秒)", "info")
        
        time.sleep(2)
    
    print_step(f"等待超时 ({timeout} 秒)", "error")
    return False


def check_model_loaded(model_name: str = "qwen2:7b") -> bool:
    """检查指定模型是否已加载"""
    print_step(f"检查模型 {model_name} 是否可用...", "working")
    
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            data = response.json()
            models = [m.get("name", "") for m in data.get("models", [])]
            
            if model_name in models:
                print_step(f"模型 {model_name} 已安装", "success")
                return True
            else:
                print_step(f"模型 {model_name} 未安装", "warning")
                print_step(f"可用模型: {', '.join(models)}", "info")
                return False
        else:
            print_step(f"获取模型列表失败: HTTP {response.status_code}", "error")
            return False
    except requests.exceptions.RequestException as e:
        print_step(f"检查模型失败: {e}", "error")
        return False


def test_model_generation(model_name: str = "qwen2:7b") -> bool:
    """测试模型生成功能"""
    print_step(f"测试模型 {model_name} 生成功能...", "working")
    
    try:
        payload = {
            "model": model_name,
            "prompt": "请简单回复：OK",
            "stream": False
        }
        
        print_step("发送测试请求...", "info")
        response = requests.post(
            "http://localhost:11434/api/generate",
            json=payload,
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            generated_text = data.get("response", "")
            print_step(f"模型响应成功: {generated_text[:50]}...", "success")
            return True
        else:
            print_step(f"模型生成失败: HTTP {response.status_code}", "error")
            print_step(f"响应内容: {response.text[:200]}", "info")
            return False
            
    except requests.exceptions.Timeout:
        print_step("请求超时（模型可能正在加载，请稍后重试）", "warning")
        return False
    except requests.exceptions.RequestException as e:
        print_step(f"测试失败: {e}", "error")
        return False


def main():
    """主函数"""
    print("\n" + "="*60)
    print("🔧 Ollama 502 错误诊断与修复工具")
    print("="*60 + "\n")
    
    # 1. 检查容器状态
    container_info = check_ollama_container()
    
    if not container_info["found"]:
        print_step("Ollama 容器未找到，请先启动 Docker 服务", "error")
        print_step("运行命令: docker-compose up -d ollama", "info")
        sys.exit(1)
    
    container_name = container_info["name"]
    
    # 2. 检查 API 是否正常
    if check_ollama_api():
        print_step("Ollama API 正常工作！", "success")
        
        # 检查模型
        if check_model_loaded():
            # 测试生成功能
            if test_model_generation():
                print_step("\n✅ 所有检查通过，Ollama 服务运行正常！", "success")
                sys.exit(0)
    
    # 3. API 异常，尝试重启容器
    print_step("\n检测到问题，正在尝试修复...", "warning")
    
    if not restart_ollama_container(container_name):
        print_step("容器重启失败，请手动检查", "error")
        sys.exit(1)
    
    # 4. 等待服务就绪
    if not wait_for_ollama(timeout=60):
        print_step("服务启动超时，可能需要更多时间", "warning")
        print_step("建议：", "info")
        print("  1. 检查容器日志: docker logs " + container_name)
        print("  2. 检查系统资源（内存、CPU）")
        print("  3. 手动重启容器: docker restart " + container_name)
        sys.exit(1)
    
    # 5. 再次检查 API
    if check_ollama_api():
        if check_model_loaded():
            if test_model_generation():
                print_step("\n✅ 修复成功！Ollama 服务已恢复正常", "success")
                sys.exit(0)
    
    # 6. 仍然失败
    print_step("\n❌ 修复未完全成功，请进行以下检查:", "error")
    print("  1. 查看容器日志: docker logs " + container_name)
    print("  2. 检查模型是否正确安装: docker exec " + container_name + " ollama list")
    print("  3. 检查系统资源是否充足（至少需要 8GB 内存）")
    print("  4. 尝试重新拉取模型: docker exec " + container_name + " ollama pull qwen2:7b")
    sys.exit(1)


if __name__ == "__main__":
    main()
