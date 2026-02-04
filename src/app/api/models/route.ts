// ============================================================
// /api/models - 获取模型配置信息
// ============================================================

import { NextResponse } from 'next/server';
import { loadModelsConfig, getActiveModel } from '@/lib/ai/model-config';

export async function GET() {
  try {
    const config = loadModelsConfig();
    const activeModel = getActiveModel();

    // 返回可用模型列表（隐藏 API keys）
    const models = Object.entries(config.models).map(([name, model]) => ({
      name,
      enabled: model.enabled,
      provider: model.provider,
      model: model.model,
      hasApiKey: !!model.api_key,
      baseUrl: model.base_url ? model.base_url.replace(/\/v1$/, '') : undefined,
    }));

    return NextResponse.json({
      defaultModel: config.default_model,
      activeModel: activeModel ? {
        name: activeModel.name,
        provider: activeModel.config.provider,
        model: activeModel.config.model,
      } : null,
      models,
    });
  } catch (error) {
    console.error('[API /models] Error:', error);
    return NextResponse.json(
      { error: error instanceof Error ? error.message : 'Internal server error' },
      { status: 500 }
    );
  }
}
