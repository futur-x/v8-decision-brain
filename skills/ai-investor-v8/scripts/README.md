# 📦 AI Investor V8.0 - 脚本工具库

本目录包含所有数据获取和计算脚本。

**使用前提：** 激活虚拟环境
```bash
cd ai-investor-v8
source venv/bin/activate
```

---

## 工具总览

| 脚本 | 对应模块 | 功能 |
|------|---------|------|
| `market_data.py` | SYS-001, MA-AP-001, CHB-AP-001 | 实时行情、VIX、美债收益率、BTC 价格 |
| `macro_calendar.py` | SYS-001 | 宏观事件日历（FOMC/CPI/NFP/GDP/PCE） |
| `technical_indicators.py` | ET-AP-002, ET-AP-005 | RSI, MA, 布林带, 萨拉米止盈信号 |
| `risk_calculator.py` | RM-AP-001, CP-001 | 仓位计算、K值、止损 |
| `financials.py` | SOP-004 | 历史估值、财务指标、同行对比 |

---

## 1. market_data.py - 市场数据

**数据来源：** yfinance (免费)

### 用法

```bash
# 获取股票实时数据
python scripts/market_data.py --ticker NVDA

# 获取宏观气候（VIX + SPY 趋势 + 美债收益率）
python scripts/market_data.py --macro

# 单独获取美债收益率（判断业绩牛/水牛）
python scripts/market_data.py --treasury

# 获取 BTC 状态（股币解耦 CHB-AP-001）
python scripts/market_data.py --crypto
```

### 输出示例

**美债收益率 (`--treasury`)：**
```json
{
  "treasury_10y": {
    "yield": 4.25,
    "change_1m": -0.15,
    "trend": "falling",
    "implication": "利率下行，成长股估值扩张，可能是水牛行情"
  }
}
```

**BTC 状态 (`--crypto`)：**
```json
{
  "btc": {
    "price": 95000,
    "change_24h_percent": -8.5,
    "change_7d_percent": -12.3,
    "status": "crash",
    "action": "清仓 MSTR 等高杠杆微策股"
  }
}
```

### 逻辑说明

| 功能 | 数据源 | 判断逻辑 |
|-----|-------|---------|
| VIX | `^VIX` | > 30 = 恐慌, < 15 = 贪婪 |
| 美债收益率 | `^TNX` | 上行 = 业绩牛, 下行 = 水牛 |
| BTC | `BTC-USD` | 24h 跌 > 10% = 暴跌, 触发清仓微策股 |

---

## 2. macro_calendar.py - 宏观事件日历

**数据来源：** 规则计算 (无需 API，免费)

### 用法

```bash
# 检查未来 48 小时事件（默认）
python scripts/macro_calendar.py

# 检查未来 14 天事件
python scripts/macro_calendar.py --days 14

# 生成指定年份完整日历
python scripts/macro_calendar.py --generate 2026
```

### 输出示例

```json
{
  "success": true,
  "code": "SYS-001",
  "market_weather": "☀️ 晴朗",
  "recommendation": "可正常交易",
  "upcoming_events": [
    {
      "date": "2026-02-06",
      "time": "08:30 ET",
      "event": "NFP",
      "description": "1月非农就业报告",
      "impact": "high",
      "hours_until": 102.2
    },
    {
      "date": "2026-02-11",
      "time": "08:30 ET",
      "event": "CPI",
      "description": "1月 CPI 通胀数据",
      "impact": "high",
      "hours_until": 222.2
    }
  ]
}
```

### 逻辑说明

| 事件 | 计算规则 | 准确度 |
|-----|---------|-------|
| FOMC | 美联储官方公布日程 | 100% |
| NFP | 每月第一个周五 08:30 ET | 99% |
| CPI | 每月第二个周三 08:30 ET | 90% |
| GDP | 每季度末月最后一个周四 | 90% |
| PCE | 每月最后一个周五 | 90% |

### 市场天气判断

| 条件 | 天气 | 建议 |
|-----|------|-----|
| 48h 内有 FOMC | ⛈️ 风暴 | 等待落地 |
| 48h 内有 CPI/NFP | 🌧️ 阴天 | 轻仓试探 |
| 无重大事件 | ☀️ 晴朗 | 正常交易 |

---

## 3. financials.py - 财务分析

**数据来源：** Financial Modeling Prep API (免费 250 次/天)

### 用法

```bash
# 完整财务分析（估值 + 指标 + 同行）
python scripts/financials.py NVDA

# 仅历史估值对比（5年 PE/PS/PB 分位数）
python scripts/financials.py NVDA --valuation

# 仅关键财务指标（毛利率、ROE、负债等）
python scripts/financials.py NVDA --metrics

# 仅同行业对比
python scripts/financials.py NVDA --peers

# 指定历史年数（默认 5 年）
python scripts/financials.py NVDA --valuation --years 3
```

### 输出示例

**历史估值 (`--valuation`)：**
```json
{
  "pe_ratio": {
    "current": 39.9,
    "avg_5y": 67.79,
    "min_5y": 39.9,
    "max_5y": 109.09,
    "percentile": 0.0,
    "deviation_from_avg_percent": -41.1
  },
  "overall_assessment": {
    "level": "very_low",
    "weighted_percentile": 16.0,
    "assessment": "估值极低，处于历史 16% 分位，机会？",
    "suggested_action": "重点关注，可能是机会"
  }
}
```

**财务指标 (`--metrics`)：**
```json
{
  "metrics": {
    "profitability": {
      "gross_margin": 74.99,
      "operating_margin": 62.42,
      "net_margin": 55.85,
      "roe": 91.87,
      "roa": 65.30,
      "roic": 75.28
    },
    "financial_health": {
      "current_ratio": 4.44,
      "debt_to_equity": 0.13,
      "debt_to_assets": 9.20,
      "interest_coverage": 329.77
    },
    "cash_flow": {
      "fcf_yield": 2.09,
      "operating_cf_ratio": 3.55,
      "capex_to_revenue": 2.48
    },
    "valuation": {
      "pe_ratio": 39.9,
      "ps_ratio": 22.28,
      "pb_ratio": 36.66,
      "ev_to_ebitda": 33.78,
      "peg_ratio": 0.27
    }
  },
  "assessment": {
    "overall": "✅ 财务状况优秀",
    "score": 9,
    "positives": ["毛利率优秀 (74.99%)", "ROE 优秀 (91.87%)"],
    "warnings": []
  }
}
```

**同行对比 (`--peers`)：**
```json
{
  "industry": "Semiconductors",
  "target_company": {"symbol": "NVDA", "pe": 39.9, "ps": 22.28},
  "peers": [
    {"symbol": "AAPL", "pe": 34.09, "ps": 9.18},
    {"symbol": "GOOGL", "pe": 23.29, "ps": 6.66}
  ],
  "industry_average": {"pe": 32.43, "ps": 12.71},
  "comparison": {
    "level": "premium",
    "pe_vs_peers_percent": 23.0,
    "ps_vs_peers_percent": 75.3,
    "assessment": "估值显著高于同行 (PE: +23.0%)"
  }
}
```

### 逻辑说明

**估值分位数计算：**
```
分位数 = (比当前值低的历史数据点数量 / 总数据点) × 100%

例：NVDA 当前 PE 39.9，5 年数据中这是最低值
→ 分位数 = 0/5 × 100% = 0%
→ 评估：估值极低
```

**综合加权评估：**
```
加权分位数 = PE分位数 × 60% + PS分位数 × 40%

0-20%: very_low (估值极低)
20-40%: low (偏低)
40-60%: fair (合理)
60-80%: high (偏高)
80-100%: very_high (极高)
```

**财务健康红旗检测：**
| 指标 | 红旗条件 | 风险 |
|-----|---------|-----|
| 毛利率 | < 20% | 竞争力不足 |
| ROE | < 10% | 资本效率低 |
| 负债权益比 | > 2 | 财务杠杆风险 |
| 自由现金流 | < 0 | 现金状况差 |

---

## 4. technical_indicators.py - 技术指标

**数据来源：** yfinance (免费)

### 用法

```bash
# 获取股票技术指标
python scripts/technical_indicators.py --ticker NVDA --interval daily
```

### 输出内容

- RSI (14)
- MA5, MA10, MA20, MA60, MA120
- 布林带
- 萨拉米止盈信号（ET-AP-005）

---

## 5. risk_calculator.py - 风险计算

**功能：** 根据 SOP-005 评分计算仓位大小

### 用法

```bash
# 计算仓位大小和止损
python scripts/risk_calculator.py --capital 100000 --entry_price 120 --score 7.5
```

### 逻辑说明

**K 值公式 (RM-AP-001)：**
```
K = (SOP-005 得分 - 5) / 5
```

| 得分 | K 值 | 仓位倍数 |
|-----|------|---------|
| 10 分 | 1.0 | 满仓单元 |
| 8 分 | 0.6 | 60% 单元 |
| 7.5 分 | 0.5 | 50% 单元 |
| 6 分 | 0.2 | 20% 单元 |

**止损规则 (CP-001)：**
- 单笔最大亏损 < 总本金 2%
- 硬止损：任何持仓浮亏 -7% 无条件止损

---

---

## 6. web_search.py - AI 搜索补充

**数据来源：** Brave Search API (免费 2000 次/月)

### 用法

```bash
# 自定义搜索
python scripts/web_search.py "NVDA latest news"

# 使用预设模板
python scripts/web_search.py NVDA --news       # 最新新闻
python scripts/web_search.py NVDA --earnings   # 最新财报
python scripts/web_search.py NVDA --analyst    # 分析师评级
python scripts/web_search.py NVDA --risk       # 风险排雷
python scripts/web_search.py NVDA --insider    # 内部人交易 (Form 4)
python scripts/web_search.py NVDA --13f        # 机构持仓 (13F)
python scripts/web_search.py PLTR --gov        # G端合同新闻

# 全面搜索（所有模板）
python scripts/web_search.py NVDA --all

# 输出 JSON 格式
python scripts/web_search.py NVDA --news --json
```

### 预设搜索模板

| 参数 | 对应模块 | 搜索内容 |
|-----|---------|---------|
| `--news` | 通用 | 最新新闻动态 |
| `--earnings` | SOP-004 Step 3 | 最新财报和业绩指引 |
| `--analyst` | SOP-004 | 分析师评级和目标价 |
| `--risk` | SOP-003 | 诉讼、监管、欺诈风险 |
| `--insider` | SOP-004 Step 5 | CEO/CFO 内部人交易 |
| `--13f` | SOP-004 Step 5 | 机构持仓变动 |
| `--gov` | ET-AP-003 | 政府/国防部合同 |

### 输出示例

```
🔍 最新新闻 - NVDA
📋 模块: 通用
🔎 搜索词: NVDA stock news today latest
📊 结果数: 10
--------------------------------------------------

1. Nvidia CEO Huang denies he is unhappy with OpenAI
   ⏰ 2 hours ago
   📝 Nvidia plans to make a "huge" investment into OpenAI...
   🔗 https://www.reuters.com/...

2. BofA says the chip reshuffle makes Nvidia a 'compelling' value play
   ⏰ 1 week ago
   📝 The bank is now signaling a "reshuffling" away from...
   🔗 https://finance.yahoo.com/...
```

### 注意事项

- **速率限制**: 请求太频繁可能触发 429 错误，等几秒重试即可
- **新鲜度**: 默认搜索过去一周内容
- **免费额度**: 2000 次/月，足够日常使用

---

## API Key 配置

所有 API Key 存储在 `config.yaml` 的 `api_keys` 部分：

```yaml
api_keys:
  fmp: "your_fmp_api_key"      # Financial Modeling Prep
  brave: "your_brave_api_key"  # Brave Search
  finnhub: "your_finnhub_key"  # Finnhub (可选)
```

或通过环境变量：
```bash
export FMP_API_KEY="your_api_key"
export BRAVE_API_KEY="your_api_key"
```
