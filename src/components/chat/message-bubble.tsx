'use client';

import { cn } from '@/lib/utils';
import { VerdictCard } from '@/components/verdict/verdict-card';
import type { Message } from '@/types';

interface MessageBubbleProps {
  message: Message;
  className?: string;
}

export function MessageBubble({ message, className }: MessageBubbleProps) {
  const isUser = message.role === 'user';

  // 如果是裁决书消息
  if (message.content === 'verdict_card' && message.verdictData) {
    return (
      <div className={cn('max-w-4xl mx-auto', className)}>
        <VerdictCard data={message.verdictData} />
      </div>
    );
  }

  return (
    <div className={cn('flex', isUser ? 'justify-end' : 'justify-start', className)}>
      <div
        className={cn(
          'max-w-2xl rounded-2xl px-4 py-3',
          isUser
            ? 'bg-blue-600 text-white'
            : 'bg-white border border-gray-200 text-gray-900'
        )}
      >
        <div className="text-sm whitespace-pre-wrap">{message.content}</div>
      </div>
    </div>
  );
}
