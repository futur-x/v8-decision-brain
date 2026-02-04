#!/usr/bin/env python3
"""
市场数据获取脚本 (Layer 0: SYS-001, Layer 1: MA-AP-001, Layer 3: CHB-AP-001)

获取实时行情数据，包括：
- 个股行情（价格、成交量、市值）
- VIX 恐慌指数 (MA-AP-001)
- 大盘状态 (SPY/SPX 均线排列)
- 美债收益率 (MA-AP-001)
- BTC 价格 (CHB-AP-001 股币解耦)
- 市场状态 (盘前/盘中/盘后)

Usage:
    python market_data.py --ticker NVDA
    python market_data.py --ticker ^VIX --verbose   # 查询 VIX
    python market_data.py --macro                    # 宏观气候检查
    python market_data.py --treasury                 # 美债收益率
    python market_data.py --crypto                   # BTC 价格 (CHB-AP-001)
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

# 尝试导入 yfinance
try:
    import yfinance as yf
except ImportError:
    print(json.dumps({
        "error": True,
        "message": "yfinance 未安装。请运行: pip install yfinance"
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
    return {
        "layer_1_analyst": {
            "ma_ap_001_macro_climate": {
                "vix_panic_threshold": 30,
                "spx_ma_periods": [20, 50, 200]
            }
        }
    }


def get_market_status():
    """判断当前市场状态 (SYS-001)"""
    now = datetime.now()
    hour = now.hour
    minute = now.minute
    weekday = now.weekday()
    
    # 简化的市场状态判断（假设东部时间）
    if weekday >= 5:  # 周末
        return "closed", "🔴 周末休市"
    elif hour < 4:
        return "closed", "🔴 休市"
    elif hour < 9 or (hour == 9 and minute < 30):
        return "pre_market", "🟡 盘前交易"
    elif hour < 16:
        return "regular", "🟢 盘中交易"
    elif hour < 20:
        return "after_hours", "🟡 盘后交易"
    else:
        return "closed", "🔴 休市"


def format_market_cap(value: int) -> str:
    """格式化市值显示"""
    if not value:
        return "N/A"
    if value >= 1e12:
        return f"${value/1e12:.2f}T"
    elif value >= 1e9:
        return f"${value/1e9:.2f}B"
    elif value >= 1e6:
        return f"${value/1e6:.2f}M"
    else:
        return f"${value:,.0f}"


def get_treasury_yield() -> dict:
    """
    获取美债收益率 (MA-AP-001)
    
    用于判断：业绩牛 (EPS驱动) vs 水牛 (利率下降驱动)
    
    ^TNX = 10年期美债收益率 (CBOE)
    """
    try:
        # 获取 10 年期美债收益率
        tnx = yf.Ticker("^TNX")
        hist = tnx.history(period="3mo", interval="1d")
        
        if hist.empty:
            return {
                "success": False,
                "error": True,
                "message": "无法获取美债收益率数据"
            }
        
        prices = hist['Close']
        current_yield = prices.iloc[-1]
        
        # 计算趋势（对比 1 个月前）
        if len(prices) >= 20:
            yield_1m_ago = prices.iloc[-20]
            change_1m = current_yield - yield_1m_ago
            change_1m_pct = (change_1m / yield_1m_ago) * 100 if yield_1m_ago > 0 else 0
        else:
            yield_1m_ago = None
            change_1m = 0
            change_1m_pct = 0
        
        # 计算 3 个月趋势
        if len(prices) >= 60:
            yield_3m_ago = prices.iloc[-60]
            change_3m = current_yield - yield_3m_ago
        else:
            yield_3m_ago = prices.iloc[0]
            change_3m = current_yield - yield_3m_ago
        
        # 判断趋势
        if change_1m < -0.1:  # 下降超过 10 个基点
            trend = "falling"
            trend_cn = "📉 下降"
            implication = "水牛（利率下降利好股市估值扩张）"
        elif change_1m > 0.1:  # 上升超过 10 个基点
            trend = "rising"
            trend_cn = "📈 上升"
            implication = "利率上行压力，关注估值收缩风险"
        else:
            trend = "stable"
            trend_cn = "➡️ 横盘"
            implication = "利率稳定，关注业绩驱动"
        
        # 判断绝对水平
        if current_yield >= 5.0:
            level = "high"
            level_cn = "🔴 高位 (≥5%)"
            level_warning = "利率处于高位，成长股估值承压"
        elif current_yield >= 4.0:
            level = "elevated"
            level_cn = "🟡 偏高 (4-5%)"
            level_warning = None
        elif current_yield >= 3.0:
            level = "neutral"
            level_cn = "🟢 中性 (3-4%)"
            level_warning = None
        else:
            level = "low"
            level_cn = "🟢 低位 (<3%)"
            level_warning = None
        
        return {
            "success": True,
            "code": "MA-AP-001",
            "ticker": "^TNX",
            "name": "10年期美债收益率",
            "current": round(current_yield, 2),
            "unit": "%",
            "change_1m": round(change_1m, 2) if change_1m else None,
            "change_1m_pct": round(change_1m_pct, 1) if change_1m_pct else None,
            "change_3m": round(change_3m, 2) if change_3m else None,
            "trend": trend,
            "trend_cn": trend_cn,
            "level": level,
            "level_cn": level_cn,
            "implication": implication,
            "warning": level_warning
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": True,
            "message": f"获取美债收益率失败: {str(e)}"
        }


def get_btc_status() -> dict:
    """
    获取 BTC 价格状态 (CHB-AP-001 股币解耦)
    
    用于判断：
    - BTC 横盘/吸血 → 做多有 AI 叙事的矿股 (IREN)
    - BTC 暴跌 (>10%) → 清仓高杠杆微策股 (MSTR)
    """
    config = load_config()
    
    # 从配置获取暴跌阈值
    chb_config = config.get("layer_3_tactician", {}).get(
        "chb_ap_001_decoupling", {}
    )
    crash_threshold = chb_config.get("btc_crash_threshold", -10)
    high_leverage_tickers = chb_config.get("affected_tickers", {}).get(
        "high_leverage", ["MSTR", "COIN"]
    )
    ai_miners = chb_config.get("affected_tickers", {}).get(
        "ai_miners", ["IREN", "CLSK", "RIOT"]
    )
    
    try:
        # 获取 BTC 价格
        btc = yf.Ticker("BTC-USD")
        hist = btc.history(period="7d", interval="1d")
        
        if hist.empty:
            return {
                "success": False,
                "error": True,
                "message": "无法获取 BTC 数据"
            }
        
        prices = hist['Close']
        current_price = prices.iloc[-1]
        
        # 计算 24 小时涨跌幅
        if len(prices) >= 2:
            price_24h_ago = prices.iloc[-2]
            change_24h = current_price - price_24h_ago
            change_24h_pct = (change_24h / price_24h_ago) * 100 if price_24h_ago > 0 else 0
        else:
            price_24h_ago = current_price
            change_24h = 0
            change_24h_pct = 0
        
        # 计算 7 天涨跌幅
        price_7d_ago = prices.iloc[0]
        change_7d = current_price - price_7d_ago
        change_7d_pct = (change_7d / price_7d_ago) * 100 if price_7d_ago > 0 else 0
        
        # 判断状态 (CHB-AP-001)
        if change_24h_pct <= crash_threshold:
            status = "crash"
            status_cn = f"🔴 暴跌 ({change_24h_pct:.1f}%)"
            action = f"CHB-AP-001 触发：清仓 {', '.join(high_leverage_tickers)} 等高杠杆微策股"
            warning = f"⚠️ BTC 24h 跌幅 {abs(change_24h_pct):.1f}% 超过 {abs(crash_threshold)}%，立即执行清仓"
        elif change_24h_pct >= 10:
            status = "surge"
            status_cn = f"🟢 暴涨 (+{change_24h_pct:.1f}%)"
            action = "加密板块情绪亢奋，注意追高风险"
            warning = None
        elif abs(change_24h_pct) <= 2:
            status = "sideways"
            status_cn = "🟡 横盘"
            action = f"CHB-AP-001: BTC 横盘吸血，可关注 {', '.join(ai_miners)} 等 AI 矿股"
            warning = None
        elif change_24h_pct > 0:
            status = "up"
            status_cn = f"🟢 上涨 (+{change_24h_pct:.1f}%)"
            action = "加密板块情绪正面"
            warning = None
        else:
            status = "down"
            status_cn = f"🟡 下跌 ({change_24h_pct:.1f}%)"
            action = "加密板块承压，谨慎操作"
            warning = None
        
        return {
            "success": True,
            "code": "CHB-AP-001",
            "name": "股币解耦状态",
            "ticker": "BTC-USD",
            "price": {
                "current": round(current_price, 2),
                "formatted": f"${current_price:,.0f}"
            },
            "change_24h": {
                "value": round(change_24h, 2),
                "percent": round(change_24h_pct, 2)
            },
            "change_7d": {
                "value": round(change_7d, 2),
                "percent": round(change_7d_pct, 2)
            },
            "status": status,
            "status_cn": status_cn,
            "crash_threshold": crash_threshold,
            "action": action,
            "affected_tickers": {
                "high_leverage": high_leverage_tickers,
                "ai_miners": ai_miners
            },
            "warning": warning
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": True,
            "message": f"获取 BTC 数据失败: {str(e)}"
        }


def get_vix_status(config: dict) -> dict:
    """
    获取 VIX 恐慌指数状态 (MA-AP-001)
    """
    macro_config = config.get("layer_1_analyst", {}).get(
        "ma_ap_001_macro_climate", {}
    )
    panic_threshold = macro_config.get("vix_panic_threshold", 30)
    
    try:
        vix = yf.Ticker("^VIX")
        info = vix.info
        
        current_vix = info.get('regularMarketPrice') or info.get('previousClose', 0)
        
        if current_vix >= panic_threshold:
            status = "panic"
            status_cn = f"🔴 恐慌 (VIX > {panic_threshold})"
            warning = f"⚠️ VIX = {current_vix:.2f}，触发 CHB-AP-002 系统性清仓条件"
        elif current_vix >= 20:
            status = "elevated"
            status_cn = "🟡 警惕"
            warning = None
        else:
            status = "normal"
            status_cn = "🟢 正常"
            warning = None
        
        return {
            "success": True,
            "code": "MA-AP-001",
            "ticker": "^VIX",
            "value": round(current_vix, 2),
            "threshold": panic_threshold,
            "status": status,
            "status_cn": status_cn,
            "warning": warning
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": True,
            "message": f"获取 VIX 数据失败: {str(e)}"
        }


def get_spx_trend(config: dict) -> dict:
    """
    获取标普500均线排列状态 (MA-AP-001)
    
    判断：多头排列 / 空头排列 / 震荡
    """
    macro_config = config.get("layer_1_analyst", {}).get(
        "ma_ap_001_macro_climate", {}
    )
    ma_periods = macro_config.get("spx_ma_periods", [20, 50, 200])
    
    try:
        spy = yf.Ticker("SPY")
        hist = spy.history(period="1y", interval="1d")
        
        if hist.empty:
            return {"success": False, "error": True, "message": "无法获取 SPY 数据"}
        
        prices = hist['Close']
        current_price = prices.iloc[-1]
        
        # 计算均线
        mas = {}
        for period in ma_periods:
            ma = prices.rolling(window=period).mean()
            mas[f"MA{period}"] = round(ma.iloc[-1], 2) if len(ma) > 0 else None
        
        ma20 = mas.get("MA20")
        ma50 = mas.get("MA50")
        ma200 = mas.get("MA200")
        
        # 判断趋势
        if ma20 and ma50 and ma200:
            if current_price > ma20 > ma50 > ma200:
                trend = "bullish"
                trend_cn = "🟢 多头排列（牛市）"
                description = "价格 > MA20 > MA50 > MA200，趋势健康"
            elif current_price < ma20 < ma50 < ma200:
                trend = "bearish"
                trend_cn = "🔴 空头排列（熊市）"
                description = "价格 < MA20 < MA50 < MA200，趋势恶化"
            elif current_price > ma200:
                trend = "mixed_bullish"
                trend_cn = "🟡 震荡偏多"
                description = "价格在 MA200 上方，但均线交织"
            else:
                trend = "mixed_bearish"
                trend_cn = "🟡 震荡偏空"
                description = "价格在 MA200 下方，风险较高"
        else:
            trend = "unknown"
            trend_cn = "⚪ 数据不足"
            description = "无法判断"
        
        return {
            "success": True,
            "code": "MA-AP-001",
            "ticker": "SPY",
            "current_price": round(current_price, 2),
            "moving_averages": mas,
            "trend": trend,
            "trend_cn": trend_cn,
            "description": description
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": True,
            "message": f"获取 SPY 趋势失败: {str(e)}"
        }


def get_macro_climate() -> dict:
    """
    宏观气候综合检查 (MA-AP-001)
    
    包括：VIX 状态 + 大盘趋势 + 美债收益率
    """
    config = load_config()
    
    vix = get_vix_status(config)
    spx = get_spx_trend(config)
    treasury = get_treasury_yield()
    
    # 收集所有警告
    warnings = []
    if vix.get("warning"):
        warnings.append(vix.get("warning"))
    if treasury.get("warning"):
        warnings.append(treasury.get("warning"))
    
    # 判断宏观天气
    if vix.get("status") == "panic":
        weather = "storm"
        weather_cn = "⛈️ 暴雨（极度恐慌）"
        action = "SOP-004 估值标准自动收紧，建议空仓或轻仓"
    elif vix.get("status") == "elevated" or spx.get("trend") in ["bearish", "mixed_bearish"]:
        weather = "cloudy"
        weather_cn = "⛅ 多云（谨慎）"
        action = "降低仓位，等待明确信号"
    elif spx.get("trend") == "bullish" and vix.get("status") == "normal":
        weather = "sunny"
        weather_cn = "☀️ 晴朗（牛市）"
        action = "可正常执行 SOP-004 和 Layer 3 战术"
    else:
        weather = "partly_cloudy"
        weather_cn = "🌤️ 局部多云"
        action = "正常操作，注意风控"
    
    # 判断驱动归因 (使用美债收益率判断业绩牛/水牛)
    if spx.get("trend") == "bullish":
        treasury_trend = treasury.get("trend", "stable")
        if treasury_trend == "falling":
            driver = "水牛（利率下降驱动估值扩张）"
            driver_detail = f"10Y美债 {treasury.get('current', 'N/A')}%，月降 {abs(treasury.get('change_1m', 0))} 个基点"
        elif treasury_trend == "rising":
            driver = "业绩牛（利率上行但股市仍涨，EPS驱动）"
            driver_detail = f"10Y美债 {treasury.get('current', 'N/A')}%，月升 {treasury.get('change_1m', 0)} 个基点"
        else:
            driver = "混合驱动（利率稳定）"
            driver_detail = f"10Y美债 {treasury.get('current', 'N/A')}%，基本持平"
    elif spx.get("trend") in ["bearish", "mixed_bearish"]:
        driver = "防御/观望"
        driver_detail = "大盘趋势不佳，建议谨慎"
    else:
        driver = "震荡市"
        driver_detail = "方向不明，轻仓操作"
    
    return {
        "success": True,
        "code": "MA-AP-001",
        "name": "宏观气候与周期定位",
        "timestamp": datetime.now().isoformat(),
        "weather": weather,
        "weather_cn": weather_cn,
        "driver": driver,
        "driver_detail": driver_detail,
        "action": action,
        "vix": vix,
        "spx": spx,
        "treasury": treasury,
        "warnings": warnings
    }


def get_market_data(ticker: str, verbose: bool = False) -> dict:
    """
    获取股票实时行情数据 (SYS-001)
    """
    config = load_config()
    
    try:
        stock = yf.Ticker(ticker.upper())
        info = stock.info
        
        # 获取实时报价
        current_price = info.get('currentPrice') or info.get('regularMarketPrice', 0)
        previous_close = info.get('previousClose', info.get('regularMarketPreviousClose', 0))
        
        # 计算涨跌幅
        if previous_close and previous_close > 0:
            change = current_price - previous_close
            change_percent = (change / previous_close) * 100
        else:
            change = 0
            change_percent = 0
        
        # 获取市场状态
        market_status, market_status_cn = get_market_status()
        
        result = {
            "success": True,
            "code": "SYS-001",
            "ticker": ticker.upper(),
            "timestamp": datetime.now().isoformat(),
            "market_status": market_status,
            "market_status_cn": market_status_cn,
            "price": {
                "current": round(current_price, 2) if current_price else None,
                "previous_close": round(previous_close, 2) if previous_close else None,
                "change": round(change, 2),
                "change_percent": round(change_percent, 2),
                "day_high": round(info.get('dayHigh', 0), 2) if info.get('dayHigh') else None,
                "day_low": round(info.get('dayLow', 0), 2) if info.get('dayLow') else None,
                "fifty_two_week_high": round(info.get('fiftyTwoWeekHigh', 0), 2) if info.get('fiftyTwoWeekHigh') else None,
                "fifty_two_week_low": round(info.get('fiftyTwoWeekLow', 0), 2) if info.get('fiftyTwoWeekLow') else None
            },
            "volume": {
                "current": info.get('volume', 0),
                "average": info.get('averageVolume', 0),
                "average_10d": info.get('averageVolume10days', 0)
            },
            "market_cap": {
                "value": info.get('marketCap', 0),
                "formatted": format_market_cap(info.get('marketCap', 0))
            },
            "company": {
                "name": info.get('longName', info.get('shortName', ticker)),
                "sector": info.get('sector', 'N/A'),
                "industry": info.get('industry', 'N/A')
            }
        }
        
        if verbose:
            result["valuation"] = {
                "pe_ratio": info.get('trailingPE'),
                "forward_pe": info.get('forwardPE'),
                "ps_ratio": info.get('priceToSalesTrailing12Months'),
                "pb_ratio": info.get('priceToBook'),
                "peg_ratio": info.get('pegRatio'),
                "enterprise_value": info.get('enterpriseValue'),
                "ev_to_ebitda": info.get('enterpriseToEbitda')
            }
            result["fundamentals"] = {
                "eps": info.get('trailingEps'),
                "forward_eps": info.get('forwardEps'),
                "dividend_yield": info.get('dividendYield'),
                "beta": info.get('beta'),
                "shares_outstanding": info.get('sharesOutstanding'),
                "revenue_growth": info.get('revenueGrowth'),
                "profit_margins": info.get('profitMargins')
            }
        
        # 如果查询的是 VIX，添加状态判断
        if ticker.upper() in ['^VIX', 'VIX']:
            vix_status = get_vix_status(config)
            result["vix_status"] = vix_status
        
        return result
        
    except Exception as e:
        return {
            "success": False,
            "error": True,
            "ticker": ticker.upper(),
            "message": f"获取数据失败: {str(e)}"
        }


def main():
    parser = argparse.ArgumentParser(
        description='获取市场数据 (Layer 0: SYS-001, Layer 1: MA-AP-001)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python market_data.py --ticker NVDA --pretty
  python market_data.py --ticker ^VIX --verbose    # 查询 VIX 恐慌指数
  python market_data.py --macro --pretty           # 宏观气候检查

MA-AP-001 宏观气候判断:
  ☀️ 晴朗: VIX < 20 且大盘多头排列
  🌤️ 局部多云: 正常波动
  ⛅ 多云: VIX 偏高或大盘震荡
  ⛈️ 暴雨: VIX > 30，触发系统性风控
"""
    )
    parser.add_argument(
        '--ticker', '-t',
        type=str,
        help='股票代码 (如 NVDA, AAPL, ^VIX)'
    )
    parser.add_argument(
        '--macro', '-m',
        action='store_true',
        help='执行 MA-AP-001 宏观气候检查'
    )
    parser.add_argument(
        '--treasury', '-T',
        action='store_true',
        help='获取 10 年期美债收益率'
    )
    parser.add_argument(
        '--crypto', '-C',
        action='store_true',
        help='获取 BTC 价格状态 (CHB-AP-001 股币解耦)'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='输出详细信息（包括估值和基本面指标）'
    )
    parser.add_argument(
        '--pretty', '-p',
        action='store_true',
        help='格式化 JSON 输出'
    )
    
    args = parser.parse_args()
    
    if args.macro:
        result = get_macro_climate()
    elif args.treasury:
        result = get_treasury_yield()
    elif args.crypto:
        result = get_btc_status()
    elif args.ticker:
        result = get_market_data(args.ticker, args.verbose)
    else:
        parser.print_help()
        sys.exit(1)
    
    if args.pretty:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
