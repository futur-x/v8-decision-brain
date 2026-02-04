#!/usr/bin/env python3
"""
宏观经济日历脚本 (Layer 0: SYS-001)

自动生成和检查重大宏观经济事件，包括：
- FOMC 利率决议 (官方日程)
- CPI 通胀数据 (规则计算)
- 非农就业报告 NFP (规则计算: 每月第一个周五)
- GDP/PCE 数据 (规则计算)

数据来源：
- FOMC: 美联储官方公布的年度日程
- CPI/NFP/GDP: 根据历史规律自动计算

Usage:
    python macro_calendar.py                    # 检查未来 48 小时
    python macro_calendar.py --days 7           # 检查未来 7 天
    python macro_calendar.py --generate 2026    # 生成指定年份日历
"""

import argparse
import json
import sys
import calendar
from datetime import datetime, timedelta
from pathlib import Path

# 尝试导入 yaml
try:
    import yaml
except ImportError:
    yaml = None


# ============================================================
# FOMC 官方日程 (需每年更新一次)
# 来源: https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm
# ============================================================
FOMC_SCHEDULE = {
    2025: [
        '2025-01-29', '2025-03-19', '2025-05-07', '2025-06-18',
        '2025-07-30', '2025-09-17', '2025-11-05', '2025-12-17'
    ],
    2026: [
        '2026-01-28', '2026-03-18', '2026-05-06', '2026-06-17',
        '2026-07-29', '2026-09-16', '2026-11-04', '2026-12-16'
    ],
    2027: [
        '2027-01-27', '2027-03-17', '2027-05-05', '2027-06-16',
        '2027-07-28', '2027-09-15', '2027-11-03', '2027-12-15'
    ]
}


def load_config():
    """加载配置文件"""
    config_path = Path(__file__).parent.parent / "config.yaml"
    if config_path.exists() and yaml:
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    return {
        "macro_events": {
            "high_impact_events": ["FOMC", "CPI", "NFP", "GDP", "PCE"],
            "blackout_hours_before": 24,
            "observation_hours_after": 4
        }
    }


def get_nth_weekday(year: int, month: int, weekday: int, n: int):
    """
    获取某月第 n 个周几的日期
    
    Args:
        year: 年份
        month: 月份 (1-12)
        weekday: 周几 (0=周一, 4=周五)
        n: 第几个
    
    Returns:
        datetime.date 或 None
    """
    c = calendar.Calendar(firstweekday=calendar.MONDAY)
    monthcal = c.monthdatescalendar(year, month)
    
    count = 0
    for week in monthcal:
        if week[weekday].month == month:
            count += 1
            if count == n:
                return week[weekday]
    return None


def get_last_weekday(year: int, month: int, weekday: int):
    """获取某月最后一个周几的日期"""
    c = calendar.Calendar(firstweekday=calendar.MONDAY)
    monthcal = c.monthdatescalendar(year, month)
    
    last_date = None
    for week in monthcal:
        if week[weekday].month == month:
            last_date = week[weekday]
    return last_date


def generate_economic_calendar(year: int) -> list:
    """
    生成指定年份的经济日历
    
    规则:
    - FOMC: 使用官方公布的日程
    - NFP: 每月第一个周五 08:30 ET
    - CPI: 每月第二个周三 08:30 ET (约10-14号)
    - GDP: 每季度最后一个月的最后一个周四 (初值)
    - PCE: 每月最后一个周五 08:30 ET
    """
    events = []
    
    # 1. FOMC 会议 (官方日程)
    fomc_dates = FOMC_SCHEDULE.get(year, [])
    for date_str in fomc_dates:
        events.append({
            "date": date_str,
            "time": "14:00 ET",
            "event": "FOMC",
            "description": "FOMC 利率决议",
            "impact": "high",
            "source": "Federal Reserve Official"
        })
    
    # 2. NFP 非农就业 (每月第一个周五)
    for month in range(1, 13):
        nfp_date = get_nth_weekday(year, month, 4, 1)  # 4 = Friday
        if nfp_date:
            prev_month = month - 1 if month > 1 else 12
            events.append({
                "date": nfp_date.strftime('%Y-%m-%d'),
                "time": "08:30 ET",
                "event": "NFP",
                "description": f"{prev_month}月非农就业报告",
                "impact": "high",
                "source": "Rule-based (1st Friday)"
            })
    
    # 3. CPI 消费者物价指数 (每月第二个周三，约10-14号)
    for month in range(1, 13):
        cpi_date = get_nth_weekday(year, month, 2, 2)  # 2 = Wednesday, 第2个
        if cpi_date:
            prev_month = month - 1 if month > 1 else 12
            events.append({
                "date": cpi_date.strftime('%Y-%m-%d'),
                "time": "08:30 ET",
                "event": "CPI",
                "description": f"{prev_month}月 CPI 通胀数据",
                "impact": "high",
                "source": "Rule-based (2nd Wednesday)"
            })
    
    # 4. GDP 初值 (每季度结束后一个月的最后一个周四)
    # Q1 GDP 在 4 月底, Q2 在 7 月底, Q3 在 10 月底, Q4 在次年 1 月底
    gdp_months = [4, 7, 10, 1]  # Q1, Q2, Q3, Q4
    gdp_quarters = ['Q1', 'Q2', 'Q3', 'Q4']
    for i, month in enumerate(gdp_months):
        gdp_year = year if month != 1 else year
        gdp_date = get_last_weekday(gdp_year, month, 3)  # 3 = Thursday
        if gdp_date and gdp_date.year == year:
            events.append({
                "date": gdp_date.strftime('%Y-%m-%d'),
                "time": "08:30 ET",
                "event": "GDP",
                "description": f"{gdp_quarters[i]} GDP 初值",
                "impact": "high",
                "source": "Rule-based (Last Thursday of month)"
            })
    
    # 5. PCE 个人消费支出 (每月最后一个周五)
    for month in range(1, 13):
        pce_date = get_last_weekday(year, month, 4)  # 4 = Friday
        if pce_date:
            prev_month = month - 1 if month > 1 else 12
            events.append({
                "date": pce_date.strftime('%Y-%m-%d'),
                "time": "08:30 ET",
                "event": "PCE",
                "description": f"{prev_month}月 PCE 物价指数",
                "impact": "medium",
                "source": "Rule-based (Last Friday)"
            })
    
    # 按日期排序
    events.sort(key=lambda x: x['date'])
    
    return events


def load_custom_events():
    """加载用户自定义事件 (从 JSON 文件)"""
    custom_path = Path(__file__).parent.parent / "data" / "custom_events.json"
    if custom_path.exists():
        with open(custom_path, 'r', encoding='utf-8') as f:
            return json.load(f).get('events', [])
    return []


def check_macro_calendar(days_ahead: int = 2) -> dict:
    """
    检查未来指定天数内的宏观经济事件 (SYS-001)
    
    Args:
        days_ahead: 检查未来多少天的事件
    
    Returns:
        dict: 包含事件检查结果
    """
    config = load_config()
    macro_config = config.get("macro_events", {})
    blackout_hours = macro_config.get("blackout_hours_before", 24)
    high_impact_events = macro_config.get("high_impact_events", ["FOMC", "CPI", "NFP"])
    
    now = datetime.now()
    end_date = now + timedelta(days=days_ahead)
    
    # 生成当年和明年的日历
    current_year = now.year
    all_events = generate_economic_calendar(current_year)
    if end_date.year > current_year:
        all_events.extend(generate_economic_calendar(current_year + 1))
    
    # 添加自定义事件
    custom_events = load_custom_events()
    all_events.extend(custom_events)
    all_events.sort(key=lambda x: x['date'])
    
    upcoming_events = []
    warnings = []
    
    for event in all_events:
        # 解析事件日期和时间
        event_date_str = event['date']
        event_time_str = event.get('time', '08:30 ET')
        
        try:
            # 尝试解析时间
            time_parts = event_time_str.replace(' ET', '').split(':')
            hour = int(time_parts[0])
            minute = int(time_parts[1]) if len(time_parts) > 1 else 0
            event_datetime = datetime.strptime(event_date_str, "%Y-%m-%d").replace(
                hour=hour, minute=minute
            )
        except:
            event_datetime = datetime.strptime(event_date_str, "%Y-%m-%d")
        
        # 检查事件是否在检查窗口内
        if now <= event_datetime <= end_date:
            hours_until = (event_datetime - now).total_seconds() / 3600
            
            event_info = {
                "date": event['date'],
                "time": event.get('time', 'N/A'),
                "event": event['event'],
                "description": event['description'],
                "impact": event.get('impact', 'medium'),
                "hours_until": round(hours_until, 1),
                "source": event.get('source', 'Unknown')
            }
            upcoming_events.append(event_info)
            
            # 如果是高影响力事件且在禁止交易窗口内
            if event['event'] in high_impact_events and hours_until <= blackout_hours:
                warnings.append(
                    f"⚠️ {event['description']} 将在 {round(hours_until, 1)} 小时后发布，建议暂缓新建仓位"
                )
    
    is_clear = len(warnings) == 0
    
    # 判断宏观天气
    if len(warnings) >= 2:
        market_weather = "⛈️ 事件密集"
        recommendation = "多个重大事件临近，强烈建议观望"
    elif len(warnings) == 1:
        market_weather = "⛅ 事件临近"
        recommendation = "建议观望，等待事件落地"
    else:
        market_weather = "☀️ 晴朗"
        recommendation = "可正常交易"
    
    result = {
        "success": True,
        "code": "SYS-001",
        "name": "宏观经济日历检查",
        "timestamp": now.isoformat(),
        "check_window_days": days_ahead,
        "is_clear": is_clear,
        "market_weather": market_weather,
        "recommendation": recommendation,
        "upcoming_events": upcoming_events,
        "warnings": warnings,
        "data_source": "Auto-generated (FOMC: Official, Others: Rule-based)"
    }
    
    return result


def generate_and_save_calendar(year: int, output_path: str = None):
    """生成并保存指定年份的经济日历"""
    events = generate_economic_calendar(year)
    
    calendar_data = {
        "year": year,
        "generated_at": datetime.now().isoformat(),
        "total_events": len(events),
        "sources": {
            "FOMC": "Federal Reserve Official Schedule",
            "NFP": "Rule-based (1st Friday of month)",
            "CPI": "Rule-based (2nd Wednesday of month)",
            "GDP": "Rule-based (Last Thursday of GDP release month)",
            "PCE": "Rule-based (Last Friday of month)"
        },
        "events": events
    }
    
    if output_path:
        output = Path(output_path)
    else:
        output = Path(__file__).parent.parent / "data" / f"calendar_{year}.json"
    
    output.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output, 'w', encoding='utf-8') as f:
        json.dump(calendar_data, f, ensure_ascii=False, indent=2)
    
    return str(output), calendar_data


def main():
    parser = argparse.ArgumentParser(
        description='宏观经济日历检查 (SYS-001)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python macro_calendar.py --pretty              # 检查未来 48 小时
  python macro_calendar.py --days 7 --pretty     # 检查未来 7 天
  python macro_calendar.py --generate 2026       # 生成 2026 年日历

数据来源:
  FOMC: 美联储官方公布日程 (需每年更新)
  NFP:  每月第一个周五
  CPI:  每月第二个周三
  GDP:  每季度末月最后一个周四
  PCE:  每月最后一个周五
"""
    )
    parser.add_argument(
        '--days', '-d',
        type=int,
        default=2,
        help='检查未来多少天的事件 (默认: 2)'
    )
    parser.add_argument(
        '--generate', '-g',
        type=int,
        metavar='YEAR',
        help='生成指定年份的完整日历'
    )
    parser.add_argument(
        '--pretty', '-p',
        action='store_true',
        help='格式化 JSON 输出'
    )
    
    args = parser.parse_args()
    
    if args.generate:
        output_path, calendar_data = generate_and_save_calendar(args.generate)
        result = {
            "success": True,
            "message": f"已生成 {args.generate} 年经济日历",
            "output_file": output_path,
            "total_events": calendar_data['total_events'],
            "events_preview": calendar_data['events'][:10]
        }
    else:
        result = check_macro_calendar(args.days)
    
    if args.pretty:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
