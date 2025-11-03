#!/bin/bash
# 知识库文档上传脚本
# 将所有创建的知识库文档上传到向量数据库

echo "=== 知识库文档上传工具 ==="
echo ""

# 配置
API_BASE="http://localhost:8003"
KNOWLEDGE_BASE_DIR="/data/workspace/AIOperation/knowledge_base"

# 检查服务是否运行
echo "1. 检查知识库服务状态..."
if ! curl -s "${API_BASE}/health" > /dev/null 2>&1; then
    echo "❌ 错误: 知识库服务(8003端口)未运行"
    echo "请先启动服务: python3 enhanced_api_server_v2.py"
    exit 1
fi
echo "✅ 服务运行正常"
echo ""

# 定义要上传的文档
declare -A documents=(
    ["${KNOWLEDGE_BASE_DIR}/parsing/api_parsing_dns.md"]="DNS解析结果解析指导|api_parsing|dns,parsing,api"
    ["${KNOWLEDGE_BASE_DIR}/parsing/api_parsing_ping.md"]="Ping测试结果解析指导|api_parsing|ping,parsing,api"
    ["${KNOWLEDGE_BASE_DIR}/parsing/api_parsing_http.md"]="HTTP服务检查结果解析指导|api_parsing|http,parsing,api"
    ["${KNOWLEDGE_BASE_DIR}/flows/diagnosis_flow_website.md"]="网站访问故障诊断流程|diagnosis_flow|website,diagnosis,flow"
    ["${KNOWLEDGE_BASE_DIR}/mappings/parameter_mapping_network.md"]="网络诊断参数映射规则|parameter_mapping|network,mapping,parameters"
    ["${KNOWLEDGE_BASE_DIR}/context/context_management_network.md"]="网络诊断上下文管理|context_management|network,context,management"
    ["${KNOWLEDGE_BASE_DIR}/errors/error_handling_network.md"]="网络诊断错误处理策略|error_handling|network,error,handling"
)

# 上传文档
echo "2. 开始上传知识库文档..."
success_count=0
fail_count=0

for file_path in "${!documents[@]}"; do
    IFS='|' read -r title category tags <<< "${documents[$file_path]}"
    
    echo ""
    echo "上传: $(basename $file_path)"
    echo "  标题: $title"
    echo "  分类: $category"
    
    if [ ! -f "$file_path" ]; then
        echo "  ❌ 文件不存在"
        ((fail_count++))
        continue
    fi
    
    # 执行上传
    response=$(curl -s -X POST "${API_BASE}/api/v1/knowledge/documents/upload" \
        -F "file=@${file_path}" \
        -F "title=${title}" \
        -F "category=${category}" \
        -F "tags=${tags}" \
        -F "document_type=markdown")
    
    # 检查响应
    if echo "$response" | grep -q '"success":true\|"code":200'; then
        echo "  ✅ 上传成功"
        ((success_count++))
    else
        echo "  ❌ 上传失败"
        echo "  响应: $response"
        ((fail_count++))
    fi
done

echo ""
echo "=== 上传完成 ==="
echo "成功: $success_count 个"
echo "失败: $fail_count 个"
echo ""

if [ $fail_count -eq 0 ]; then
    echo "✅ 所有文档上传成功!"
    exit 0
else
    echo "⚠️  部分文档上传失败,请检查错误信息"
    exit 1
fi
