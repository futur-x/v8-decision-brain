#!/usr/bin/env python3
"""
技术指标计算脚本 (Layer 3: ET-AP-002, ET-AP-005)

计算股票技术分析指标，支持:
- 移动平均线 (MA5, MA10, MA20, MA60) - ET-AP-002
- 相对强弱指数 (RSI) - ET-AP-002
- 布林带 (Bollinger Bands)
- MACD
- 萨拉米止盈信号 (ET-AP-005)

Usage:
    python technical_indicators.py --ticker NVDA
    python technical_indicators.py --ticker AAPL --interval weekly
    python technical_indicators.py --ticker NVDA --salami  # 检查止盈信号
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

# 尝试导入依赖
try:
    import yfinance as yf
except ImportError:
    print(json.dumps({
        "error": True,
        "message": "yfinance 未安装。请运行: pip install yfinance"
    }))
    sys.exit(1)

try:
    import pandas as pd
    import numpy as np
except ImportError:
    print(json.dumps({
        "error": True,
        "message": "pandas 或 numpy 未安装。请运行: pip install pandas numpy"
    }))
    sys.exit(1)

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
        "layer_3_tactician": {
            "et_ap_002_trend_following": {
                "rsi": {
                    "period": 14,
                    "oversold": 30,
                    "overbought": 70,
                    "strong_trend_entry": [50, 55],
                    "normal_entry": [40, 55]
                },
                "moving_averages": {
                    "ma5": 5,
                    "ma10": 10,
                    "ma20": 20,
                    "ma60": 60
                },
                "entry_rules": {
                    "strong_trend": "MA5",
                    "normal": "MA20",
                    "weak": "MA60"
                }
            },
            "et_ap_005_salami_slicing": {
                "first_sell": {
                    "daily_gain_percent": 15,
                    "rsi_threshold": 85,
                    "sell_ratio": 0.333
                },
                "second_sell": {
                    "trigger": "previous_high",
                    "sell_ratio": 0.333
                },
                "full_exit": {
                    "trigger": "MA10_breakdown",
                    "sell_ratio": 1.0
                }
            }
        }
    }


def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """计算 RSI 指标"""
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    
    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    
    return rsi


def calculate_moving_averages(prices: pd.Series, periods: dict) -> dict:
    """计算移动平均线"""
    result = {}
    for name, period in periods.items():
        ma = prices.rolling(window=period).mean()
        result[name.upper()] = {
            "period": period,
            "value": round(ma.iloc[-1], 2) if not pd.isna(ma.iloc[-1]) else None,
            "series": ma
        }
    return result


def calculate_bollinger_bands(prices: pd.Series, period: int = 20, std_dev: int = 2) -> dict:
    """计算布林带"""
    sma = prices.rolling(window=period).mean()
    std = prices.rolling(window=period).std()
    
    upper = sma + (std * std_dev)
    lower = sma - (std * std_dev)
    
    current_price = prices.iloc[-1]
    upper_val = upper.iloc[-1]
    lower_val = lower.iloc[-1]
    middle_val = sma.iloc[-1]
    
    # 计算价格在布林带中的位置 (0-100%)
    if upper_val and lower_val and upper_val != lower_val:
        position = ((current_price - lower_val) / (upper_val - lower_val)) * 100
    else:
        position = 50
    
    return {
        "upper": round(upper_val, 2) if not pd.isna(upper_val) else None,
        "middle": round(middle_val, 2) if not pd.isna(middle_val) else None,
        "lower": round(lower_val, 2) if not pd.isna(lower_val) else None,
        "position_percent": round(position, 2)
    }


def calculate_macd(prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> dict:
    """计算 MACD 指标"""
    exp1 = prices.ewm(span=fast, adjust=False).mean()
    exp2 = prices.ewm(span=slow, adjust=False).mean()
    macd_line = exp1 - exp2
    signal_line = macd_line.ewm(span=signal, adjust=False).mean()
    histogram = macd_line - signal_line
    
    return {
        "macd": round(macd_line.iloc[-1], 4) if not pd.isna(macd_line.iloc[-1]) else None,
        "signal": round(signal_line.iloc[-1], 4) if not pd.isna(signal_line.iloc[-1]) else None,
        "histogram": round(histogram.iloc[-1], 4) if not pd.isna(histogram.iloc[-1]) else None,
        "trend": "bullish" if histogram.iloc[-1] > 0 else "bearish"
    }


def get_rsi_signal(rsi_value: float, config: dict) -> dict:
    """
    根据 RSI 值生成买入信号 (ET-AP-002)
    """
    rsi_config = config.get("layer_3_tactician", {}).get(
        "et_ap_002_trend_following", {}
    ).get("rsi", {})
    
    oversold = rsi_config.get("oversold", 30)
    overbought = rsi_config.get("overbought", 70)
    strong_entry = rsi_config.get("strong_trend_entry", [50, 55])
    normal_entry = rsi_config.get("normal_entry", [40, 55])
    
    if rsi_value <= oversold:
        return {
            "signal": "oversold",
            "signal_cn": "🟢 超卖反弹",
            "action": "考虑买入（弱势市场）",
            "code": "ET-AP-002"
        }
    elif rsi_value >= overbought:
        return {
            "signal": "overbought",
            "signal_cn": "🔴 超买",
            "action": "考虑减仓或卖出",
            "code": "ET-AP-002"
        }
    elif strong_entry[0] <= rsi_value <= strong_entry[1]:
        return {
            "signal": "strong_trend_entry",
            "signal_cn": "🟢 强趋势买入区",
            "action": f"RSI {rsi_value} 在 {strong_entry[0]}-{strong_entry[1]} 区间，配合 MA5 回踩进场",
            "code": "ET-AP-002"
        }
    elif normal_entry[0] <= rsi_value <= normal_entry[1]:
        return {
            "signal": "normal_entry",
            "signal_cn": "🟡 常态买入区",
            "action": f"RSI {rsi_value} 在 {normal_entry[0]}-{normal_entry[1]} 区间，配合 MA20 回踩进场",
            "code": "ET-AP-002"
        }
    else:
        return {
            "signal": "neutral",
            "signal_cn": "🟡 中性",
            "action": "观望",
            "code": "ET-AP-002"
        }


def get_ma_trend(current_price: float, mas: dict) -> dict:
    """
    判断均线趋势 (ET-AP-002)
    """
    ma5 = mas.get("MA5", {}).get("value")
    ma10 = mas.get("MA10", {}).get("value")
    ma20 = mas.get("MA20", {}).get("value")
    ma60 = mas.get("MA60", {}).get("value")
    
    if ma5 and ma20 and ma60:
        if current_price > ma5 > ma20 > ma60:
            return {
                "trend": "strong_bullish",
                "trend_cn": "🟢 多头排列（强势）",
                "entry_point": f"回踩 MA5 (${ma5}) 买入",
                "code": "ET-AP-002"
            }
        elif current_price < ma5 < ma20 < ma60:
            return {
                "trend": "strong_bearish",
                "trend_cn": "🔴 空头排列（弱势）",
                "entry_point": "观望或回踩 MA60 试探",
                "code": "ET-AP-002"
            }
        elif current_price > ma20:
            return {
                "trend": "moderate_bullish",
                "trend_cn": "🟡 价格在生命线上方",
                "entry_point": f"回踩 MA20 (${ma20}) 买入",
                "code": "ET-AP-002"
            }
        else:
            return {
                "trend": "moderate_bearish",
                "trend_cn": "🟡 价格在生命线下方",
                "entry_point": "等待站稳 MA20 再考虑",
                "code": "ET-AP-002"
            }
    
    return {
        "trend": "unknown",
        "trend_cn": "⚪ 数据不足",
        "entry_point": "N/A",
        "code": "ET-AP-002"
    }


def check_salami_signals(
    current_price: float,
    daily_change_percent: float,
    rsi_value: float,
    ma10_value: float,
    previous_high: float,
    config: dict
) -> dict:
    """
    检查萨拉米止盈信号 (ET-AP-005)
    """
    salami_config = config.get("layer_3_tactician", {}).get(
        "et_ap_005_salami_slicing", {}
    )
    
    first_sell = salami_config.get("first_sell", {})
    second_sell = salami_config.get("second_sell", {})
    full_exit = salami_config.get("full_exit", {})
    
    signals = []
    
    # 检查第一次卖出条件
    daily_threshold = first_sell.get("daily_gain_percent", 15)
    rsi_threshold = first_sell.get("rsi_threshold", 85)
    
    if daily_change_percent >= daily_threshold:
        signals.append({
            "trigger": "daily_gain",
            "trigger_cn": f"单日涨幅 {daily_change_percent:.1f}% > {daily_threshold}%",
            "action": f"🟡 卖出 1/3 仓位",
            "code": "ET-AP-005"
        })
    
    if rsi_value >= rsi_threshold:
        signals.append({
            "trigger": "rsi_extreme",
            "trigger_cn": f"RSI {rsi_value:.1f} > {rsi_threshold}",
            "action": f"🟡 卖出 1/3 仓位",
            "code": "ET-AP-005"
        })
    
    # 检查第二次卖出条件（触及前高）
    if previous_high and current_price >= previous_high * 0.98:  # 接近前高 2% 以内
        signals.append({
            "trigger": "previous_high",
            "trigger_cn": f"触及前高阻力位 ${previous_high:.2f}",
            "action": f"🟡 卖出 1/3 仓位",
            "code": "ET-AP-005"
        })
    
    # 检查清仓条件（跌破 MA10）
    if ma10_value and current_price < ma10_value:
        signals.append({
            "trigger": "ma10_breakdown",
            "trigger_cn": f"跌破 MA10 (${ma10_value:.2f})",
            "action": f"🔴 清仓",
            "code": "ET-AP-005"
        })
    
    return {
        "has_signals": len(signals) > 0,
        "signals": signals,
        "summary": signals[0]["action"] if signals else "无止盈信号"
    }


def get_technical_indicators(
    ticker: str,
    interval: str = "daily",
    check_salami: bool = False
) -> dict:
    """
    获取股票技术指标 (ET-AP-002, ET-AP-005)
    """
    config = load_config()
    tech_config = config.get("layer_3_tactician", {}).get(
        "et_ap_002_trend_following", {}
    )
    ma_periods = tech_config.get("moving_averages", {
        "ma5": 5, "ma10": 10, "ma20": 20, "ma60": 60
    })
    
    try:
        stock = yf.Ticker(ticker.upper())
        
        # 根据时间周期选择数据
        if interval == "weekly":
            hist = stock.history(period="2y", interval="1wk")
        elif interval == "monthly":
            hist = stock.history(period="5y", interval="1mo")
        else:  # daily
            hist = stock.history(period="1y", interval="1d")
        
        if hist.empty:
            return {
                "success": False,
                "error": True,
                "message": f"无法获取 {ticker} 的历史数据"
            }
        
        prices = hist['Close']
        current_price = round(prices.iloc[-1], 2)
        previous_close = prices.iloc[-2] if len(prices) > 1 else current_price
        daily_change = current_price - previous_close
        daily_change_percent = (daily_change / previous_close) * 100 if previous_close > 0 else 0
        
        # 计算 RSI
        rsi_period = tech_config.get("rsi", {}).get("period", 14)
        rsi_series = calculate_rsi(prices, rsi_period)
        rsi_value = round(rsi_series.iloc[-1], 2) if not pd.isna(rsi_series.iloc[-1]) else None
        
        # 计算移动平均线
        moving_averages = calculate_moving_averages(prices, ma_periods)
        
        # 简化 MA 输出（去掉 series）
        ma_values = {k: {"period": v["period"], "value": v["value"]} 
                     for k, v in moving_averages.items()}
        
        # 获取 RSI 信号
        rsi_signal = get_rsi_signal(rsi_value, config) if rsi_value else None
        
        # 获取均线趋势
        ma_trend = get_ma_trend(current_price, moving_averages)
        
        # 计算布林带
        bollinger = calculate_bollinger_bands(prices)
        
        # 计算 MACD
        macd = calculate_macd(prices)
        
        # 计算 52 周高点（用于萨拉米止盈）
        fifty_two_week_high = round(prices.tail(252).max(), 2) if len(prices) >= 252 else round(prices.max(), 2)
        
        result = {
            "success": True,
            "ticker": ticker.upper(),
            "timestamp": datetime.now().isoformat(),
            "interval": interval,
            "protocol_version": "V8.0",
            
            "price": {
                "current": current_price,
                "previous_close": round(previous_close, 2),
                "daily_change": round(daily_change, 2),
                "daily_change_percent": round(daily_change_percent, 2),
                "fifty_two_week_high": fifty_two_week_high
            },
            
            "et_ap_002": {
                "code": "ET-AP-002",
                "name": "动量技术买点战法",
                "rsi": {
                    "value": rsi_value,
                    "period": rsi_period,
                    "signal": rsi_signal
                },
                "moving_averages": ma_values,
                "trend": ma_trend,
                "entry_recommendation": ma_trend.get("entry_point", "N/A")
            },
            
            "bollinger_bands": bollinger,
            "macd": macd
        }
        
        # 如果需要检查萨拉米止盈信号
        if check_salami:
            ma10_value = moving_averages.get("MA10", {}).get("value")
            salami_signals = check_salami_signals(
                current_price=current_price,
                daily_change_percent=daily_change_percent,
                rsi_value=rsi_value if rsi_value else 50,
                ma10_value=ma10_value,
                previous_high=fifty_two_week_high,
                config=config
            )
            result["et_ap_005"] = {
                "code": "ET-AP-005",
                "name": "萨拉米止盈法",
                **salami_signals
            }
        
        return result
        
    except Exception as e:
        return {
            "success": False,
            "error": True,
            "ticker": ticker.upper(),
            "message": f"计算技术指标失败: {str(e)}"
        }


def main():
    parser = argparse.ArgumentParser(
        description='计算股票技术分析指标 (Layer 3: ET-AP-002, ET-AP-005)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python technical_indicators.py --ticker NVDA --pretty
  python technical_indicators.py --ticker AAPL --interval weekly
  python technical_indicators.py --ticker NVDA --salami --pretty  # 检查止盈信号

ET-AP-002 买入规则:
  强趋势: 回踩 MA5 买入，RSI 50-55
  常态:   回踩 MA20 买入，RSI 40-55
  弱势:   回踩 MA60 观察，RSI < 30

ET-AP-005 萨拉米止盈法:
  单日涨 > 15% 或 RSI > 85 -> 卖出 1/3
  触及前高阻力位 -> 卖出 1/3
  跌破 MA10 -> 清仓
"""
    )
    parser.add_argument(
        '--ticker', '-t',
        required=True,
        help='股票代码 (如 NVDA, AAPL, TSLA)'
    )
    parser.add_argument(
        '--interval', '-i',
        choices=['daily', 'weekly', 'monthly'],
        default='daily',
        help='时间周期 (默认: daily)'
    )
    parser.add_argument(
        '--salami', '-S',
        action='store_true',
        help='检查 ET-AP-005 萨拉米止盈信号'
    )
    parser.add_argument(
        '--pretty', '-p',
        action='store_true',
        help='格式化 JSON 输出'
    )
    
    args = parser.parse_args()
    
    result = get_technical_indicators(args.ticker, args.interval, args.salami)
    
    if args.pretty:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
