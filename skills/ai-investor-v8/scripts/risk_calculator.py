#!/usr/bin/env python3
"""
风险计算脚本 (Layer 4: RM-AP-001, CP-001)

根据 V8.0 投资策略配置计算：
- K 值 (置信度系数)
- 建议仓位大小
- 止损价格
- 风险收益比

公式: K = (SOP-005得分 - 5) / 5
建议买入金额 = 基础仓位单元 × K

Usage:
    python risk_calculator.py --capital 100000 --entry_price 950 --score 8.2
    python risk_calculator.py --capital 50000 --entry_price 180 --score 7.0 --ticker AAPL
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

# 尝试导入 yaml
try:
    import yaml
except ImportError:
    yaml = None


def load_config():
    """加载配置文件"""
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists() and yaml:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    # 返回默认配置
    return {
        "layer_4_trader": {
            "rm_ap_001_position_sizing": {
                "k_formula": {"base_score": 5, "divisor": 5},
                "base_position_unit": 5000
            },
            "cp_001_capital_preservation": {
                "max_loss_per_trade": 0.02,
                "hard_stop_loss": 0.07,
                "max_single_stock": 0.15
            }
        },
        "layer_2_verdict": {
            "sop_005_verdict": {
                "action_thresholds": {
                    "reject": 6.0,
                    "watch": 7.5,
                    "approve": 7.5
                },
                "watch_max_position_percent": 2.0,
                "min_risk_reward_ratio": 3.0
            }
        }
    }


def load_portfolio():
    """加载用户持仓信息"""
    portfolio_path = Path(__file__).parent.parent / "memory" / "portfolio.json"
    if portfolio_path.exists():
        with open(portfolio_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "account": {
            "total_capital": 100000,
            "cash_available": 100000
        },
        "positions": []
    }


def calculate_k_value(score: float, config: dict) -> float:
    """
    计算 K 值 (置信度系数)
    
    公式: K = (score - base_score) / divisor
    
    Args:
        score: SOP-005 评分 (0-10)
        config: 配置字典
    
    Returns:
        float: K 值 (0.0 - 1.0)
    """
    k_formula = config.get("layer_4_trader", {}).get(
        "rm_ap_001_position_sizing", {}
    ).get("k_formula", {"base_score": 5, "divisor": 5})
    
    base_score = k_formula.get("base_score", 5)
    divisor = k_formula.get("divisor", 5)
    
    k = (score - base_score) / divisor
    
    # 限制 K 在 0.0 - 1.0 之间
    return max(0.0, min(1.0, k))


def get_action_recommendation(score: float, config: dict) -> dict:
    """
    根据 SOP-005 评分给出操作建议
    
    < 6.0: 拒绝 (Reject)
    6.0 - 7.4: 观望 (Watch)
    >= 7.5: 批准 (Approve)
    """
    verdict_config = config.get("layer_2_verdict", {}).get("sop_005_verdict", {})
    thresholds = verdict_config.get("action_thresholds", {
        "reject": 6.0, "watch": 7.5, "approve": 7.5
    })
    watch_max = verdict_config.get("watch_max_position_percent", 2.0)
    
    reject_threshold = thresholds.get("reject", 6.0)
    approve_threshold = thresholds.get("approve", 7.5)
    
    if score >= approve_threshold:
        return {
            "action": "approve",
            "action_cn": "✅ 批准执行 (Approve)",
            "verdict_code": "SOP-005",
            "confidence": "high",
            "description": f"评分 {score} ≥ {approve_threshold}，授权 Layer 3 寻找买点，激活 Layer 4 计算重仓",
            "position_limit": None
        }
    elif score >= reject_threshold:
        return {
            "action": "watch",
            "action_cn": "🟡 观望 (Watch)",
            "verdict_code": "SOP-005",
            "confidence": "medium",
            "description": f"评分 {score} 介于 {reject_threshold}-{approve_threshold}，仅允许 <{watch_max}% 观察仓",
            "position_limit": watch_max
        }
    else:
        return {
            "action": "reject",
            "action_cn": "🔴 拒绝 (Reject)",
            "verdict_code": "SOP-005",
            "confidence": "high",
            "description": f"评分 {score} < {reject_threshold}，禁止开仓。SYS-000 一票否决生效。",
            "position_limit": 0
        }


def calculate_position_size(
    total_capital: float,
    entry_price: float,
    score: float,
    config: dict
) -> dict:
    """
    计算建议仓位大小 (RM-AP-001)
    
    公式: 建议买入金额 = 基础仓位单元 × K
    """
    trader_config = config.get("layer_4_trader", {})
    position_config = trader_config.get("rm_ap_001_position_sizing", {})
    cp_config = trader_config.get("cp_001_capital_preservation", {})
    verdict_config = config.get("layer_2_verdict", {}).get("sop_005_verdict", {})
    
    # 计算 K 值
    k_value = calculate_k_value(score, config)
    
    # 获取基础仓位单元
    base_unit = position_config.get("base_position_unit", 5000)
    
    # 获取操作建议
    recommendation = get_action_recommendation(score, config)
    
    # 计算建议买入金额
    if recommendation["action"] == "reject":
        # 拒绝时不允许任何仓位
        suggested_amount = 0
    elif recommendation["action"] == "watch":
        # 观望时限制在观察仓
        watch_max = verdict_config.get("watch_max_position_percent", 2.0) / 100
        max_watch_amount = total_capital * watch_max
        suggested_amount = min(base_unit * k_value, max_watch_amount)
    else:
        # 批准时正常计算
        suggested_amount = base_unit * k_value
    
    # 检查单只股票最大仓位限制 (CP-001)
    max_single_stock = cp_config.get("max_single_stock", 0.15)
    max_position_value = total_capital * max_single_stock
    if suggested_amount > max_position_value:
        suggested_amount = max_position_value
    
    # 计算可购买股数
    shares = int(suggested_amount / entry_price) if entry_price > 0 else 0
    actual_amount = shares * entry_price
    
    # 计算仓位占比
    position_percent = (actual_amount / total_capital) * 100 if total_capital > 0 else 0
    
    return {
        "k_value": round(k_value, 3),
        "base_unit": base_unit,
        "suggested_amount": round(suggested_amount, 2),
        "shares": shares,
        "actual_amount": round(actual_amount, 2),
        "position_percent": round(position_percent, 2)
    }


def calculate_stop_loss(entry_price: float, config: dict) -> dict:
    """
    计算止损价格 (CP-001)
    
    硬止损: -7% 无条件止损
    """
    cp_config = config.get("layer_4_trader", {}).get(
        "cp_001_capital_preservation", {}
    )
    
    hard_stop_percent = cp_config.get("hard_stop_loss", 0.07)
    max_loss_per_trade = cp_config.get("max_loss_per_trade", 0.02)
    
    hard_stop_price = entry_price * (1 - hard_stop_percent)
    
    return {
        "hard_stop_price": round(hard_stop_price, 2),
        "hard_stop_percent": f"-{hard_stop_percent * 100}%",
        "max_loss_per_trade": f"{max_loss_per_trade * 100}%",
        "rule_code": "CP-001",
        "note": "任何持仓浮亏触及此位，无条件止损。优先级高于所有'长线持有'建议。"
    }


def calculate_risk_reward(
    entry_price: float,
    stop_price: float,
    config: dict,
    target_price: float = None
) -> dict:
    """
    计算风险收益比
    
    默认要求盈亏比 > 3:1 (SOP-005 赔率不对称性)
    """
    verdict_config = config.get("layer_2_verdict", {}).get("sop_005_verdict", {})
    min_rr = verdict_config.get("min_risk_reward_ratio", 3.0)
    
    risk = entry_price - stop_price
    
    if target_price is None:
        # 默认目标收益是风险的 min_rr 倍
        target_price = entry_price + (risk * min_rr)
    
    reward = target_price - entry_price
    
    if risk > 0:
        risk_reward_ratio = reward / risk
    else:
        risk_reward_ratio = 0
    
    # 判断是否满足最低盈亏比要求
    meets_requirement = risk_reward_ratio >= min_rr
    
    return {
        "risk": round(risk, 2),
        "reward": round(reward, 2),
        "target_price": round(target_price, 2),
        "risk_reward_ratio": round(risk_reward_ratio, 2),
        "risk_percent": round((risk / entry_price) * 100, 2),
        "reward_percent": round((reward / entry_price) * 100, 2),
        "min_required_ratio": min_rr,
        "meets_requirement": meets_requirement,
        "assessment": f"{'✅ 符合' if meets_requirement else '❌ 不符合'} 盈亏比 > {min_rr}:1 要求"
    }


def calculate_risk(
    capital: float,
    entry_price: float,
    score: float,
    ticker: str = None,
    target_price: float = None
) -> dict:
    """
    综合风险计算 (Layer 4 完整流程)
    
    整合:
    - RM-AP-001: 动态仓位管理
    - CP-001: 本金安全铁律
    - SOP-005: 量化裁决
    """
    config = load_config()
    portfolio = load_portfolio()
    
    # 检查可用资金
    available_cash = portfolio.get("account", {}).get("cash_available", capital)
    effective_capital = min(capital, available_cash)
    
    # 获取操作建议 (SOP-005)
    recommendation = get_action_recommendation(score, config)
    
    # 计算仓位 (RM-AP-001)
    position = calculate_position_size(effective_capital, entry_price, score, config)
    
    # 计算止损 (CP-001)
    stop_loss = calculate_stop_loss(entry_price, config)
    
    # 计算风险收益比
    risk_reward = calculate_risk_reward(
        entry_price,
        stop_loss["hard_stop_price"],
        config,
        target_price
    )
    
    # 计算最大亏损金额
    max_loss = position["actual_amount"] * config.get(
        "layer_4_trader", {}
    ).get("cp_001_capital_preservation", {}).get("hard_stop_loss", 0.07)
    
    result = {
        "success": True,
        "timestamp": datetime.now().isoformat(),
        "protocol_version": "V8.0",
        
        "input": {
            "ticker": ticker.upper() if ticker else "N/A",
            "total_capital": capital,
            "effective_capital": effective_capital,
            "entry_price": entry_price,
            "score": score,
            "target_price": target_price
        },
        
        "verdict": {
            "code": "SOP-005",
            "score": score,
            "action": recommendation["action_cn"],
            "description": recommendation["description"],
            "position_limit": recommendation["position_limit"]
        },
        
        "position_sizing": {
            "code": "RM-AP-001",
            "k_value": position["k_value"],
            "k_formula": f"K = ({score} - 5) / 5 = {position['k_value']}",
            "base_unit": f"${position['base_unit']:,}",
            "recommended_shares": position["shares"],
            "recommended_value": f"${position['actual_amount']:,.2f}",
            "position_percent": f"{position['position_percent']}%"
        },
        
        "stop_loss": {
            "code": "CP-001",
            "hard_stop_price": f"${stop_loss['hard_stop_price']}",
            "hard_stop_percent": stop_loss["hard_stop_percent"],
            "max_loss_if_stopped": f"${max_loss:,.2f}",
            "note": stop_loss["note"]
        },
        
        "risk_reward": {
            "ratio": f"1:{risk_reward['risk_reward_ratio']}",
            "target_price": f"${risk_reward['target_price']}",
            "risk_percent": f"{risk_reward['risk_percent']}%",
            "reward_percent": f"{risk_reward['reward_percent']}%",
            "assessment": risk_reward["assessment"]
        },
        
        "summary": {
            "action": recommendation["action_cn"],
            "buy": f"{position['shares']} 股 @ ${entry_price}",
            "value": f"${position['actual_amount']:,.2f}",
            "stop": f"${stop_loss['hard_stop_price']}",
            "target": f"${risk_reward['target_price']}",
            "rr_ratio": f"1:{risk_reward['risk_reward_ratio']}"
        }
    }
    
    return result


def main():
    parser = argparse.ArgumentParser(
        description='计算投资风险与仓位 (Layer 4: RM-AP-001, CP-001)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python risk_calculator.py --capital 100000 --entry_price 950 --score 8.2
  python risk_calculator.py --capital 50000 --entry_price 180 --score 7.0 --ticker AAPL --pretty

K 值映射表:
  得分 10 -> K = 1.0 (满仓单元)
  得分 8  -> K = 0.6 (60% 单元)
  得分 7.5 -> K = 0.5 (50% 单元)
  得分 6  -> K = 0.2 (20% 单元，观察仓)
"""
    )
    parser.add_argument(
        '--capital', '-c',
        type=float,
        required=True,
        help='总资金 (如 100000)'
    )
    parser.add_argument(
        '--entry_price', '-e',
        type=float,
        required=True,
        help='入场价格 (如 950)'
    )
    parser.add_argument(
        '--score', '-s',
        type=float,
        required=True,
        help='SOP-005 评分 (0-10)'
    )
    parser.add_argument(
        '--ticker', '-t',
        type=str,
        default=None,
        help='股票代码 (可选)'
    )
    parser.add_argument(
        '--target', '-T',
        type=float,
        default=None,
        help='目标价格 (可选，默认基于盈亏比 3:1 计算)'
    )
    parser.add_argument(
        '--pretty', '-p',
        action='store_true',
        help='格式化 JSON 输出'
    )
    
    args = parser.parse_args()
    
    result = calculate_risk(
        args.capital,
        args.entry_price,
        args.score,
        args.ticker,
        args.target
    )
    
    if args.pretty:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
