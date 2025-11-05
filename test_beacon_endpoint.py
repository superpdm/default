#!/usr/bin/env python3
"""
Ethereum Beacon 端点测试脚本
测试多个免费的 Beacon API 提供商，找出可用的端点
"""

import requests
import json
import sys
from datetime import datetime
from typing import List, Dict, Tuple

# 要测试的 Beacon 端点列表
BEACON_ENDPOINTS = [
    {
        "name": "Ankr",
        "url": "https://rpc.ankr.com/eth_beacon",
        "free": True,
        "notes": "稳定性高，免费层限制较宽松"
    },
    {
        "name": "PublicNode",
        "url": "https://ethereum-beacon-api.publicnode.com",
        "free": True,
        "notes": "社区维护的公共端点"
    },
    {
        "name": "ETHStaker",
        "url": "https://beaconstate.ethstaker.cc",
        "free": True,
        "notes": "ETH Staker 社区提供"
    },
    {
        "name": "Chainstack Public",
        "url": "https://beacon-nd-123-456-789.p2pify.com",
        "free": True,
        "notes": "可能不稳定，仅供测试"
    }
]

class Colors:
    """终端颜色代码"""
    RED = '\033[0;31m'
    GREEN = '\033[0;32m'
    YELLOW = '\033[1;33m'
    BLUE = '\033[0;34m'
    NC = '\033[0m'  # No Color

def test_beacon_endpoint(endpoint: Dict) -> Tuple[bool, str, Dict]:
    """
    测试单个 Beacon 端点

    Args:
        endpoint: 包含端点信息的字典

    Returns:
        (是否成功, 错误信息, 响应数据)
    """
    url = endpoint['url']
    genesis_url = f"{url}/eth/v1/beacon/genesis"

    try:
        response = requests.get(genesis_url, timeout=10)

        if response.status_code == 200:
            try:
                data = response.json()

                # 检查是否有 genesis_time
                if 'data' in data and 'genesis_time' in data['data']:
                    genesis_time = int(data['data']['genesis_time'])
                    genesis_validators_root = data['data'].get('genesis_validators_root', 'N/A')

                    return True, "", {
                        'genesis_time': genesis_time,
                        'genesis_validators_root': genesis_validators_root,
                        'genesis_date': datetime.fromtimestamp(genesis_time).strftime('%Y-%m-%d %H:%M:%S')
                    }
                else:
                    return False, "响应中缺少 genesis_time", {}
            except json.JSONDecodeError:
                return False, f"无效的 JSON 响应 (可能返回了 HTML): {response.text[:100]}", {}
        else:
            return False, f"HTTP {response.status_code}: {response.text[:100]}", {}

    except requests.exceptions.Timeout:
        return False, "连接超时 (>10s)", {}
    except requests.exceptions.ConnectionError:
        return False, "连接失败 (网络错误)", {}
    except Exception as e:
        return False, f"未知错误: {str(e)}", {}

def test_beacon_state(url: str) -> bool:
    """
    测试 Beacon State API 端点

    Args:
        url: Beacon 端点 URL

    Returns:
        是否成功
    """
    try:
        state_url = f"{url}/eth/v1/beacon/states/head/finality_checkpoints"
        response = requests.get(state_url, timeout=10)
        return response.status_code == 200
    except:
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("  Ethereum Beacon Chain 端点连接测试")
    print("=" * 60)
    print()

    if len(sys.argv) > 1:
        # 测试用户提供的自定义端点
        custom_url = sys.argv[1]
        print(f"测试自定义端点: {custom_url}\n")
        BEACON_ENDPOINTS.insert(0, {
            "name": "自定义端点",
            "url": custom_url,
            "free": True,
            "notes": "用户提供"
        })

    successful_endpoints = []
    failed_endpoints = []

    for idx, endpoint in enumerate(BEACON_ENDPOINTS, 1):
        print(f"{Colors.BLUE}[{idx}/{len(BEACON_ENDPOINTS)}]{Colors.NC} 测试: {endpoint['name']}")
        print(f"  URL: {endpoint['url']}")
        print(f"  说明: {endpoint['notes']}")

        success, error, data = test_beacon_endpoint(endpoint)

        if success:
            print(f"  状态: {Colors.GREEN}✓ 可用{Colors.NC}")
            print(f"  Genesis Time: {data['genesis_time']}")
            print(f"  Genesis Date: {data['genesis_date']}")
            print(f"  Genesis Validators Root: {data['genesis_validators_root'][:16]}...")

            # 测试 State API
            if test_beacon_state(endpoint['url']):
                print(f"  State API: {Colors.GREEN}✓ 可用{Colors.NC}")
            else:
                print(f"  State API: {Colors.YELLOW}⚠ 不可用{Colors.NC}")

            successful_endpoints.append(endpoint)
        else:
            print(f"  状态: {Colors.RED}✗ 失败{Colors.NC}")
            print(f"  错误: {error}")
            failed_endpoints.append((endpoint, error))

        print()

    # 打印总结
    print("=" * 60)
    print("  测试总结")
    print("=" * 60)
    print(f"成功: {Colors.GREEN}{len(successful_endpoints)}{Colors.NC} / {len(BEACON_ENDPOINTS)}")
    print()

    if successful_endpoints:
        print(f"{Colors.GREEN}✓ 可用的端点:{Colors.NC}")
        for endpoint in successful_endpoints:
            print(f"  • {endpoint['name']}: {endpoint['url']}")

        print()
        print(f"{Colors.YELLOW}Arbitrum 节点配置示例:{Colors.NC}")
        recommended = successful_endpoints[0]
        print(f"  ./nitro \\")
        print(f"    --l1.url=<YOUR_ETH_L1_RPC> \\")
        print(f"    --l1.beacon={recommended['url']} \\")
        print(f"    --l2.chain-id=42161 \\")
        print(f"    [其他参数...]")

        print()
        print(f"{Colors.YELLOW}Docker 配置示例:{Colors.NC}")
        print(f"  environment:")
        print(f"    - L1_BEACON_URL={recommended['url']}")

        print()
        print(f"{Colors.YELLOW}环境变量配置:{Colors.NC}")
        print(f"  export L1_BEACON_URL={recommended['url']}")
    else:
        print(f"{Colors.RED}✗ 所有端点测试均失败！{Colors.NC}")
        print()
        print("可能的原因:")
        print("  1. 网络连接问题 (无法访问外部 HTTPS 服务)")
        print("  2. 防火墙或代理阻止了连接")
        print("  3. DNS 解析失败")
        print()
        print("建议:")
        print("  1. 检查网络连接")
        print("  2. 尝试使用 VPN 或代理")
        print("  3. 注册付费服务 (QuickNode, Infura, Alchemy)")
        print("  4. 运行本地 Beacon 节点")
        print()
        print("运行本地 Lighthouse Beacon 节点:")
        print("  docker run -d -p 5052:5052 sigp/lighthouse:latest \\")
        print("    lighthouse bn --network mainnet --http --http-address 0.0.0.0")

    print()
    print("=" * 60)

    # 如果有失败的端点，显示详细错误
    if failed_endpoints and successful_endpoints:
        print()
        print(f"{Colors.YELLOW}失败的端点详情:{Colors.NC}")
        for endpoint, error in failed_endpoints:
            print(f"  • {endpoint['name']}: {error}")

    # 返回状态码
    sys.exit(0 if successful_endpoints else 1)

if __name__ == "__main__":
    main()
