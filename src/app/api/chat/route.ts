// ============================================================
// /api/chat - 对话追问端点
// ============================================================

import { NextRequest, NextResponse } from 'next/server';
import { generateId } from '@/lib/utils';
import type { ChatRequest, ChatResponse, Message } from '@/types';

// Mock 回复生成器
function generateMockReply(content: string): string {
  if (content.includes('跌破') || content.includes('止损')) {
    return `根据 CP-001 本金安全铁律：

1. **硬止损规则**: 任何持仓浮亏触及 -7%，无条件止损
2. **技术止损**: 跌破 MA60 视为趋势破坏

如果股价跌破关键支撑位：
- 这已接近 MA60 支撑位
- 建议设置止损单
- 跌破后不要抄底，等待企稳信号

需要我计算具体的止损金额吗？`;
  }

  if (content.includes('对比') || content.includes('比较') || content.includes('AMD')) {
    return `让我对比分析 NVDA vs AMD：

| 维度 | NVDA | AMD |
|------|------|-----|
| 估值 | PE 35x (贵) | PE 28x (相对便宜) |
| 护城河 | CUDA 生态锁定 | 正在追赶 |
| 增速 | 400%+ | 80%+ |
| 中国风险 | 高 | 中 |

**结论**: NVDA 护城河更深但估值更高，AMD 风险/回报比可能更好。

需要我为 AMD 生成完整裁决书吗？`;
  }

  if (content.includes('仓位') || content.includes('多少')) {
    return `根据 RM-AP-001 动态仓位算法：

假设你的总资金 $100,000，评分 6.8 分：

**计算过程:**
- K = (6.8 - 5) / 5 = 0.36
- 基础仓位单元 = $5,000
- 建议买入金额 = $5,000 × 0.36 = **$1,800**

**风控约束:**
- 单笔最大亏损 = $100,000 × 2% = $2,000
- 硬止损 -7% → 最大持仓 = $2,000 / 7% = $28,571

✅ $1,800 < $28,571，仓位合规`;
  }

  if (content.includes('卖') || content.includes('止盈')) {
    return `根据 ET-AP-005 萨拉米止盈法：

**卖出纪律（分三层）:**

| 触发条件 | 操作 |
|---------|------|
| 单日涨 > 15% **或** RSI > 85 | 卖出 **1/3** 仓位 |
| 触及前高阻力位 | 卖出 **1/3** 仓位 |
| 跌破 MA10 | **清仓** |

**原则**: 不要贪婪，分批止盈锁定利润。`;
  }

  return `这是一个很好的问题！

根据 V8 投研框架，让我来分析你的问题：

${content}

建议你可以：
1. 提供更多具体信息
2. 询问特定股票代码
3. 查看仓位计算或止损设置

需要我进行更详细的分析吗？`;
}

export async function POST(request: NextRequest) {
  try {
    const body: ChatRequest = await request.json();
    const { sessionId, message: userMessage } = body;

    if (!sessionId || !userMessage) {
      return NextResponse.json(
        { error: 'SessionId and message are required' },
        { status: 400 }
      );
    }

    // 生成回复
    const replyContent = generateMockReply(userMessage);

    const message: Message = {
      id: generateId(),
      role: 'assistant',
      content: replyContent,
      createdAt: new Date(),
    };

    const response: ChatResponse = {
      message,
      creditsUsed: 0,
    };

    return NextResponse.json(response);
  } catch (error) {
    console.error('[API /chat] Error:', error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Internal server error' },
      { status: 500 }
    );
  }
}
