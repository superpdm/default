#!/bin/bash

# Beacon 端点测试脚本
# 用于验证 Beacon API 端点是否正常工作

set -e

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 要测试的 Beacon 端点列表
declare -a ENDPOINTS=(
    "https://rpc.ankr.com/eth_beacon"
    "https://ethereum-beacon-api.publicnode.com"
    "https://beaconstate.ethstaker.cc"
)

echo "=========================================="
echo "  Ethereum Beacon 端点连接测试"
echo "=========================================="
echo ""

test_endpoint() {
    local endpoint=$1
    echo -e "${YELLOW}测试端点:${NC} $endpoint"

    # 测试 genesis 端点
    local genesis_url="${endpoint}/eth/v1/beacon/genesis"

    echo -n "  检查 genesis 端点... "

    response=$(curl -s -w "\n%{http_code}" --max-time 10 "$genesis_url" 2>&1)
    http_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')

    if [ "$http_code" = "200" ]; then
        # 检查响应是否是有效的 JSON
        if echo "$body" | jq empty 2>/dev/null; then
            # 提取 genesis_time
            genesis_time=$(echo "$body" | jq -r '.data.genesis_time' 2>/dev/null)

            if [ "$genesis_time" != "null" ] && [ -n "$genesis_time" ]; then
                echo -e "${GREEN}✓ 成功${NC}"
                echo "    Genesis Time: $genesis_time"
                echo "    HTTP 状态码: $http_code"

                # 转换 Unix 时间戳为可读日期
                if command -v date &> /dev/null; then
                    readable_date=$(date -d @"$genesis_time" 2>/dev/null || date -r "$genesis_time" 2>/dev/null || echo "N/A")
                    echo "    Genesis 日期: $readable_date"
                fi

                return 0
            else
                echo -e "${RED}✗ 失败${NC}"
                echo "    错误: 无法解析 genesis_time"
                echo "    响应: ${body:0:200}"
                return 1
            fi
        else
            echo -e "${RED}✗ 失败${NC}"
            echo "    错误: 响应不是有效的 JSON (可能返回了 HTML)"
            echo "    HTTP 状态码: $http_code"
            echo "    响应预览: ${body:0:200}"
            return 1
        fi
    else
        echo -e "${RED}✗ 失败${NC}"
        echo "    HTTP 状态码: $http_code"
        echo "    响应预览: ${body:0:200}"
        return 1
    fi
}

# 测试所有端点
echo "开始测试 ${#ENDPOINTS[@]} 个端点..."
echo ""

success_count=0
failed_endpoints=()

for endpoint in "${ENDPOINTS[@]}"; do
    if test_endpoint "$endpoint"; then
        ((success_count++))
    else
        failed_endpoints+=("$endpoint")
    fi
    echo ""
done

# 总结
echo "=========================================="
echo "  测试总结"
echo "=========================================="
echo "成功: $success_count / ${#ENDPOINTS[@]}"
echo ""

if [ $success_count -gt 0 ]; then
    echo -e "${GREEN}推荐使用以下可用端点:${NC}"
    for endpoint in "${ENDPOINTS[@]}"; do
        # 重新测试以找出成功的端点
        if curl -s --max-time 5 "${endpoint}/eth/v1/beacon/genesis" | jq empty 2>/dev/null; then
            echo "  ✓ $endpoint"
        fi
    done
    echo ""
    echo "使用示例:"
    echo "  ./nitro --l1.beacon=https://rpc.ankr.com/eth_beacon [其他参数...]"
else
    echo -e "${RED}所有端点测试均失败！${NC}"
    echo ""
    echo "可能的原因:"
    echo "  1. 网络连接问题"
    echo "  2. 防火墙阻止了出站 HTTPS 连接"
    echo "  3. DNS 解析问题"
    echo ""
    echo "建议:"
    echo "  1. 检查网络连接: ping 8.8.8.8"
    echo "  2. 检查 DNS: nslookup rpc.ankr.com"
    echo "  3. 尝试使用代理或 VPN"
    echo "  4. 考虑运行本地 Beacon 节点"
fi

echo ""
echo "=========================================="

# 测试自定义端点（如果提供）
if [ -n "$1" ]; then
    echo ""
    echo "测试自定义端点: $1"
    test_endpoint "$1"
fi
