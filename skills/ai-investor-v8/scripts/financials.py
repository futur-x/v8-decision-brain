#!/usr/bin/env python3
"""
财务数据与历史估值脚本 (Layer 1: SOP-004)

功能：
- 获取历史 5 年 PE/PS/PB 估值数据
- 计算估值分位数和均值
- 获取详细财务指标（毛利率、ROE、现金流等）
- 同行业对比估值

数据来源：Financial Modeling Prep (FMP) API

Usage:
    python financials.py AAPL                    # 完整财务分析
    python financials.py AAPL --valuation        # 仅估值对比
    python financials.py AAPL --metrics          # 仅关键指标
    python financials.py AAPL --peers            # 同行业对比
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

# 尝试导入 requests
try:
    import requests
except ImportError:
    print("Error: requests 未安装。请运行: pip install requests")
    sys.exit(1)

# 尝试导入 yaml
try:
    import yaml
except ImportError:
    yaml = None


# ============================================================
# 配置
# ============================================================

# FMP API Key - 从环境变量或配置文件读取
FMP_API_KEY = os.environ.get('FMP_API_KEY', '')

# API 基础 URL
FMP_BASE_URL = "https://financialmodelingprep.com/stable"


def load_config():
    """加载配置文件，获取 API Key"""
    global FMP_API_KEY
    
    # 优先使用环境变量
    if FMP_API_KEY:
        return
    
    # 尝试从配置文件读取
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists() and yaml:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            FMP_API_KEY = config.get('api_keys', {}).get('fmp', '')
    
    # 如果还是没有，使用硬编码的备用 Key（开发用）
    if not FMP_API_KEY:
        FMP_API_KEY = 'IJHvkxQaoAuLffvRCdPpYiENGZi11cuw'


def fmp_request(endpoint: str, params: dict = None) -> Optional[dict]:
    """发送 FMP API 请求"""
    load_config()
    
    if not FMP_API_KEY:
        return {"error": "FMP API Key 未配置"}
    
    url = f"{FMP_BASE_URL}/{endpoint}"
    params = params or {}
    params['apikey'] = FMP_API_KEY
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}


# ============================================================
# 历史估值对比 (SOP-004 Step 4)
# ============================================================

def get_historical_valuation(symbol: str, years: int = 5) -> dict:
    """
    获取历史估值数据并计算分位数
    
    对应 origin_v8.md SOP-004 Step 4: 估值锚点
    "对比历史 5 年 PE/PS 均值，判断当前是高估还是低估"
    
    Args:
        symbol: 股票代码
        years: 历史年数 (默认 5 年)
    
    Returns:
        包含历史估值对比的字典
    """
    # 获取历史财务比率 (年度数据，减少 API 调用)
    data = fmp_request("ratios", {"symbol": symbol, "limit": years, "period": "annual"})
    
    if isinstance(data, dict) and "error" in data:
        return {
            "success": False,
            "error": data["error"],
            "symbol": symbol
        }
    
    if not data or len(data) == 0:
        return {
            "success": False,
            "error": f"无法获取 {symbol} 的历史数据",
            "symbol": symbol
        }
    
    # 提取 PE/PS/PB 历史数据
    pe_history = []
    ps_history = []
    pb_history = []
    
    for record in data:
        pe = record.get('priceToEarningsRatio')
        ps = record.get('priceToSalesRatio')
        pb = record.get('priceToBookRatio')
        
        if pe and pe > 0 and pe < 1000:  # 过滤异常值
            pe_history.append(pe)
        if ps and ps > 0 and ps < 500:
            ps_history.append(ps)
        if pb and pb > 0 and pb < 500:
            pb_history.append(pb)
    
    # 当前估值 (最新一条)
    current = data[0]
    current_pe = current.get('priceToEarningsRatio', 0)
    current_ps = current.get('priceToSalesRatio', 0)
    current_pb = current.get('priceToBookRatio', 0)
    
    # 计算统计数据
    def calc_stats(values: list, current: float) -> dict:
        if not values or len(values) < 2:
            return {"insufficient_data": True}
        
        sorted_vals = sorted(values)
        n = len(sorted_vals)
        avg = sum(values) / n
        min_val = min(values)
        max_val = max(values)
        
        # 计算分位数 (当前值在历史中的位置)
        below_count = sum(1 for v in values if v < current)
        percentile = (below_count / n) * 100
        
        # 计算相对均值的偏离
        deviation_from_avg = ((current - avg) / avg * 100) if avg > 0 else 0
        
        return {
            "current": round(current, 2),
            "avg_5y": round(avg, 2),
            "min_5y": round(min_val, 2),
            "max_5y": round(max_val, 2),
            "percentile": round(percentile, 1),
            "deviation_from_avg_percent": round(deviation_from_avg, 1),
            "data_points": n
        }
    
    pe_stats = calc_stats(pe_history, current_pe)
    ps_stats = calc_stats(ps_history, current_ps)
    pb_stats = calc_stats(pb_history, current_pb)
    
    # 综合估值评估
    def assess_valuation(pe_stats: dict, ps_stats: dict) -> dict:
        if pe_stats.get("insufficient_data") and ps_stats.get("insufficient_data"):
            return {
                "level": "unknown",
                "assessment": "数据不足，无法评估"
            }
        
        # 使用 PE 分位数为主，PS 为辅
        pe_pct = pe_stats.get("percentile", 50)
        ps_pct = ps_stats.get("percentile", 50)
        
        # 加权平均 (PE 权重 60%, PS 权重 40%)
        weighted_pct = pe_pct * 0.6 + ps_pct * 0.4
        
        if weighted_pct >= 80:
            level = "very_high"
            assessment = f"估值极高，处于历史 {weighted_pct:.0f}% 分位，谨慎！"
            action = "不建议追高，等待回调"
        elif weighted_pct >= 60:
            level = "high"
            assessment = f"估值偏高，处于历史 {weighted_pct:.0f}% 分位"
            action = "可小仓位试探，大仓位等待"
        elif weighted_pct >= 40:
            level = "fair"
            assessment = f"估值合理，处于历史 {weighted_pct:.0f}% 分位"
            action = "正常配置"
        elif weighted_pct >= 20:
            level = "low"
            assessment = f"估值偏低，处于历史 {weighted_pct:.0f}% 分位"
            action = "可考虑加仓"
        else:
            level = "very_low"
            assessment = f"估值极低，处于历史 {weighted_pct:.0f}% 分位，机会？"
            action = "重点关注，可能是机会"
        
        return {
            "level": level,
            "weighted_percentile": round(weighted_pct, 1),
            "assessment": assessment,
            "suggested_action": action
        }
    
    valuation_assessment = assess_valuation(pe_stats, ps_stats)
    
    return {
        "success": True,
        "code": "SOP-004-VALUATION",
        "name": "历史估值对比",
        "symbol": symbol,
        "timestamp": datetime.now().isoformat(),
        "analysis_period": f"{years} 年",
        "pe_ratio": pe_stats,
        "ps_ratio": ps_stats,
        "pb_ratio": pb_stats,
        "overall_assessment": valuation_assessment,
        "data_source": "Financial Modeling Prep"
    }


# ============================================================
# 关键财务指标 (SOP-004 Step 3)
# ============================================================

def get_key_metrics(symbol: str) -> dict:
    """
    获取关键财务指标
    
    对应 origin_v8.md SOP-004 Step 3: 财务排雷
    "毛利率、现金流、负债率等关键指标"
    
    Args:
        symbol: 股票代码
    
    Returns:
        包含关键财务指标的字典
    """
    # 获取关键指标
    metrics_data = fmp_request("key-metrics", {"symbol": symbol, "limit": 5})
    ratios_data = fmp_request("ratios", {"symbol": symbol, "limit": 5})
    
    if isinstance(metrics_data, dict) and "error" in metrics_data:
        return {
            "success": False,
            "error": metrics_data["error"],
            "symbol": symbol
        }
    
    if not metrics_data or len(metrics_data) == 0:
        return {
            "success": False,
            "error": f"无法获取 {symbol} 的财务指标",
            "symbol": symbol
        }
    
    current = metrics_data[0]
    current_ratios = ratios_data[0] if ratios_data and len(ratios_data) > 0 else {}
    
    # 提取关键指标
    metrics = {
        # 盈利能力
        "profitability": {
            "gross_margin": round(current_ratios.get('grossProfitMargin', 0) * 100, 2),
            "operating_margin": round(current_ratios.get('operatingProfitMargin', 0) * 100, 2),
            "net_margin": round(current_ratios.get('netProfitMargin', 0) * 100, 2),
            "roe": round(current.get('returnOnEquity', 0) * 100, 2),
            "roa": round(current.get('returnOnAssets', 0) * 100, 2),
            "roic": round(current.get('returnOnInvestedCapital', 0) * 100, 2),
        },
        # 财务健康
        "financial_health": {
            "current_ratio": round(current.get('currentRatio', 0), 2),
            "debt_to_equity": round(current_ratios.get('debtToEquityRatio', 0), 2),
            "debt_to_assets": round(current_ratios.get('debtToAssetsRatio', 0) * 100, 2),
            "interest_coverage": round(current_ratios.get('interestCoverageRatio', 0), 2),
        },
        # 现金流
        "cash_flow": {
            "fcf_yield": round(current.get('freeCashFlowYield', 0) * 100, 2),
            "operating_cf_ratio": round(current_ratios.get('operatingCashFlowRatio', 0), 2),
            "capex_to_revenue": round(current.get('capexToRevenue', 0) * 100, 2),
        },
        # 估值
        "valuation": {
            "pe_ratio": round(current_ratios.get('priceToEarningsRatio', 0), 2),
            "ps_ratio": round(current_ratios.get('priceToSalesRatio', 0), 2),
            "pb_ratio": round(current_ratios.get('priceToBookRatio', 0), 2),
            "ev_to_ebitda": round(current.get('evToEBITDA', 0), 2),
            "peg_ratio": round(current_ratios.get('priceToEarningsGrowthRatio', 0), 2),
        }
    }
    
    # 财务健康评估
    def assess_financial_health(metrics: dict) -> dict:
        warnings = []
        positives = []
        
        # 毛利率检查
        gm = metrics['profitability']['gross_margin']
        if gm < 20:
            warnings.append(f"毛利率偏低 ({gm}%)，竞争力不足")
        elif gm > 50:
            positives.append(f"毛利率优秀 ({gm}%)，护城河明显")
        
        # ROE 检查
        roe = metrics['profitability']['roe']
        if roe < 10:
            warnings.append(f"ROE 偏低 ({roe}%)，资本效率不高")
        elif roe > 20:
            positives.append(f"ROE 优秀 ({roe}%)，高资本效率")
        
        # 负债检查
        dte = metrics['financial_health']['debt_to_equity']
        if dte > 2:
            warnings.append(f"负债率较高 ({dte})，财务杠杆风险")
        
        # 现金流检查
        fcf = metrics['cash_flow']['fcf_yield']
        if fcf < 0:
            warnings.append("自由现金流为负，关注现金状况")
        elif fcf > 5:
            positives.append(f"自由现金流充裕 (FCF Yield: {fcf}%)")
        
        # 综合评估
        if len(warnings) >= 3:
            overall = "⚠️ 财务风险较高"
            score = 4
        elif len(warnings) >= 2:
            overall = "🟡 财务状况一般"
            score = 6
        elif len(positives) >= 2:
            overall = "✅ 财务状况优秀"
            score = 9
        else:
            overall = "🟢 财务状况良好"
            score = 7
        
        return {
            "overall": overall,
            "score": score,
            "positives": positives,
            "warnings": warnings
        }
    
    assessment = assess_financial_health(metrics)
    
    return {
        "success": True,
        "code": "SOP-004-METRICS",
        "name": "关键财务指标",
        "symbol": symbol,
        "timestamp": datetime.now().isoformat(),
        "fiscal_year": current.get('fiscalYear', 'N/A'),
        "metrics": metrics,
        "assessment": assessment,
        "data_source": "Financial Modeling Prep"
    }


# ============================================================
# 同行业对比 (SOP-004 Step 4)
# ============================================================

def get_peer_comparison(symbol: str) -> dict:
    """
    获取同行业公司估值对比
    
    对应 origin_v8.md SOP-004 Step 4: 估值锚点
    "与同行业公司对比估值"
    
    Args:
        symbol: 股票代码
    
    Returns:
        包含同行业对比的字典
    """
    # 1. 获取目标公司信息和同行列表
    profile = fmp_request("profile", {"symbol": symbol})
    peers = fmp_request("stock-peers", {"symbol": symbol})
    
    if isinstance(profile, dict) and "error" in profile:
        return {
            "success": False,
            "error": profile["error"],
            "symbol": symbol
        }
    
    if not profile or len(profile) == 0:
        return {
            "success": False,
            "error": f"无法获取 {symbol} 的公司信息",
            "symbol": symbol
        }
    
    company_info = profile[0]
    
    # 新 API 格式直接返回同行数组
    peer_list = []
    if peers and isinstance(peers, list):
        peer_list = [p.get('symbol') for p in peers if p.get('symbol') != symbol]
    
    # 限制同行数量
    peer_list = peer_list[:5]  # 最多 5 个同行
    
    # 2. 获取目标公司的估值数据
    target_ratios = fmp_request("ratios", {"symbol": symbol, "limit": 1})
    target_data = target_ratios[0] if target_ratios and len(target_ratios) > 0 else {}
    
    target_metrics = {
        "symbol": symbol,
        "name": company_info.get('companyName', symbol),
        "pe": round(target_data.get('priceToEarningsRatio', 0), 2),
        "ps": round(target_data.get('priceToSalesRatio', 0), 2),
        "pb": round(target_data.get('priceToBookRatio', 0), 2),
        "gross_margin": round(target_data.get('grossProfitMargin', 0) * 100, 2),
    }
    
    # 3. 获取同行公司的估值数据
    peer_metrics = []
    for peer_symbol in peer_list:
        try:
            peer_ratios = fmp_request("ratios", {"symbol": peer_symbol, "limit": 1})
            peer_profile = fmp_request("profile", {"symbol": peer_symbol})
            
            # 检查是否是有效的列表响应
            if peer_ratios and isinstance(peer_ratios, list) and len(peer_ratios) > 0:
                pr = peer_ratios[0]
                name = peer_symbol
                if peer_profile and isinstance(peer_profile, list) and len(peer_profile) > 0:
                    name = peer_profile[0].get('companyName', peer_symbol)
                
                peer_metrics.append({
                    "symbol": peer_symbol,
                    "name": name,
                    "pe": round(pr.get('priceToEarningsRatio', 0), 2),
                    "ps": round(pr.get('priceToSalesRatio', 0), 2),
                    "pb": round(pr.get('priceToBookRatio', 0), 2),
                    "gross_margin": round(pr.get('grossProfitMargin', 0) * 100, 2),
                })
        except Exception:
            # 跳过获取失败的同行
            continue
    
    # 4. 计算行业平均值
    all_companies = [target_metrics] + peer_metrics
    valid_pe = [c['pe'] for c in all_companies if c['pe'] > 0 and c['pe'] < 1000]
    valid_ps = [c['ps'] for c in all_companies if c['ps'] > 0 and c['ps'] < 500]
    
    industry_avg = {
        "pe": round(sum(valid_pe) / len(valid_pe), 2) if valid_pe else 0,
        "ps": round(sum(valid_ps) / len(valid_ps), 2) if valid_ps else 0,
    }
    
    # 5. 对比评估
    def compare_to_peers(target: dict, avg: dict) -> dict:
        pe_diff = ((target['pe'] - avg['pe']) / avg['pe'] * 100) if avg['pe'] > 0 else 0
        ps_diff = ((target['ps'] - avg['ps']) / avg['ps'] * 100) if avg['ps'] > 0 else 0
        
        if pe_diff > 30 or ps_diff > 30:
            assessment = f"估值显著高于同行 (PE: {pe_diff:+.1f}%)"
            level = "premium"
        elif pe_diff > 10 or ps_diff > 10:
            assessment = f"估值略高于同行 (PE: {pe_diff:+.1f}%)"
            level = "above_avg"
        elif pe_diff < -30 or ps_diff < -30:
            assessment = f"估值显著低于同行 (PE: {pe_diff:+.1f}%)"
            level = "discount"
        elif pe_diff < -10 or ps_diff < -10:
            assessment = f"估值略低于同行 (PE: {pe_diff:+.1f}%)"
            level = "below_avg"
        else:
            assessment = "估值与同行相当"
            level = "in_line"
        
        return {
            "level": level,
            "pe_vs_peers_percent": round(pe_diff, 1),
            "ps_vs_peers_percent": round(ps_diff, 1),
            "assessment": assessment
        }
    
    comparison = compare_to_peers(target_metrics, industry_avg)
    
    return {
        "success": True,
        "code": "SOP-004-PEERS",
        "name": "同行业估值对比",
        "symbol": symbol,
        "timestamp": datetime.now().isoformat(),
        "industry": company_info.get('industry', 'N/A'),
        "sector": company_info.get('sector', 'N/A'),
        "target_company": target_metrics,
        "peers": peer_metrics,
        "industry_average": industry_avg,
        "comparison": comparison,
        "data_source": "Financial Modeling Prep"
    }


# ============================================================
# 完整财务分析
# ============================================================

def get_full_analysis(symbol: str) -> dict:
    """
    获取完整的财务分析报告
    
    包含：
    1. 历史估值对比 (5年)
    2. 关键财务指标
    3. 同行业对比
    
    Args:
        symbol: 股票代码
    
    Returns:
        完整的财务分析报告
    """
    valuation = get_historical_valuation(symbol)
    metrics = get_key_metrics(symbol)
    peers = get_peer_comparison(symbol)
    
    # 综合评分
    scores = []
    if valuation.get('success'):
        # 估值分数：分位数越低越好
        pct = valuation.get('overall_assessment', {}).get('weighted_percentile', 50)
        val_score = max(0, 10 - pct / 10)  # 0-100% → 10-0 分
        scores.append(('valuation', val_score))
    
    if metrics.get('success'):
        fin_score = metrics.get('assessment', {}).get('score', 5)
        scores.append(('financial', fin_score))
    
    if peers.get('success'):
        # 同行对比分数
        level = peers.get('comparison', {}).get('level', 'in_line')
        peer_scores = {
            'discount': 9, 'below_avg': 7, 'in_line': 5,
            'above_avg': 4, 'premium': 2
        }
        scores.append(('peers', peer_scores.get(level, 5)))
    
    # 计算总分
    total_score = sum(s[1] for s in scores) / len(scores) if scores else 5
    
    # 投资建议
    if total_score >= 7:
        recommendation = "✅ 值得关注，综合评分较高"
    elif total_score >= 5:
        recommendation = "🟡 中性，需进一步分析"
    else:
        recommendation = "⚠️ 谨慎，估值或财务存在风险"
    
    return {
        "success": True,
        "code": "SOP-004-FULL",
        "name": "完整财务分析",
        "symbol": symbol,
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_score": round(total_score, 1),
            "max_score": 10,
            "recommendation": recommendation,
            "component_scores": dict(scores)
        },
        "valuation_analysis": valuation,
        "financial_metrics": metrics,
        "peer_comparison": peers,
        "data_source": "Financial Modeling Prep"
    }


# ============================================================
# 主函数
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description='财务数据与历史估值分析 (SOP-004)'
    )
    parser.add_argument('symbol', help='股票代码 (如 AAPL, NVDA)')
    parser.add_argument('--valuation', action='store_true',
                        help='仅显示历史估值对比')
    parser.add_argument('--metrics', action='store_true',
                        help='仅显示关键财务指标')
    parser.add_argument('--peers', action='store_true',
                        help='仅显示同行业对比')
    parser.add_argument('--years', type=int, default=5,
                        help='历史对比年数 (默认 5)')
    
    args = parser.parse_args()
    symbol = args.symbol.upper()
    
    # 根据参数选择输出
    if args.valuation:
        result = get_historical_valuation(symbol, args.years)
    elif args.metrics:
        result = get_key_metrics(symbol)
    elif args.peers:
        result = get_peer_comparison(symbol)
    else:
        result = get_full_analysis(symbol)
    
    # 输出 JSON
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
