'use client';

import { Icons } from '@/components/ui/icons';

export function EmptyState() {
  return (
    <div className="flex-1 flex items-center justify-center p-8">
      <div className="text-center max-w-md">
        <div className="h-16 w-16 rounded-2xl bg-blue-100 flex items-center justify-center mx-auto mb-4 text-blue-600">
          <Icons.Scale className="h-8 w-8" />
        </div>
        <h2 className="text-xl font-bold mb-2">V8 投资决策大脑</h2>
        <p className="text-gray-500 mb-6">
          输入股票代码或投资问题，AI 将为你执行华尔街机构级投研框架，
          生成红蓝对抗分析和量化裁决。
        </p>
        <div className="grid grid-cols-2 gap-3 text-left">
          <div className="bg-gray-50 rounded-xl p-4">
            <div className="text-sm font-medium mb-1">🔵 蓝队分析</div>
            <div className="text-xs text-gray-500">构建多头逻辑，寻找预期差</div>
          </div>
          <div className="bg-gray-50 rounded-xl p-4">
            <div className="text-sm font-medium mb-1">🔴 红队挑战</div>
            <div className="text-xs text-gray-500">极限压力测试，找出致命缺陷</div>
          </div>
          <div className="bg-gray-50 rounded-xl p-4">
            <div className="text-sm font-medium mb-1">⚖️ 量化裁决</div>
            <div className="text-xs text-gray-500">四维评分，输出行动建议</div>
          </div>
          <div className="bg-gray-50 rounded-xl p-4">
            <div className="text-sm font-medium mb-1">🛡️ 风控计算</div>
            <div className="text-xs text-gray-500">仓位大小、止损价格</div>
          </div>
        </div>
      </div>
    </div>
  );
}
