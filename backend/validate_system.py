#!/usr/bin/env python3
"""
增强版后端系统验证脚本
验证所有关键功能是否正常工作
"""

import asyncio
import sys
import time
from pathlib import Path

# 添加backend目录到Python路径
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.core.config import settings
from app.core.logging import get_logger
from app.services.llm.ollama_client import get_ollama_client
from app.services.cache.redis_client import get_redis
from app.services.cache.smart_cache import get_smart_cache_manager
from app.middleware.metrics import get_metrics_collector

logger = get_logger(__name__)


class SystemValidator:
    """系统验证器"""
    
    def __init__(self):
        self.validation_results = {}
        
    async def validate_all(self) -> bool:
        """验证所有系统组件"""
        print("🔍 开始系统验证...")
        
        validations = [
            ("配置系统", self.validate_config),
            ("Ollama AI服务", self.validate_ollama),
            ("Redis缓存", self.validate_redis),
            ("智能缓存管理", self.validate_smart_cache),
            ("性能监控", self.validate_metrics),
            ("中间件系统", self.validate_middleware),
        ]
        
        all_passed = True
        
        for name, validator in validations:
            print(f"\n📋 验证 {name}...")
            try:
                result = await validator()
                if result:
                    print(f"✅ {name} - 验证通过")
                    self.validation_results[name] = {"status": "PASS", "details": "验证成功"}
                else:
                    print(f"❌ {name} - 验证失败")
                    self.validation_results[name] = {"status": "FAIL", "details": "验证失败"}
                    all_passed = False
            except Exception as e:
                print(f"❌ {name} - 验证异常: {e}")
                self.validation_results[name] = {"status": "ERROR", "details": str(e)}
                all_passed = False
        
        self.print_summary()
        return all_passed
    
    async def validate_config(self) -> bool:
        """验证配置系统"""
        try:
            # 检查关键配置
            assert settings.app_name == "AI Operation System"
            assert settings.ollama.default_model == "qwen2:7b"
            assert settings.ollama.base_url == "http://localhost:11434"
            assert settings.redis.url.startswith("redis://")
            assert settings.database.url.startswith("postgresql")
            
            # 检查优化后的配置
            assert settings.ollama.connect_timeout == 10  # 优化后的值
            assert settings.ollama.max_retries == 2       # 优化后的值
            assert settings.ollama.read_timeout == 300    # 优化后的值
            
            print("  ✓ 基础配置正确")
            print("  ✓ Ollama配置优化生效")
            print("  ✓ 超时配置已优化")
            
            return True
        except Exception as e:
            print(f"  ✗ 配置验证失败: {e}")
            return False
    
    async def validate_ollama(self) -> bool:
        """验证Ollama AI服务"""
        try:
            async with await get_ollama_client() as client:
                # 健康检查
                health = await client.health_check()
                if not health:
                    print("  ✗ Ollama服务不可访问")
                    return False
                
                print("  ✓ Ollama服务可访问")
                
                # 检查模型列表
                models = await client.list_models()
                qwen_available = any(
                    model.get("name", "").startswith("qwen2:7b") 
                    for model in models
                )
                
                if qwen_available:
                    print("  ✓ qwen2:7b模型可用")
                else:
                    print("  ⚠ qwen2:7b模型不可用，但连接正常")
                
                # 测试简单生成
                try:
                    result = await client.generate(
                        prompt="Hello, this is a test.",
                        model="qwen2:7b",
                        temperature=0.1
                    )
                    if result.get("response"):
                        print("  ✓ AI生成功能正常")
                    else:
                        print("  ⚠ AI生成功能可能有问题")
                except Exception as e:
                    print(f"  ⚠ AI生成测试失败（但连接正常）: {e}")
                
                return True
                
        except Exception as e:
            print(f"  ✗ Ollama验证失败: {e}")
            return False
    
    async def validate_redis(self) -> bool:
        """验证Redis缓存"""
        try:
            redis = get_redis()
            
            # 连接测试
            await redis.ping()
            print("  ✓ Redis连接正常")
            
            # 读写测试
            test_key = "system_validation_test"
            test_value = {"timestamp": time.time(), "test": True}
            
            await redis.set(test_key, test_value, ex=60)
            retrieved = await redis.get(test_key)
            
            if retrieved and retrieved.get("test") == True:
                print("  ✓ Redis读写功能正常")
            else:
                print("  ✗ Redis读写功能异常")
                return False
            
            # 清理测试数据
            await redis.delete(test_key)
            
            return True
            
        except Exception as e:
            print(f"  ✗ Redis验证失败: {e}")
            return False
    
    async def validate_smart_cache(self) -> bool:
        """验证智能缓存管理"""
        try:
            manager = get_smart_cache_manager()
            
            # 测试压缩缓存
            test_key = "smart_cache_test"
            test_data = {"data": "x" * 2000, "compressed": True}  # 大于压缩阈值
            
            success = await manager.set_with_compression(
                test_key, 
                test_data, 
                expire=60,
                category="validation"
            )
            
            if not success:
                print("  ✗ 智能缓存设置失败")
                return False
            
            print("  ✓ 智能缓存设置成功")
            
            # 测试带统计的获取
            retrieved = await manager.get_with_stats(test_key, "validation")
            if retrieved and retrieved.get("compressed") == True:
                print("  ✓ 智能缓存获取成功")
            else:
                print("  ✗ 智能缓存获取失败")
                return False
            
            # 测试统计信息
            stats = await manager.get_cache_stats()
            if "validation" in stats:
                print("  ✓ 缓存统计功能正常")
            else:
                print("  ⚠ 缓存统计功能可能有问题")
            
            return True
            
        except Exception as e:
            print(f"  ✗ 智能缓存验证失败: {e}")
            return False
    
    async def validate_metrics(self) -> bool:
        """验证性能监控"""
        try:
            collector = get_metrics_collector()
            
            # 测试指标收集
            from app.middleware.metrics import MetricEntry
            test_entry = MetricEntry(
                timestamp=time.time(),
                duration=0.123,
                status_code=200,
                method="GET",
                path="/test",
                client_ip="127.0.0.1"
            )
            
            await collector.record_request(test_entry)
            print("  ✓ 指标记录功能正常")
            
            # 测试统计摘要
            summary = await collector.get_metrics_summary()
            if summary.get("status") != "no_data":
                print("  ✓ 指标统计功能正常")
            else:
                print("  ⚠ 指标统计功能可能有问题")
            
            # 测试Prometheus格式
            prometheus_metrics = await collector.get_prometheus_metrics()
            if prometheus_metrics:
                print("  ✓ Prometheus指标导出正常")
            else:
                print("  ⚠ Prometheus指标导出可能有问题")
            
            return True
            
        except Exception as e:
            print(f"  ✗ 性能监控验证失败: {e}")
            return False
    
    async def validate_middleware(self) -> bool:
        """验证中间件系统"""
        try:
            # 验证中间件导入
            from app.middleware import (
                metrics_middleware, health_check_middleware,
                rate_limit_middleware, logging_middleware,
                error_handler_middleware, security_middleware
            )
            
            print("  ✓ 所有中间件模块导入成功")
            
            # 验证中间件配置
            assert metrics_middleware is not None
            assert health_check_middleware is not None
            assert rate_limit_middleware is not None
            
            print("  ✓ 中间件实例化成功")
            
            return True
            
        except Exception as e:
            print(f"  ✗ 中间件验证失败: {e}")
            return False
    
    def print_summary(self):
        """打印验证摘要"""
        print("\n" + "="*50)
        print("🎯 系统验证摘要")
        print("="*50)
        
        passed = sum(1 for r in self.validation_results.values() if r["status"] == "PASS")
        total = len(self.validation_results)
        
        for name, result in self.validation_results.items():
            status_icon = {"PASS": "✅", "FAIL": "❌", "ERROR": "💥"}[result["status"]]
            print(f"{status_icon} {name}: {result['status']}")
            if result["status"] != "PASS":
                print(f"    详情: {result['details']}")
        
        print(f"\n📊 验证结果: {passed}/{total} 通过")
        
        if passed == total:
            print("🎉 所有验证通过！系统就绪。")
        else:
            print("⚠️  存在验证失败的组件，请检查。")


async def main():
    """主函数"""
    validator = SystemValidator()
    success = await validator.validate_all()
    
    if success:
        print("\n🚀 系统验证完成，可以启动服务！")
        sys.exit(0)
    else:
        print("\n❌ 系统验证失败，请修复问题后重试。")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())