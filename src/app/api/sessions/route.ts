// ============================================================
// /api/sessions - 获取历史会话列表
// ============================================================

import { NextResponse } from 'next/server';
import type { AnalysisSession, VerdictResult } from '@/types';

// Mock 历史数据
const mockSessions: Array<{
  id: string;
  ticker: string;
  verdict: VerdictResult;
  score: number;
  date: string;
  summary: string;
}> = [
  { id: '1', ticker: 'NVDA', verdict: 'WATCH', score: 6.8, date: '2026-02-02', summary: '等待回调至 MA20' },
  { id: '2', ticker: 'GLD', verdict: 'PASS', score: 4.5, date: '2026-02-02', summary: 'RSI 95 极度超买' },
  { id: '3', ticker: 'TSLA', verdict: 'PROCEED', score: 7.6, date: '2026-02-01', summary: 'Robotaxi 催化剂临近' },
  { id: '4', ticker: 'AAPL', verdict: 'WATCH', score: 6.2, date: '2026-01-30', summary: 'iPhone 增长放缓' },
  { id: '5', ticker: 'MSTR', verdict: 'PASS', score: 3.8, date: '2026-01-28', summary: 'BTC 暴跌风险高' },
];

export async function GET() {
  try {
    return NextResponse.json({ sessions: mockSessions });
  } catch (error) {
    console.error('[API /sessions] Error:', error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Internal server error' },
      { status: 500 }
    );
  }
}
