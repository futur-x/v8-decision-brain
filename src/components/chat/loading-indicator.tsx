'use client';

import { cn } from '@/lib/utils';

interface LoadingIndicatorProps {
  className?: string;
}

export function LoadingIndicator({ className }: LoadingIndicatorProps) {
  return (
    <div className={cn('flex justify-start', className)}>
      <div className="bg-white border border-gray-200 rounded-2xl px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex gap-1">
            <div 
              className="h-2 w-2 bg-blue-600 rounded-full animate-bounce" 
              style={{ animationDelay: '0ms' }} 
            />
            <div 
              className="h-2 w-2 bg-blue-600 rounded-full animate-bounce" 
              style={{ animationDelay: '150ms' }} 
            />
            <div 
              className="h-2 w-2 bg-blue-600 rounded-full animate-bounce" 
              style={{ animationDelay: '300ms' }} 
            />
          </div>
          <span className="text-sm text-gray-500">正在执行 V8 投研框架...</span>
        </div>
      </div>
    </div>
  );
}
