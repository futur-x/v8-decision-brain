// ============================================================
// Sandbox - Python 脚本执行器
// ============================================================
// 在开发环境使用本地 Python，生产环境使用 Modal/E2B

import { exec } from 'child_process';
import { promisify } from 'util';
import * as path from 'path';
import type { ToolCallResult } from '@/types';

const execAsync = promisify(exec);

export interface SandboxConfig {
  skillPath: string;
  timeout?: number;
  pythonPath?: string;
}

export class Sandbox {
  private skillPath: string;
  private timeout: number;
  private pythonPath: string;

  constructor(config: SandboxConfig) {
    this.skillPath = config.skillPath;
    this.timeout = config.timeout || 30000; // 30 秒超时
    
    // 优先使用虚拟环境中的 Python
    const venvPython = path.join(config.skillPath, '.venv', 'bin', 'python');
    const fs = require('fs');
    if (fs.existsSync(venvPython)) {
      this.pythonPath = venvPython;
      console.log(`[Sandbox] Using venv Python: ${venvPython}`);
    } else {
      this.pythonPath = config.pythonPath || 'python3';
      console.log(`[Sandbox] Using system Python: ${this.pythonPath}`);
    }
  }

  async runScript(scriptPath: string, args: Record<string, unknown> = {}): Promise<ToolCallResult> {
    try {
      const fullScriptPath = path.join(this.skillPath, scriptPath);
      
      // 构建命令行参数
      const argsStr = Object.entries(args)
        .map(([key, value]) => {
          if (typeof value === 'boolean') {
            return value ? `--${key}` : '';
          }
          return `--${key} "${String(value)}"`;
        })
        .filter(Boolean)
        .join(' ');

      const command = `${this.pythonPath} "${fullScriptPath}" ${argsStr}`;
      
      console.log(`[Sandbox] Executing: ${command}`);

      const { stdout, stderr } = await execAsync(command, {
        timeout: this.timeout,
        cwd: this.skillPath,
        env: {
          ...process.env,
          PYTHONIOENCODING: 'utf-8',
        },
      });

      if (stderr && !stderr.includes('Warning')) {
        console.warn(`[Sandbox] Stderr: ${stderr}`);
      }

      // 尝试解析 JSON 输出
      try {
        const data = JSON.parse(stdout.trim());
        return { success: true, data };
      } catch {
        // 如果不是 JSON，返回原始文本
        return { success: true, data: stdout.trim() };
      }
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : String(error);
      console.error(`[Sandbox] Error: ${errorMessage}`);
      return { success: false, error: errorMessage };
    }
  }

  // 执行市场数据脚本
  async getMarketData(ticker: string, options: { macro?: boolean; treasury?: boolean; crypto?: boolean } = {}): Promise<ToolCallResult> {
    const args: Record<string, unknown> = { ticker };
    if (options.macro) args.macro = true;
    if (options.treasury) args.treasury = true;
    if (options.crypto) args.crypto = true;
    
    return this.runScript('scripts/market_data.py', args);
  }

  // 执行技术指标脚本
  async getTechnicalIndicators(ticker: string, interval = 'daily'): Promise<ToolCallResult> {
    return this.runScript('scripts/technical_indicators.py', { ticker, interval });
  }

  // 执行宏观日历脚本
  async getMacroCalendar(): Promise<ToolCallResult> {
    return this.runScript('scripts/macro_calendar.py', {});
  }

  // 执行风险计算脚本
  async calculateRisk(params: { capital: number; entry_price: number; score: number }): Promise<ToolCallResult> {
    return this.runScript('scripts/risk_calculator.py', params);
  }

  // 执行财务数据脚本
  async getFinancials(ticker: string, options: { metrics?: boolean; valuation?: boolean; peers?: boolean } = {}): Promise<ToolCallResult> {
    const args: Record<string, unknown> = { ticker };
    if (options.metrics) args.metrics = true;
    if (options.valuation) args.valuation = true;
    if (options.peers) args.peers = true;
    
    return this.runScript('scripts/financials.py', args);
  }

  // 执行 AI 搜索脚本
  async webSearch(query: string): Promise<ToolCallResult> {
    return this.runScript('scripts/web_search.py', { query });
  }
}

// 创建沙盒实例
let sandboxInstance: Sandbox | null = null;

export function getSandbox(skillPath?: string): Sandbox {
  if (!sandboxInstance) {
    const defaultSkillPath = path.join(process.cwd(), process.env.SKILL_PATH || './skills/ai-investor-v8');
    sandboxInstance = new Sandbox({ skillPath: skillPath || defaultSkillPath });
  }
  return sandboxInstance;
}
