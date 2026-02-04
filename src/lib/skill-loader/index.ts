// ============================================================
// Skill Loader - 加载 Skill 模块，解析配置
// ============================================================

import * as fs from 'fs';
import * as path from 'path';
import matter from 'gray-matter';
import yaml from 'js-yaml';
import type { SkillManifest, SkillConfig, SkillTool, SkillUI } from '@/types';

export class SkillLoader {
  private skillPath: string;
  private manifest: SkillManifest | null = null;

  constructor(skillPath?: string) {
    this.skillPath = skillPath || process.env.SKILL_PATH || './skills/ai-investor-v8';
  }

  async load(): Promise<SkillManifest> {
    if (this.manifest) {
      return this.manifest;
    }

    const absolutePath = path.isAbsolute(this.skillPath)
      ? this.skillPath
      : path.join(process.cwd(), this.skillPath);

    // 1. 读取 SKILL.md → frontmatter + content
    const skillMdPath = path.join(absolutePath, 'SKILL.md');
    const skillMdContent = fs.readFileSync(skillMdPath, 'utf-8');
    const { data: frontmatter, content: systemPrompt } = matter(skillMdContent);

    // 2. 读取 config.yaml → 参数 + 工具声明
    const configPath = path.join(absolutePath, 'config.yaml');
    const configContent = fs.readFileSync(configPath, 'utf-8');
    const config = yaml.load(configContent) as SkillConfig;

    // 3. 读取 ui.yaml → UI 配置 (可选)
    let ui: SkillUI | undefined;
    const uiPath = path.join(absolutePath, 'ui.yaml');
    if (fs.existsSync(uiPath)) {
      const uiContent = fs.readFileSync(uiPath, 'utf-8');
      ui = yaml.load(uiContent) as SkillUI;
    }

    // 4. 扫描 scripts 目录获取工具列表
    const tools = this.scanTools(absolutePath);

    this.manifest = {
      name: frontmatter.name || 'unknown',
      displayName: config.metadata?.display_name || frontmatter.name || 'Unknown Skill',
      description: frontmatter.description || '',
      version: config.version || '1.0',
      systemPrompt: systemPrompt.trim(),
      config,
      tools,
      ui,
    };

    return this.manifest;
  }

  private scanTools(skillPath: string): SkillTool[] {
    const scriptsPath = path.join(skillPath, 'scripts');
    if (!fs.existsSync(scriptsPath)) {
      return [];
    }

    const tools: SkillTool[] = [];
    const files = fs.readdirSync(scriptsPath);

    for (const file of files) {
      if (file.endsWith('.py') && file !== '__init__.py') {
        const scriptName = file.replace('.py', '');
        tools.push({
          name: this.toToolName(scriptName),
          script: `scripts/${file}`,
          description: this.getToolDescription(scriptName),
        });
      }
    }

    return tools;
  }

  private toToolName(scriptName: string): string {
    // 将下划线分隔的文件名转换为工具名称
    return scriptName;
  }

  private getToolDescription(scriptName: string): string {
    const descriptions: Record<string, string> = {
      market_data: '获取实时行情数据、VIX指数、美债收益率、加密货币价格',
      technical_indicators: '获取技术指标：RSI、移动平均线、布林带、MACD',
      macro_calendar: '获取宏观经济事件日历：FOMC、CPI、NFP、GDP',
      risk_calculator: '计算仓位大小、K值、止损价格',
      financials: '获取财务数据：历史估值、财务指标、同行对比',
      web_search: 'AI搜索：机构持仓、内部人交易、新闻',
    };
    return descriptions[scriptName] || `执行 ${scriptName} 脚本`;
  }

  getSystemPrompt(): string {
    if (!this.manifest) {
      throw new Error('Skill not loaded. Call load() first.');
    }
    return this.manifest.systemPrompt;
  }

  getTools(): SkillTool[] {
    if (!this.manifest) {
      throw new Error('Skill not loaded. Call load() first.');
    }
    return this.manifest.tools;
  }

  getConfig(): SkillConfig {
    if (!this.manifest) {
      throw new Error('Skill not loaded. Call load() first.');
    }
    return this.manifest.config;
  }

  getUI(): SkillUI | undefined {
    if (!this.manifest) {
      throw new Error('Skill not loaded. Call load() first.');
    }
    return this.manifest.ui;
  }

  getManifest(): SkillManifest {
    if (!this.manifest) {
      throw new Error('Skill not loaded. Call load() first.');
    }
    return this.manifest;
  }
}

// 单例实例
let skillLoaderInstance: SkillLoader | null = null;

export function getSkillLoader(): SkillLoader {
  if (!skillLoaderInstance) {
    skillLoaderInstance = new SkillLoader();
  }
  return skillLoaderInstance;
}

export async function loadSkill(): Promise<SkillManifest> {
  const loader = getSkillLoader();
  return loader.load();
}
