// ============================================================
// Model Configuration - 读取 models.yaml 配置
// ============================================================

import * as fs from 'fs';
import * as path from 'path';
import yaml from 'js-yaml';

export interface ModelConfig {
  enabled: boolean;
  provider: 'openai_compatible' | 'anthropic' | 'google';
  base_url?: string;
  api_key?: string;
  model: string;
  temperature?: number;
  max_tokens?: number;
  extra_headers?: Record<string, string>;
}

export interface ModelsConfig {
  default_model: string;
  models: Record<string, ModelConfig>;
}

let cachedConfig: ModelsConfig | null = null;

export function loadModelsConfig(): ModelsConfig {
  if (cachedConfig) {
    return cachedConfig;
  }

  const configPath = path.join(process.cwd(), 'config', 'models.yaml');
  
  if (!fs.existsSync(configPath)) {
    // 返回默认配置
    return getDefaultConfig();
  }

  try {
    const content = fs.readFileSync(configPath, 'utf-8');
    const config = yaml.load(content) as ModelsConfig;
    
    // 从环境变量补充 API keys
    for (const [name, model] of Object.entries(config.models)) {
      if (!model.api_key) {
        model.api_key = getApiKeyFromEnv(name);
      }
    }
    
    cachedConfig = config;
    return config;
  } catch (error) {
    console.error('[ModelConfig] Failed to load models.yaml:', error);
    return getDefaultConfig();
  }
}

function getApiKeyFromEnv(modelName: string): string {
  const envMap: Record<string, string> = {
    custom: 'CUSTOM_API_KEY',
    openrouter: 'OPENROUTER_API_KEY',
    together: 'TOGETHER_API_KEY',
    groq: 'GROQ_API_KEY',
    deepseek: 'DEEPSEEK_API_KEY',
    local: 'LOCAL_API_KEY',
    claude: 'ANTHROPIC_API_KEY',
    gemini: 'GOOGLE_AI_API_KEY',
  };
  
  const envKey = envMap[modelName] || `${modelName.toUpperCase()}_API_KEY`;
  return process.env[envKey] || '';
}

function getDefaultConfig(): ModelsConfig {
  return {
    default_model: 'custom',
    models: {
      custom: {
        enabled: true,
        provider: 'openai_compatible',
        base_url: process.env.CUSTOM_BASE_URL || 'https://api.openai.com/v1',
        api_key: process.env.CUSTOM_API_KEY || '',
        model: process.env.CUSTOM_MODEL || 'gpt-4o',
        temperature: 0.7,
        max_tokens: 4096,
      },
    },
  };
}

export function getActiveModel(): { name: string; config: ModelConfig } | null {
  const config = loadModelsConfig();
  
  // 优先使用环境变量指定的模型
  const envModel = process.env.AI_MODEL;
  if (envModel && config.models[envModel]?.enabled) {
    return { name: envModel, config: config.models[envModel] };
  }
  
  // 使用默认模型
  const defaultModel = config.models[config.default_model];
  if (defaultModel?.enabled) {
    return { name: config.default_model, config: defaultModel };
  }
  
  // 查找第一个启用的模型
  for (const [name, model] of Object.entries(config.models)) {
    if (model.enabled && model.api_key) {
      return { name, config: model };
    }
  }
  
  return null;
}

export function getModelByName(name: string): ModelConfig | null {
  const config = loadModelsConfig();
  return config.models[name] || null;
}

// 清除缓存（用于热重载）
export function clearConfigCache(): void {
  cachedConfig = null;
}
