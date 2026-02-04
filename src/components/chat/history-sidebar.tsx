'use client';

import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Icons } from '@/components/ui/icons';
import type { VerdictResult } from '@/types';

interface HistoryItem {
  id: string;
  ticker: string;
  verdict: VerdictResult;
  score: number;
  date: string;
  summary: string;
}

interface HistorySidebarProps {
  history: HistoryItem[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  isOpen: boolean;
  onClose: () => void;
  credits?: { std: number; pro: number };
}

export function HistorySidebar({
  history,
  activeId,
  onSelect,
  onNewChat,
  isOpen,
  onClose,
  credits = { std: 52, pro: 8 },
}: HistorySidebarProps) {
  const verdictColors: Record<VerdictResult, string> = {
    PASS: 'text-red-600',
    WATCH: 'text-yellow-600',
    PROCEED: 'text-green-600',
  };

  return (
    <>
      {/* Overlay for mobile */}
      {isOpen && (
        <div 
          className="fixed inset-0 bg-black/50 z-40 md:hidden" 
          onClick={onClose} 
        />
      )}
      
      <div
        className={cn(
          'fixed md:relative inset-y-0 left-0 z-50 w-72 bg-gray-50 border-r border-gray-200 flex flex-col transition-transform md:translate-x-0',
          isOpen ? 'translate-x-0' : '-translate-x-full'
        )}
      >
        <div className="p-4 border-b border-gray-200">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Icons.Shield className="h-5 w-5 text-blue-600" />
              <span className="font-bold">V8 决策大脑</span>
            </div>
            <button 
              className="md:hidden p-2 hover:bg-gray-200 rounded-lg" 
              onClick={onClose}
            >
              <Icons.X className="h-5 w-5" />
            </button>
          </div>
          <Button className="w-full" onClick={onNewChat}>
            <Icons.Plus className="h-4 w-4" />
            新建分析
          </Button>
        </div>

        <div className="flex-1 overflow-y-auto p-2">
          <div className="text-xs text-gray-500 px-2 py-2">历史记录</div>
          <div className="space-y-1">
            {history.map((item) => (
              <button
                key={item.id}
                onClick={() => onSelect(item.id)}
                className={cn(
                  'w-full text-left rounded-xl p-3 transition-colors',
                  activeId === item.id 
                    ? 'bg-white shadow-sm border border-gray-200' 
                    : 'hover:bg-white'
                )}
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium">${item.ticker}</span>
                  <span className={cn('text-xs font-medium', verdictColors[item.verdict])}>
                    {item.verdict}
                  </span>
                </div>
                <div className="text-xs text-gray-500 mt-1">{item.summary}</div>
                <div className="text-xs text-gray-400 mt-1">{item.date}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="p-4 border-t border-gray-200">
          <div className="flex items-center justify-between text-sm">
            <span className="text-gray-500">额度</span>
            <span className="font-medium">Pro: {credits.pro} | Std: {credits.std}</span>
          </div>
          <Button variant="outline" className="w-full mt-2" size="sm">
            <Icons.CreditCard className="h-4 w-4" />
            升级套餐
          </Button>
        </div>
      </div>
    </>
  );
}
