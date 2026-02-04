// ============================================================
// /api/analyze - V8 分析端点
// ============================================================

import { NextRequest, NextResponse } from 'next/server';
import { getAIEngine } from '@/lib/ai';
import { getOrInitRuntime } from '@/lib/runtime/init';
import { generateId, extractTicker } from '@/lib/utils';
import type { AnalyzeRequest, AnalyzeResponse, Message, VerdictCard } from '@/types';

// Mock 裁决数据（开发阶段使用）
function createMockVerdict(ticker: string): VerdictCard {
  const now = new Date();
  const etTime = now.toLocaleString('en-US', {
    timeZone: 'America/New_York',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });

  return {
    ticker,
    timestamp: `${etTime} ET (盘中)`,
    macro: {
      marketState: 'bullish',
      driver: '业绩牛',
      vix: 17.44,
      vixStatus: 'normal',
    },
    blueTeam: [
      'AI 算力需求持续爆发，数据中心收入同比增长 400%+',
      '护城河深厚：CUDA 生态锁定，竞争对手难以追赶',
      'Blackwell 架构即将发布，新一轮升级周期启动',
    ],
    redTeam: [
      '估值已反映乐观预期，Forward PE 35x 处于历史高位',
      '中国市场受限，H20 芯片可能被进一步制裁',
      'AMD MI300 竞争加剧，市场份额可能被蚕食',
    ],
    verdict: {
      score: 6.8,
      result: 'WATCH',
      dimensions: {
        logicCompleteness: { score: 2.0, max: 3, note: '蓝方强但红方攻击有效' },
        dataSolidity: { score: 1.5, max: 2, note: '多源验证' },
        oddsAsymmetry: { score: 1.8, max: 3, note: '盈亏比 2.5:1' },
        timingAlignment: { score: 1.5, max: 2, note: '等待回调' },
      },
    },
    tradeParams: {
      action: 'WATCH',
      entryPrice: '$780 (MA20)',
      positionSize: '$3,000 (K=0.36)',
      hardStop: '$725 (-7%)',
    },
    risks: [
      '中国制裁风险：H20 芯片可能被进一步限制',
      '估值风险：当前估值已包含大量乐观预期',
      '心理提醒 (MP-001)：避免 FOMO 追高，等待回调买点',
    ],
  };
}

export async function POST(request: NextRequest) {
  try {
    const body: AnalyzeRequest = await request.json();
    const { query, sessionId } = body;

    if (!query) {
      return NextResponse.json(
        { error: 'Query is required' },
        { status: 400 }
      );
    }

    // 初始化运行时
    await getOrInitRuntime();

    // 提取股票代码
    const ticker = extractTicker(query);
    const newSessionId = sessionId || generateId();

    // 检查 AI 引擎是否可用
    const aiEngine = getAIEngine();
    const useRealAI = aiEngine.isAvailable();

    let message: Message;
    let verdictCard: VerdictCard | undefined;
    let modelUsed = 'mock';

    if (useRealAI) {
      // 使用真实 AI
      console.log('[API /analyze] Using real AI model');
      const result = await aiEngine.analyze(query, []);
      message = result.message;
      verdictCard = result.verdictCard;
      modelUsed = result.modelUsed || 'unknown';
    } else if (ticker) {
      // 使用 Mock 数据
      console.log('[API /analyze] Using mock data (no AI model configured)');
      verdictCard = createMockVerdict(ticker);
      message = {
        id: generateId(),
        role: 'assistant',
        content: 'verdict_card',
        verdictData: verdictCard,
        createdAt: new Date(),
      };
    } else {
      // 没有 ticker 的通用回复
      message = {
        id: generateId(),
        role: 'assistant',
        content: `我是 V8 投资决策大脑，请输入股票代码来开始分析。\n\n例如：\n- "NVDA 可以买吗？"\n- "分析一下 TSLA"\n- "GLD 现在值得入手吗？"\n\n💡 提示：当前使用 Mock 模式。配置 AI 模型请编辑 config/models.yaml`,
        createdAt: new Date(),
      };
    }

    const response: AnalyzeResponse = {
      sessionId: newSessionId,
      message,
      verdictCard,
      creditsUsed: verdictCard ? 1 : 0,
      creditsRemaining: {
        std: 52,
        pro: 8,
      },
    };

    // 添加模型信息到响应头（调试用）
    const headers = new Headers();
    headers.set('X-Model-Used', modelUsed);

    return NextResponse.json(response, { headers });
  } catch (error) {
    console.error('[API /analyze] Error:', error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Internal server error' },
      { status: 500 }
    );
  }
}
