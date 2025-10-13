#!/usr/bin/env python3
"""
配置系统验证脚本
用于测试统一配置管理系统
"""

import sys
from pathlib import Path

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_config_loading():
    """测试配置加载"""
    print("=" * 60)
    print("测试1: 配置加载")
    print("=" * 60)
    
    try:
        from config.unified_config import UnifiedConfig
        
        # 加载配置
        config = UnifiedConfig()
        
        print("✅ 配置加载成功")
        print(f"  应用名称: {config.application.name}")
        print(f"  应用版本: {config.application.version}")
        print(f"  调试模式: {config.application.debug_mode}")
        print(f"  日志级别: {config.application.log_level}")
        print()
        
        return True
    except Exception as e:
        print(f"❌ 配置加载失败: {e}")
        return False


def test_elasticsearch_config():
    """测试Elasticsearch配置"""
    print("=" * 60)
    print("测试2: Elasticsearch配置")
    print("=" * 60)
    
    try:
        from config.unified_config import UnifiedConfig
        
        config = UnifiedConfig()
        es_config = config.elasticsearch
        
        print("✅ Elasticsearch配置加载成功")
        print(f"  URL: {es_config.url}")
        print(f"  索引前缀: {es_config.index_prefix}")
        print(f"  连接超时: {es_config.connection_timeout}秒")
        print(f"  请求超时: {es_config.request_timeout}秒")
        print()
        
        return True
    except Exception as e:
        print(f"❌ Elasticsearch配置测试失败: {e}")
        return False


def test_config_validation():
    """测试配置验证"""
    print("=" * 60)
    print("测试3: 配置验证")
    print("=" * 60)
    
    try:
        from config.unified_config import UnifiedConfig
        
        config = UnifiedConfig()
        validation_result = config.validate_config()
        
        print(f"✅ 配置验证完成")
        print(f"  有效性: {validation_result['valid']}")
        print(f"  错误数: {len(validation_result['errors'])}")
        print(f"  警告数: {len(validation_result['warnings'])}")
        
        if validation_result['errors']:
            print("\n  错误:")
            for error in validation_result['errors']:
                print(f"    - {error}")
        
        if validation_result['warnings']:
            print("\n  警告:")
            for warning in validation_result['warnings']:
                print(f"    - {warning}")
        
        print()
        return True
    except Exception as e:
        print(f"❌ 配置验证失败: {e}")
        return False


def test_config_export():
    """测试配置导出"""
    print("=" * 60)
    print("测试4: 配置导出")
    print("=" * 60)
    
    try:
        from config.unified_config import UnifiedConfig
        import json
        
        config = UnifiedConfig()
        config_dict = config.to_dict()
        
        print("✅ 配置导出成功")
        print(f"  配置模块数: {len(config_dict)}")
        print("\n  配置模块:")
        for key in config_dict.keys():
            print(f"    - {key}")
        
        # 验证敏感信息已隐藏
        if config_dict['security']['jwt_secret_key'] == '***HIDDEN***':
            print("\n  ✅ 敏感信息已正确隐藏")
        else:
            print("\n  ⚠️  警告: 敏感信息未隐藏")
        
        print()
        return True
    except Exception as e:
        print(f"❌ 配置导出失败: {e}")
        return False


def test_yaml_loading():
    """测试YAML配置加载"""
    print("=" * 60)
    print("测试5: YAML配置加载")
    print("=" * 60)
    
    try:
        from config.unified_config import UnifiedConfig
        
        # 测试从YAML加载
        if Path("config.yaml").exists():
            config = UnifiedConfig.load_from_yaml()
            print("✅ YAML配置加载成功")
            print(f"  应用名称: {config.application.name}")
        else:
            print("⚠️  config.yaml文件不存在，跳过测试")
        
        print()
        return True
    except Exception as e:
        print(f"❌ YAML配置加载失败: {e}")
        return False


def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("统一配置管理系统验证")
    print("=" * 60)
    print()
    
    tests = [
        test_config_loading,
        test_elasticsearch_config,
        test_config_validation,
        test_config_export,
        test_yaml_loading,
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ 测试执行失败: {e}")
            results.append(False)
    
    # 汇总结果
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    print(f"总测试数: {len(results)}")
    print(f"通过: {sum(results)}")
    print(f"失败: {len(results) - sum(results)}")
    
    if all(results):
        print("\n✅ 所有测试通过!")
        return 0
    else:
        print("\n❌ 部分测试失败，请检查配置")
        return 1


if __name__ == "__main__":
    sys.exit(main())
