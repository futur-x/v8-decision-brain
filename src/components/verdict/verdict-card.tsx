'use client';

import { cn } from '@/lib/utils';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import { Icons } from '@/components/ui/icons';
import type { VerdictCard as VerdictCardType } from '@/types';

interface VerdictCardProps {
  data: VerdictCardType;
  className?: string;
}

export function VerdictCard({ data, className }: VerdictCardProps) {
  const verdictColors = {
    PASS: { bg: 'bg-red-50', border: 'border-red-200', badge: 'destructive' as const },
    WATCH: { bg: 'bg-yellow-50', border: 'border-yellow-200', badge: 'warning' as const },
    PROCEED: { bg: 'bg-green-50', border: 'border-green-200', badge: 'success' as const },
  };

  const colors = verdictColors[data.verdict.result] || verdictColors.WATCH;
  const { dimensions } = data.verdict;

  return (
    <div className={cn('rounded-2xl border-2 overflow-hidden', colors.border, colors.bg, className)}>
      {/* Header */}
      <div className="bg-white border-b border-gray-200 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-12 w-12 rounded-xl bg-gray-900 flex items-center justify-center">
              <span className="text-white font-bold text-lg">{data.ticker.slice(0, 2)}</span>
            </div>
            <div>
              <h3 className="text-xl font-bold">${data.ticker}</h3>
              <p className="text-sm text-gray-500">{data.timestamp}</p>
            </div>
          </div>
          <div className="text-right">
            <Badge variant={colors.badge} className="text-base px-4 py-2">
              {data.verdict.result}
            </Badge>
            <div className="mt-1 text-2xl font-bold">{data.verdict.score} / 10</div>
          </div>
        </div>
      </div>

      {/* Macro Weather */}
      <div className="px-6 py-4 border-b border-gray-200 bg-white/50">
        <div className="text-sm font-medium text-gray-500 mb-2">🌦️ 宏观天气</div>
        <div className="flex flex-wrap gap-2">
          <Badge variant="secondary">
            大盘: {data.macro.marketState === 'bullish' ? '多头排列 🟢' : 
                  data.macro.marketState === 'bearish' ? '空头排列 🔴' : '震荡 🟡'}
          </Badge>
          <Badge variant="secondary">驱动: {data.macro.driver}</Badge>
          <Badge variant={data.macro.vixStatus === 'panic' ? 'destructive' : 'secondary'}>
            VIX: {data.macro.vix} ({data.macro.vixStatus === 'panic' ? '⚠️ 恐慌' : '正常'})
          </Badge>
        </div>
      </div>

      {/* Blue vs Red */}
      <div className="grid md:grid-cols-2">
        {/* Blue Team */}
        <div className="px-6 py-4 bg-blue-50/50 border-b md:border-b-0 md:border-r border-gray-200">
          <div className="flex items-center gap-2 mb-3">
            <div className="h-6 w-6 rounded-full bg-blue-500 flex items-center justify-center text-white">
              <Icons.TrendingUp className="h-4 w-4" />
            </div>
            <span className="font-semibold text-blue-700">蓝方论点 (SOP-004)</span>
          </div>
          <ul className="space-y-2">
            {data.blueTeam.map((point, i) => (
              <li key={i} className="flex gap-2 text-sm">
                <span className="text-blue-500 mt-0.5 flex-shrink-0">
                  <Icons.Check className="h-4 w-4" />
                </span>
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>

        {/* Red Team */}
        <div className="px-6 py-4 bg-red-50/50">
          <div className="flex items-center gap-2 mb-3">
            <div className="h-6 w-6 rounded-full bg-red-500 flex items-center justify-center text-white">
              <Icons.TrendingDown className="h-4 w-4" />
            </div>
            <span className="font-semibold text-red-700">红方论点 (SOP-003)</span>
          </div>
          <ul className="space-y-2">
            {data.redTeam.map((point, i) => (
              <li key={i} className="flex gap-2 text-sm">
                <span className="text-red-500 mt-0.5 flex-shrink-0">
                  <Icons.Alert className="h-4 w-4" />
                </span>
                <span>{point}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Score Breakdown */}
      <div className="px-6 py-4 border-t border-gray-200 bg-white/50">
        <div className="text-sm font-medium text-gray-500 mb-3">🎯 量化裁决 (SOP-005)</div>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {Object.entries(dimensions).map(([key, dim]) => (
            <div key={key} className="bg-white rounded-xl p-3 border border-gray-200">
              <div className="text-xs text-gray-500">
                {key === 'logicCompleteness' ? '逻辑完备性' :
                 key === 'dataSolidity' ? '数据扎实度' :
                 key === 'oddsAsymmetry' ? '赔率不对称性' : '时机契合度'}
              </div>
              <div className="text-lg font-bold mt-1">{dim.score}/{dim.max}</div>
              <div className="text-xs text-gray-400 mt-1">{dim.note}</div>
            </div>
          ))}
        </div>
        <div className="mt-3">
          <div className="flex justify-between text-sm mb-1">
            <span>总分</span>
            <span className="font-bold">{data.verdict.score} / 10</span>
          </div>
          <Progress value={data.verdict.score} max={10} />
        </div>
      </div>

      {/* Trade Parameters */}
      <div className="px-6 py-4 border-t border-gray-200 bg-gray-50">
        <div className="text-sm font-medium text-gray-500 mb-3">📉 交易参数 (Layer 3 & 4)</div>
        <div className="grid grid-cols-3 gap-3 text-center">
          <div>
            <div className="text-xs text-gray-500">买入点位</div>
            <div className="font-bold text-green-600">{data.tradeParams.entryPrice}</div>
          </div>
          <div>
            <div className="text-xs text-gray-500">建议仓位</div>
            <div className="font-bold">{data.tradeParams.positionSize}</div>
          </div>
          <div>
            <div className="text-xs text-gray-500">硬止损</div>
            <div className="font-bold text-red-600">{data.tradeParams.hardStop}</div>
          </div>
        </div>
      </div>

      {/* Risks */}
      {data.risks && data.risks.length > 0 && (
        <div className="px-6 py-4 border-t border-gray-200 bg-white">
          <div className="text-sm font-medium text-gray-500 mb-2">⚠️ 风险提示</div>
          <ul className="space-y-1">
            {data.risks.map((risk, i) => (
              <li key={i} className="text-sm text-gray-600 flex gap-2">
                <span className="text-yellow-500">•</span>
                {risk}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Disclaimer */}
      <div className="px-6 py-3 bg-gray-100 text-xs text-gray-500 text-center">
        ⚠️ 教育工具，不构成投资建议。所有交易决策由你自行承担风险。
      </div>
    </div>
  );
}
