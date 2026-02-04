// ============================================================
// AI Engine - 支持 OpenAI 兼容模型 + Claude + Gemini
// ============================================================

import OpenAI from 'openai';
import Anthropic from '@anthropic-ai/sdk';
import { GoogleGenerativeAI } from '@google/generative-ai';
import type { ToolDefinition, VerdictCard, Message } from '@/types';
import { getOrInitRuntime } from '@/lib/runtime/init';
import { generateId, getETTime, getMarketStatus } from '@/lib/utils';
import { getActiveModel, type ModelConfig } from './model-config';

export interface AIEngineConfig {
  modelName?: string;
  temperature?: number;
  maxTokens?: number;
}

export interface AnalysisResult {
  message: Message;
  verdictCard?: VerdictCard;
  toolCalls?: Array<{ name: string; args: Record<string, unknown>; result: unknown }>;
  modelUsed?: string;
}

export class AIEngine {
  private openaiClient: OpenAI | null = null;
  private anthropic: Anthropic | null = null;
  private gemini: GoogleGenerativeAI | null = null;
  private activeModel: { name: string; config: ModelConfig } | null = null;

  constructor(_config: AIEngineConfig = {}) {
    this.activeModel = getActiveModel();
    
    if (!this.activeModel) {
      console.warn('[AIEngine] No active model configured. Will use mock data.');
      return;
    }

    console.log(`[AIEngine] Initializing with model: ${this.activeModel.name} (${this.activeModel.config.provider})`);
    
    const modelConfig = this.activeModel.config;

    switch (modelConfig.provider) {
      case 'openai_compatible':
        if (modelConfig.api_key && modelConfig.base_url) {
          this.openaiClient = new OpenAI({
            apiKey: modelConfig.api_key,
            baseURL: modelConfig.base_url,
            defaultHeaders: modelConfig.extra_headers,
          });
        }
        break;

      case 'anthropic':
        if (modelConfig.api_key) {
          this.anthropic = new Anthropic({
            apiKey: modelConfig.api_key,
          });
        }
        break;

      case 'google':
        if (modelConfig.api_key) {
          this.gemini = new GoogleGenerativeAI(modelConfig.api_key);
        }
        break;
    }
  }

  async analyze(
    userQuery: string,
    conversationHistory: Message[] = []
  ): Promise<AnalysisResult> {
    const runtime = await getOrInitRuntime();
    const tools = runtime.toolRegistry.getToolsForAI();
    const systemPrompt = this.buildSystemPrompt(runtime.skill.systemPrompt);

    if (!this.activeModel) {
      throw new Error('No AI model configured. Please configure a model in config/models.yaml');
    }

    const modelConfig = this.activeModel.config;
    console.log(`[AIEngine] Using model: ${this.activeModel.name} -> ${modelConfig.model}`);

    let result: AnalysisResult;

    switch (modelConfig.provider) {
      case 'openai_compatible':
        result = await this.analyzeWithOpenAI(systemPrompt, userQuery, conversationHistory, tools, runtime, modelConfig);
        break;

      case 'anthropic':
        result = await this.analyzeWithClaude(systemPrompt, userQuery, conversationHistory, tools, runtime, modelConfig);
        break;

      case 'google':
        result = await this.analyzeWithGemini(systemPrompt, userQuery, conversationHistory, modelConfig);
        break;

      default:
        throw new Error(`Unknown provider: ${modelConfig.provider}`);
    }

    result.modelUsed = `${this.activeModel.name}/${modelConfig.model}`;
    return result;
  }

  private buildSystemPrompt(skillPrompt: string): string {
    const etTime = getETTime();
    const marketStatus = getMarketStatus();
    
    const statusText = {
      pre_market: '盘前交易',
      market_hours: '盘中交易',
      after_hours: '盘后交易',
      closed: '休市',
    }[marketStatus];

    return `${skillPrompt}

---

## 当前环境
- **ET 时间**: ${etTime}
- **市场状态**: ${statusText}

## 输出要求
在完成分析后，必须输出 JSON 格式的裁决卡片。格式如下：

\`\`\`json
{
  "verdict_card": {
    "ticker": "NVDA",
    "timestamp": "${etTime} ET (${statusText})",
    "macro": {
      "marketState": "bullish|bearish|sideways",
      "driver": "业绩牛|水牛|熊市反弹",
      "vix": 17.5,
      "vixStatus": "normal|panic"
    },
    "blueTeam": ["论点1", "论点2", "论点3"],
    "redTeam": ["理由1", "理由2", "理由3"],
    "verdict": {
      "score": 6.8,
      "result": "PASS|WATCH|PROCEED",
      "dimensions": {
        "logicCompleteness": { "score": 2.0, "max": 3, "note": "简评" },
        "dataSolidity": { "score": 1.5, "max": 2, "note": "简评" },
        "oddsAsymmetry": { "score": 1.8, "max": 3, "note": "盈亏比 X:1" },
        "timingAlignment": { "score": 1.5, "max": 2, "note": "简评" }
      }
    },
    "tradeParams": {
      "action": "BUY|WATCH|SELL|HOLD",
      "entryPrice": "$780 (MA20)",
      "positionSize": "$3,000 (K=0.36)",
      "hardStop": "$725 (-7%)"
    },
    "risks": ["风险1", "风险2"]
  }
}
\`\`\`
`;
  }

  // ============================================================
  // OpenAI 兼容模型 (支持 Function Calling)
  // ============================================================
  private async analyzeWithOpenAI(
    systemPrompt: string,
    userQuery: string,
    conversationHistory: Message[],
    tools: ToolDefinition[],
    runtime: Awaited<ReturnType<typeof getOrInitRuntime>>,
    modelConfig: ModelConfig
  ): Promise<AnalysisResult> {
    if (!this.openaiClient) {
      throw new Error('OpenAI client not initialized');
    }

    const messages: OpenAI.ChatCompletionMessageParam[] = [
      { role: 'system', content: systemPrompt },
      ...conversationHistory.map(m => ({
        role: m.role as 'user' | 'assistant',
        content: m.content,
      })),
      { role: 'user', content: userQuery },
    ];

    // 转换工具格式为 OpenAI 格式
    const openaiTools: OpenAI.ChatCompletionTool[] = tools.map(t => ({
      type: 'function',
      function: {
        name: t.name,
        description: t.description,
        parameters: t.parameters,
      },
    }));

    const toolCalls: Array<{ name: string; args: Record<string, unknown>; result: unknown }> = [];

    let response = await this.openaiClient.chat.completions.create({
      model: modelConfig.model,
      messages,
      tools: openaiTools.length > 0 ? openaiTools : undefined,
      temperature: modelConfig.temperature || 0.7,
      max_tokens: modelConfig.max_tokens || 4096,
    });

    // 处理工具调用循环
    while (response.choices[0]?.message?.tool_calls && response.choices[0].message.tool_calls.length > 0) {
      const assistantMessage = response.choices[0].message;
      messages.push(assistantMessage);

      const currentToolCalls = assistantMessage.tool_calls;
      if (currentToolCalls) {
        for (const toolCall of currentToolCalls) {
          // 使用类型断言处理 OpenAI SDK 类型
          const tc = toolCall as { id: string; type: string; function: { name: string; arguments: string } };
          const functionName = tc.function.name;
          const functionArgs = JSON.parse(tc.function.arguments);
          
          console.log(`[AIEngine] Tool call: ${functionName}`, functionArgs);
          const result = await runtime.toolRegistry.callTool(functionName, functionArgs);
          
          toolCalls.push({
            name: functionName,
            args: functionArgs,
            result: result.data,
          });

          messages.push({
            role: 'tool',
            tool_call_id: tc.id,
            content: JSON.stringify(result.data || result.error),
          });
        }
      }

      response = await this.openaiClient.chat.completions.create({
        model: modelConfig.model,
        messages,
        tools: openaiTools.length > 0 ? openaiTools : undefined,
        temperature: modelConfig.temperature || 0.7,
        max_tokens: modelConfig.max_tokens || 4096,
      });
    }

    const content = response.choices[0]?.message?.content || '';
    const verdictCard = this.extractVerdictCard(content);

    return {
      message: {
        id: generateId(),
        role: 'assistant',
        content: verdictCard ? 'verdict_card' : content,
        verdictData: verdictCard || undefined,
        createdAt: new Date(),
      },
      verdictCard: verdictCard || undefined,
      toolCalls,
    };
  }

  // ============================================================
  // Anthropic Claude (原生 SDK)
  // ============================================================
  private async analyzeWithClaude(
    systemPrompt: string,
    userQuery: string,
    conversationHistory: Message[],
    tools: ToolDefinition[],
    runtime: Awaited<ReturnType<typeof getOrInitRuntime>>,
    modelConfig: ModelConfig
  ): Promise<AnalysisResult> {
    if (!this.anthropic) {
      throw new Error('Claude not initialized');
    }

    const messages: Anthropic.MessageParam[] = [
      ...conversationHistory.map(m => ({
        role: m.role as 'user' | 'assistant',
        content: m.content,
      })),
      { role: 'user', content: userQuery },
    ];

    const claudeTools: Anthropic.Tool[] = tools.map(t => ({
      name: t.name,
      description: t.description,
      input_schema: t.parameters as Anthropic.Tool.InputSchema,
    }));

    const toolCalls: Array<{ name: string; args: Record<string, unknown>; result: unknown }> = [];

    let response = await this.anthropic.messages.create({
      model: modelConfig.model,
      max_tokens: modelConfig.max_tokens || 4096,
      system: systemPrompt,
      messages,
      tools: claudeTools,
    });

    while (response.stop_reason === 'tool_use') {
      const toolUseBlocks = response.content.filter(
        (block): block is Anthropic.ToolUseBlock => block.type === 'tool_use'
      );

      const toolResults: Anthropic.ToolResultBlockParam[] = [];

      for (const toolUse of toolUseBlocks) {
        console.log(`[AIEngine] Tool call: ${toolUse.name}`, toolUse.input);
        const result = await runtime.toolRegistry.callTool(
          toolUse.name,
          toolUse.input as Record<string, unknown>
        );
        
        toolCalls.push({
          name: toolUse.name,
          args: toolUse.input as Record<string, unknown>,
          result: result.data,
        });

        toolResults.push({
          type: 'tool_result',
          tool_use_id: toolUse.id,
          content: JSON.stringify(result.data || result.error),
        });
      }

      messages.push({ role: 'assistant', content: response.content });
      messages.push({ role: 'user', content: toolResults });

      response = await this.anthropic.messages.create({
        model: modelConfig.model,
        max_tokens: modelConfig.max_tokens || 4096,
        system: systemPrompt,
        messages,
        tools: claudeTools,
      });
    }

    const textContent = response.content.find(
      (block): block is Anthropic.TextBlock => block.type === 'text'
    );

    const content = textContent?.text || '';
    const verdictCard = this.extractVerdictCard(content);

    return {
      message: {
        id: generateId(),
        role: 'assistant',
        content: verdictCard ? 'verdict_card' : content,
        verdictData: verdictCard || undefined,
        createdAt: new Date(),
      },
      verdictCard: verdictCard || undefined,
      toolCalls,
    };
  }

  // ============================================================
  // Google Gemini (原生 SDK)
  // ============================================================
  private async analyzeWithGemini(
    systemPrompt: string,
    userQuery: string,
    conversationHistory: Message[],
    modelConfig: ModelConfig
  ): Promise<AnalysisResult> {
    if (!this.gemini) {
      throw new Error('Gemini not initialized');
    }

    const model = this.gemini.getGenerativeModel({ 
      model: modelConfig.model,
      systemInstruction: systemPrompt,
    });

    const chat = model.startChat({
      history: conversationHistory.map(m => ({
        role: m.role === 'user' ? 'user' : 'model',
        parts: [{ text: m.content }],
      })),
    });

    const result = await chat.sendMessage(userQuery);
    const content = result.response.text();
    const verdictCard = this.extractVerdictCard(content);

    return {
      message: {
        id: generateId(),
        role: 'assistant',
        content: verdictCard ? 'verdict_card' : content,
        verdictData: verdictCard || undefined,
        createdAt: new Date(),
      },
      verdictCard: verdictCard || undefined,
      toolCalls: [],
    };
  }

  private extractVerdictCard(content: string): VerdictCard | null {
    try {
      // 尝试从 markdown 代码块中提取 JSON
      const jsonMatch = content.match(/```json\s*([\s\S]*?)\s*```/);
      if (jsonMatch) {
        const json = JSON.parse(jsonMatch[1]);
        if (json.verdict_card) {
          return json.verdict_card as VerdictCard;
        }
        return json as VerdictCard;
      }

      // 尝试直接解析整个内容
      const json = JSON.parse(content);
      if (json.verdict_card) {
        return json.verdict_card as VerdictCard;
      }
      return json as VerdictCard;
    } catch {
      return null;
    }
  }

  // 检查是否有可用的 AI 模型
  isAvailable(): boolean {
    return this.activeModel !== null && (
      this.openaiClient !== null ||
      this.anthropic !== null ||
      this.gemini !== null
    );
  }

  getActiveModelInfo(): { name: string; model: string; provider: string } | null {
    if (!this.activeModel) return null;
    return {
      name: this.activeModel.name,
      model: this.activeModel.config.model,
      provider: this.activeModel.config.provider,
    };
  }
}

// 单例
let aiEngineInstance: AIEngine | null = null;

export function getAIEngine(config?: AIEngineConfig): AIEngine {
  if (!aiEngineInstance) {
    aiEngineInstance = new AIEngine(config);
  }
  return aiEngineInstance;
}

// 重置引擎（配置更改后使用）
export function resetAIEngine(): void {
  aiEngineInstance = null;
}
