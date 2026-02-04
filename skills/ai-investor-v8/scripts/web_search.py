#!/usr/bin/env python3
"""
AI 搜索工具 (Brave Search API)

用于补充脚本无法自动获取的数据，包括：
- 机构持仓 (13F) - SOP-004 Step 5
- 内部人交易 (Form 4) - SOP-004 Step 5
- G端合同新闻 - ET-AP-003
- 最新新闻和风险排雷 - SOP-003

数据来源：Brave Search API (免费额度充足)

Usage:
    python web_search.py "NVDA latest news"           # 自定义搜索
    python web_search.py NVDA --13f                   # 机构持仓
    python web_search.py NVDA --insider               # 内部人交易
    python web_search.py PLTR --gov                   # G端合同新闻
    python web_search.py NVDA --risk                  # 风险排雷
    python web_search.py NVDA --earnings              # 最新财报
    python web_search.py NVDA --all                   # 全面搜索
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    import requests
except ImportError:
    print("Error: requests 未安装。请运行: pip install requests")
    sys.exit(1)

try:
    import yaml
except ImportError:
    yaml = None


# ============================================================
# 配置
# ============================================================

BRAVE_API_KEY = os.environ.get('BRAVE_API_KEY', '')
BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"


def load_config():
    """加载配置文件，获取 API Key"""
    global BRAVE_API_KEY
    
    if BRAVE_API_KEY:
        return
    
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists() and yaml:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            BRAVE_API_KEY = config.get('api_keys', {}).get('brave', '')
    
    # 硬编码备用
    if not BRAVE_API_KEY:
        BRAVE_API_KEY = 'BSA5O_ivkz6isM90FLSJzH2rjhq1zDA'


# ============================================================
# 搜索模板
# ============================================================

SEARCH_TEMPLATES = {
    "13f": {
        "name": "机构持仓 (13F)",
        "module": "SOP-004 Step 5",
        "query": "{ticker} 13F institutional ownership hedge fund holdings",
        "description": "搜索对冲基金和机构投资者的持仓变动"
    },
    "insider": {
        "name": "内部人交易 (Form 4)",
        "module": "SOP-004 Step 5",
        "query": "{ticker} insider trading Form 4 CEO CFO buy sell",
        "description": "搜索高管和内部人的股票买卖记录"
    },
    "gov": {
        "name": "G端合同新闻",
        "module": "ET-AP-003",
        "query": "{ticker} government contract DOD NASA federal award",
        "description": "搜索政府/国防部合同相关新闻"
    },
    "risk": {
        "name": "风险排雷",
        "module": "SOP-003",
        "query": "{ticker} SEC investigation lawsuit fraud scandal warning",
        "description": "搜索潜在风险、诉讼、监管问题"
    },
    "earnings": {
        "name": "最新财报",
        "module": "SOP-004 Step 3",
        "query": "{ticker} earnings report Q4 2025 revenue profit guidance",
        "description": "搜索最新财报和业绩指引"
    },
    "news": {
        "name": "最新新闻",
        "module": "通用",
        "query": "{ticker} stock news today latest",
        "description": "搜索股票最新新闻动态"
    },
    "analyst": {
        "name": "分析师评级",
        "module": "SOP-004",
        "query": "{ticker} analyst rating upgrade downgrade price target",
        "description": "搜索分析师评级和目标价变动"
    }
}


# ============================================================
# 核心搜索函数
# ============================================================

def brave_search(query: str, count: int = 10) -> dict:
    """
    使用 Brave Search API 进行搜索
    
    Args:
        query: 搜索关键词
        count: 返回结果数量 (1-20)
    
    Returns:
        搜索结果字典
    """
    load_config()
    
    if not BRAVE_API_KEY:
        return {
            "success": False,
            "error": "Brave API Key 未配置"
        }
    
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": BRAVE_API_KEY
    }
    
    params = {
        "q": query,
        "count": min(count, 20),
        "freshness": "pw",  # 过去一周
        "text_decorations": False
    }
    
    try:
        response = requests.get(
            BRAVE_SEARCH_URL,
            headers=headers,
            params=params,
            timeout=15
        )
        response.raise_for_status()
        data = response.json()
        
        # 提取 web 结果
        web_results = data.get("web", {}).get("results", [])
        
        results = []
        for item in web_results:
            results.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "description": item.get("description", ""),
                "age": item.get("age", ""),
                "source": item.get("meta_url", {}).get("hostname", "")
            })
        
        return {
            "success": True,
            "query": query,
            "count": len(results),
            "results": results
        }
        
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": str(e),
            "query": query
        }


def search_by_template(ticker: str, template_key: str) -> dict:
    """
    使用预设模板搜索
    
    Args:
        ticker: 股票代码
        template_key: 模板键名 (13f, insider, gov, risk, earnings, news, analyst)
    
    Returns:
        搜索结果
    """
    if template_key not in SEARCH_TEMPLATES:
        return {
            "success": False,
            "error": f"未知模板: {template_key}",
            "available_templates": list(SEARCH_TEMPLATES.keys())
        }
    
    template = SEARCH_TEMPLATES[template_key]
    query = template["query"].format(ticker=ticker.upper())
    
    result = brave_search(query, count=10)
    
    if result["success"]:
        result["template"] = template_key
        result["template_name"] = template["name"]
        result["module"] = template["module"]
        result["ticker"] = ticker.upper()
        result["timestamp"] = datetime.now().isoformat()
    
    return result


def comprehensive_search(ticker: str) -> dict:
    """
    对股票进行全面搜索（所有模板）
    
    Args:
        ticker: 股票代码
    
    Returns:
        包含所有模板搜索结果的字典
    """
    ticker = ticker.upper()
    all_results = {
        "success": True,
        "ticker": ticker,
        "timestamp": datetime.now().isoformat(),
        "searches": {}
    }
    
    for key in ["news", "earnings", "analyst", "risk", "insider", "13f", "gov"]:
        result = search_by_template(ticker, key)
        all_results["searches"][key] = {
            "name": SEARCH_TEMPLATES[key]["name"],
            "module": SEARCH_TEMPLATES[key]["module"],
            "success": result.get("success", False),
            "count": result.get("count", 0),
            "top_results": result.get("results", [])[:3]  # 每个模板只取前3条
        }
    
    # 汇总
    total_results = sum(s["count"] for s in all_results["searches"].values())
    all_results["summary"] = {
        "total_results": total_results,
        "templates_used": len(all_results["searches"])
    }
    
    return all_results


# ============================================================
# 格式化输出
# ============================================================

def format_results_for_display(result: dict) -> str:
    """格式化搜索结果为可读文本"""
    if not result.get("success"):
        return f"❌ 搜索失败: {result.get('error', '未知错误')}"
    
    lines = []
    
    if "template_name" in result:
        lines.append(f"🔍 {result['template_name']} - {result['ticker']}")
        lines.append(f"📋 模块: {result['module']}")
        lines.append(f"🔎 搜索词: {result['query']}")
        lines.append(f"📊 结果数: {result['count']}")
        lines.append("-" * 50)
    
    for i, item in enumerate(result.get("results", [])[:5], 1):
        lines.append(f"\n{i}. {item['title']}")
        if item.get("age"):
            lines.append(f"   ⏰ {item['age']}")
        lines.append(f"   📝 {item['description'][:150]}...")
        lines.append(f"   🔗 {item['url']}")
    
    return "\n".join(lines)


# ============================================================
# 主函数
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description='AI 搜索工具 (Brave Search API)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
    python web_search.py "NVDA latest news"    # 自定义搜索
    python web_search.py NVDA --13f            # 机构持仓
    python web_search.py NVDA --insider        # 内部人交易
    python web_search.py PLTR --gov            # G端合同
    python web_search.py NVDA --risk           # 风险排雷
    python web_search.py NVDA --all            # 全面搜索
        """
    )
    
    parser.add_argument('query', help='搜索关键词或股票代码')
    parser.add_argument('--13f', dest='search_13f', action='store_true',
                        help='搜索机构持仓 (13F)')
    parser.add_argument('--insider', action='store_true',
                        help='搜索内部人交易 (Form 4)')
    parser.add_argument('--gov', action='store_true',
                        help='搜索G端合同新闻')
    parser.add_argument('--risk', action='store_true',
                        help='搜索风险/诉讼/监管问题')
    parser.add_argument('--earnings', action='store_true',
                        help='搜索最新财报')
    parser.add_argument('--news', action='store_true',
                        help='搜索最新新闻')
    parser.add_argument('--analyst', action='store_true',
                        help='搜索分析师评级')
    parser.add_argument('--all', action='store_true',
                        help='全面搜索（所有模板）')
    parser.add_argument('--count', type=int, default=10,
                        help='返回结果数量 (默认 10)')
    parser.add_argument('--json', action='store_true',
                        help='输出 JSON 格式')
    
    args = parser.parse_args()
    
    # 确定搜索类型
    if args.all:
        result = comprehensive_search(args.query)
    elif args.search_13f:
        result = search_by_template(args.query, "13f")
    elif args.insider:
        result = search_by_template(args.query, "insider")
    elif args.gov:
        result = search_by_template(args.query, "gov")
    elif args.risk:
        result = search_by_template(args.query, "risk")
    elif args.earnings:
        result = search_by_template(args.query, "earnings")
    elif args.news:
        result = search_by_template(args.query, "news")
    elif args.analyst:
        result = search_by_template(args.query, "analyst")
    else:
        # 自定义搜索
        result = brave_search(args.query, args.count)
    
    # 输出
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if args.all:
            # 全面搜索的特殊格式
            print(f"\n{'='*60}")
            print(f"🔍 {result['ticker']} 全面搜索报告")
            print(f"{'='*60}")
            
            for key, search in result.get("searches", {}).items():
                print(f"\n📋 {search['name']} ({search['module']})")
                print(f"   找到 {search['count']} 条结果")
                for i, item in enumerate(search.get("top_results", []), 1):
                    print(f"   {i}. {item['title'][:60]}...")
            
            print(f"\n{'='*60}")
            print(f"总计: {result['summary']['total_results']} 条结果")
        else:
            print(format_results_for_display(result))


if __name__ == "__main__":
    main()
