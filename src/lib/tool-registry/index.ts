// ============================================================
// Tool Registry - 统一管理所有工具
// ============================================================

import type { ToolDefinition, ToolCallResult, SkillTool } from '@/types';
import { Sandbox } from '@/lib/sandbox';

export interface RegisteredTool {
  name: string;
  definition: ToolDefinition;
  handler: (args: Record<string, unknown>) => Promise<ToolCallResult>;
}

export class ToolRegistry {
  private tools: Map<string, RegisteredTool> = new Map();
  private sandbox: Sandbox | null = null;

  setSandbox(sandbox: Sandbox): void {
    this.sandbox = sandbox;
  }

  // 注册 Skill 工具
  registerSkillTools(tools: SkillTool[]): void {
    for (const tool of tools) {
      this.registerSkillTool(tool);
    }
  }

  private registerSkillTool(tool: SkillTool): void {
    const definition = this.createToolDefinition(tool);
    
    this.tools.set(tool.name, {
      name: tool.name,
      definition,
      handler: async (args) => {
        if (!this.sandbox) {
          return { success: false, error: 'Sandbox not initialized' };
        }
        return this.sandbox.runScript(tool.script, args);
      },
    });
  }

  private createToolDefinition(tool: SkillTool): ToolDefinition {
    // 根据工具名称生成参数定义
    const parametersByTool: Record<string, ToolDefinition['parameters']> = {
      market_data: {
        type: 'object',
        properties: {
          ticker: { type: 'string', description: '股票代码，如 NVDA, AAPL' },
          macro: { type: 'boolean', description: '是否获取宏观数据' },
          treasury: { type: 'boolean', description: '是否获取美债收益率' },
          crypto: { type: 'boolean', description: '是否获取加密货币数据' },
        },
        required: ['ticker'],
      },
      technical_indicators: {
        type: 'object',
        properties: {
          ticker: { type: 'string', description: '股票代码' },
          interval: { type: 'string', description: '时间间隔', enum: ['daily', '1h', '15m'] },
        },
        required: ['ticker'],
      },
      macro_calendar: {
        type: 'object',
        properties: {},
      },
      risk_calculator: {
        type: 'object',
        properties: {
          capital: { type: 'number', description: '总资金' },
          entry_price: { type: 'number', description: '入场价格' },
          score: { type: 'number', description: 'SOP-005 评分' },
        },
        required: ['capital', 'entry_price', 'score'],
      },
      financials: {
        type: 'object',
        properties: {
          ticker: { type: 'string', description: '股票代码' },
          metrics: { type: 'boolean', description: '获取财务指标' },
          valuation: { type: 'boolean', description: '获取估值数据' },
          peers: { type: 'boolean', description: '获取同行对比' },
        },
        required: ['ticker'],
      },
      web_search: {
        type: 'object',
        properties: {
          query: { type: 'string', description: '搜索查询' },
        },
        required: ['query'],
      },
    };

    return {
      name: tool.name,
      description: tool.description,
      parameters: parametersByTool[tool.name] || {
        type: 'object',
        properties: {},
      },
    };
  }

  // 注册内置工具
  registerBuiltinTools(): void {
    // 获取当前时间
    this.tools.set('get_current_time', {
      name: 'get_current_time',
      definition: {
        name: 'get_current_time',
        description: '获取当前 ET 时间和市场状态',
        parameters: { type: 'object', properties: {} },
      },
      handler: async () => {
        const now = new Date();
        const etTime = now.toLocaleString('en-US', { timeZone: 'America/New_York' });
        const hours = new Date(etTime).getHours();
        const day = new Date(etTime).getDay();
        
        let marketStatus = 'closed';
        if (day >= 1 && day <= 5) {
          if (hours >= 4 && hours < 9.5) marketStatus = 'pre_market';
          else if (hours >= 9.5 && hours < 16) marketStatus = 'market_hours';
          else if (hours >= 16 && hours < 20) marketStatus = 'after_hours';
        }
        
        return {
          success: true,
          data: {
            et_time: etTime,
            market_status: marketStatus,
            is_trading_day: day >= 1 && day <= 5,
          },
        };
      },
    });
  }

  // 获取所有工具定义供 AI 使用
  getToolsForAI(): ToolDefinition[] {
    return Array.from(this.tools.values()).map(t => t.definition);
  }

  // 调用工具
  async callTool(name: string, args: Record<string, unknown>): Promise<ToolCallResult> {
    const tool = this.tools.get(name);
    if (!tool) {
      return { success: false, error: `Tool not found: ${name}` };
    }

    console.log(`[ToolRegistry] Calling tool: ${name}`, args);
    
    try {
      const result = await tool.handler(args);
      console.log(`[ToolRegistry] Tool result:`, result);
      return result;
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : String(error);
      console.error(`[ToolRegistry] Tool error: ${errorMessage}`);
      return { success: false, error: errorMessage };
    }
  }

  // 获取已注册工具列表
  getRegisteredTools(): string[] {
    return Array.from(this.tools.keys());
  }
}

// 单例
let registryInstance: ToolRegistry | null = null;

export function getToolRegistry(): ToolRegistry {
  if (!registryInstance) {
    registryInstance = new ToolRegistry();
  }
  return registryInstance;
}
