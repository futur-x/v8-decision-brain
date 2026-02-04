// ============================================================
// /api/credits - 查询剩余额度
// ============================================================

import { NextResponse } from 'next/server';

export async function GET() {
  try {
    // Mock 额度数据
    return NextResponse.json({
      plan: 'trial',
      credits: {
        std: {
          remaining: 52,
          total: 60,
        },
        pro: {
          remaining: 8,
          total: 10,
        },
      },
    });
  } catch (error) {
    console.error('[API /credits] Error:', error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Internal server error' },
      { status: 500 }
    );
  }
}
