'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Icons } from '@/components/ui/icons';
import { ChatInput } from '@/components/chat/chat-input';
import { MessageBubble } from '@/components/chat/message-bubble';
import { LoadingIndicator } from '@/components/chat/loading-indicator';
import { EmptyState } from '@/components/chat/empty-state';
import { HistorySidebar } from '@/components/chat/history-sidebar';
import type { Message, VerdictResult } from '@/types';

interface HistoryItem {
  id: string;
  ticker: string;
  verdict: VerdictResult;
  score: number;
  date: string;
  summary: string;
}

// Mock 历史数据
const MOCK_HISTORY: HistoryItem[] = [
  { id: '1', ticker: 'NVDA', verdict: 'WATCH', score: 6.8, date: '2026-02-02', summary: '等待回调至 MA20' },
  { id: '2', ticker: 'GLD', verdict: 'PASS', score: 4.5, date: '2026-02-02', summary: 'RSI 95 极度超买' },
  { id: '3', ticker: 'TSLA', verdict: 'PROCEED', score: 7.6, date: '2026-02-01', summary: 'Robotaxi 催化剂临近' },
];

export default function ChatPage() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [credits, setCredits] = useState({ std: 52, pro: 8 });
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  const handleSend = async (content: string) => {
    // 添加用户消息
    const userMessage: Message = {
      id: `m${Date.now()}`,
      role: 'user',
      content,
      createdAt: new Date(),
    };
    setMessages((prev) => [...prev, userMessage]);
    setIsLoading(true);

    try {
      // 判断是新分析还是追问
      const isFirstMessage = messages.length === 0;
      const endpoint = isFirstMessage ? '/api/analyze' : '/api/chat';
      
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(
          isFirstMessage 
            ? { query: content, sessionId: activeSessionId }
            : { sessionId: activeSessionId, message: content }
        ),
      });

      if (!response.ok) {
        throw new Error('API request failed');
      }

      const data = await response.json();
      
      // 添加 AI 回复
      const assistantMessage: Message = {
        id: data.message?.id || `m${Date.now()}`,
        role: 'assistant',
        content: data.message?.content || data.verdictCard ? 'verdict_card' : '抱歉，我无法处理你的请求。',
        verdictData: data.verdictCard || data.message?.verdictData,
        createdAt: new Date(),
      };
      
      setMessages((prev) => [...prev, assistantMessage]);
      
      // 更新会话 ID
      if (data.sessionId) {
        setActiveSessionId(data.sessionId);
      }
      
      // 更新额度
      if (data.creditsRemaining) {
        setCredits(data.creditsRemaining);
      }
    } catch (error) {
      console.error('Error:', error);
      const errorMessage: Message = {
        id: `m${Date.now()}`,
        role: 'assistant',
        content: '抱歉，处理请求时出现错误。请稍后重试。',
        createdAt: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleNewChat = () => {
    setMessages([]);
    setActiveSessionId(null);
    setSidebarOpen(false);
  };

  const handleSelectSession = (id: string) => {
    setActiveSessionId(id);
    // TODO: 从 API 加载会话历史
    setSidebarOpen(false);
  };

  return (
    <div className="h-screen flex bg-gray-100">
      <HistorySidebar
        history={MOCK_HISTORY}
        activeId={activeSessionId}
        onSelect={handleSelectSession}
        onNewChat={handleNewChat}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        credits={credits}
      />

      <div className="flex-1 flex flex-col min-w-0">
        {/* Header */}
        <header className="bg-white border-b border-gray-200 px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <button
              className="p-2 hover:bg-gray-100 rounded-lg md:hidden"
              onClick={() => setSidebarOpen(true)}
            >
              <Icons.Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2">
              <Icons.Shield className="h-5 w-5 text-blue-600 hidden md:block" />
              <span className="font-semibold">V8 投资决策大脑</span>
              <Badge variant="secondary">美股</Badge>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="secondary" className="hidden sm:flex">
              <Icons.Sparkles className="h-3 w-3" />
              Pro 模式
            </Badge>
            <Button variant="ghost" size="sm">
              <Icons.Globe className="h-4 w-4" />
              <span className="hidden sm:inline">EN</span>
            </Button>
          </div>
        </header>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto">
          {messages.length === 0 ? (
            <EmptyState />
          ) : (
            <div className="max-w-4xl mx-auto p-4 space-y-4">
              {messages.map((message) => (
                <MessageBubble key={message.id} message={message} />
              ))}
              {isLoading && <LoadingIndicator />}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input */}
        <ChatInput onSend={handleSend} disabled={isLoading} />
      </div>
    </div>
  );
}
