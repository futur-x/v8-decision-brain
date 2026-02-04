'use client';

import Link from 'next/link';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Icons } from '@/components/ui/icons';

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-gray-50 to-white">
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 bg-white/80 backdrop-blur-md border-b border-gray-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-2">
              <Icons.Shield className="h-6 w-6 text-blue-600" />
              <span className="font-bold text-lg">V8 投资决策大脑</span>
            </div>
            <div className="flex items-center gap-4">
              <Link href="/login" className="text-sm text-gray-600 hover:text-gray-900">
                登录
              </Link>
              <Link href="/app">
                <Button>开始使用</Button>
              </Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="pt-32 pb-20 px-4">
        <div className="max-w-4xl mx-auto text-center">
          <Badge variant="secondary" className="mb-4">
            <Icons.Sparkles className="h-3 w-3" />
            V8.0 Institutional Edition
          </Badge>
          <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold text-gray-900 mb-6">
            华尔街机构级
            <br />
            <span className="text-blue-600">AI 投研框架</span>
          </h1>
          <p className="text-xl text-gray-600 mb-8 max-w-2xl mx-auto">
            红蓝对抗分析 + 量化评分裁决 + 智能风控
            <br />
            告别 FOMO，让每一次决策都有理有据
          </p>
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link href="/app">
              <Button size="lg" className="w-full sm:w-auto">
                免费试用
                <Icons.ChevronRight className="h-4 w-4" />
              </Button>
            </Link>
            <Button variant="outline" size="lg" className="w-full sm:w-auto">
              查看示例
            </Button>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 px-4 bg-gray-50">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-12">
            <h2 className="text-3xl font-bold text-gray-900 mb-4">
              五层决策架构
            </h2>
            <p className="text-gray-600 max-w-2xl mx-auto">
              从宪法层到执行层，像顶级机构一样系统化决策
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            <div className="bg-white rounded-2xl p-6 border border-gray-200">
              <div className="h-12 w-12 rounded-xl bg-red-100 flex items-center justify-center mb-4">
                <span className="text-2xl">⚖️</span>
              </div>
              <h3 className="text-lg font-semibold mb-2">Layer 0: 宪法层</h3>
              <p className="text-gray-600 text-sm">
                一票否决权 + 最小后悔原则，确保本金安全第一
              </p>
            </div>
            
            <div className="bg-white rounded-2xl p-6 border border-gray-200">
              <div className="h-12 w-12 rounded-xl bg-blue-100 flex items-center justify-center mb-4">
                <span className="text-2xl">🔵</span>
              </div>
              <h3 className="text-lg font-semibold mb-2">Layer 1: 蓝队分析</h3>
              <p className="text-gray-600 text-sm">
                机构级深度投研，构建多头逻辑和投资论点
              </p>
            </div>
            
            <div className="bg-white rounded-2xl p-6 border border-gray-200">
              <div className="h-12 w-12 rounded-xl bg-red-100 flex items-center justify-center mb-4">
                <span className="text-2xl">🔴</span>
              </div>
              <h3 className="text-lg font-semibold mb-2">Layer 1: 红队挑战</h3>
              <p className="text-gray-600 text-sm">
                极限压力测试，找出致命缺陷和黑天鹅风险
              </p>
            </div>
            
            <div className="bg-white rounded-2xl p-6 border border-gray-200">
              <div className="h-12 w-12 rounded-xl bg-yellow-100 flex items-center justify-center mb-4">
                <span className="text-2xl">🎯</span>
              </div>
              <h3 className="text-lg font-semibold mb-2">Layer 2: 量化裁决</h3>
              <p className="text-gray-600 text-sm">
                四维评分系统，PASS / WATCH / PROCEED 三档裁决
              </p>
            </div>
            
            <div className="bg-white rounded-2xl p-6 border border-gray-200">
              <div className="h-12 w-12 rounded-xl bg-green-100 flex items-center justify-center mb-4">
                <span className="text-2xl">📈</span>
              </div>
              <h3 className="text-lg font-semibold mb-2">Layer 3: 战术执行</h3>
              <p className="text-gray-600 text-sm">
                技术买点识别、萨拉米止盈、动量跟踪
              </p>
            </div>
            
            <div className="bg-white rounded-2xl p-6 border border-gray-200">
              <div className="h-12 w-12 rounded-xl bg-purple-100 flex items-center justify-center mb-4">
                <span className="text-2xl">🛡️</span>
              </div>
              <h3 className="text-lg font-semibold mb-2">Layer 4: 资金风控</h3>
              <p className="text-gray-600 text-sm">
                动态仓位算法、7% 硬止损、Anti-FOMO 冷却
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-20 px-4">
        <div className="max-w-4xl mx-auto text-center">
          <h2 className="text-3xl font-bold text-gray-900 mb-4">
            准备好升级你的投资决策了吗？
          </h2>
          <p className="text-gray-600 mb-8">
            免费试用 3 次 Pro 分析，无需信用卡
          </p>
          <Link href="/app">
            <Button size="lg">
              立即开始
              <Icons.ChevronRight className="h-4 w-4" />
            </Button>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-4 border-t border-gray-200">
        <div className="max-w-6xl mx-auto text-center text-sm text-gray-500">
          <p>⚠️ 教育工具，不构成投资建议。所有交易决策由你自行承担风险。</p>
          <p className="mt-2">© 2026 V8 投资决策大脑. All rights reserved.</p>
        </div>
      </footer>
    </div>
  );
}
