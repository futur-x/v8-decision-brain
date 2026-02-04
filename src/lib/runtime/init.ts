// ============================================================
// Runtime Initialization - 初始化 Skill Runtime
// ============================================================

import { SkillLoader, getSkillLoader } from '@/lib/skill-loader';
import { Sandbox, getSandbox } from '@/lib/sandbox';
import { ToolRegistry, getToolRegistry } from '@/lib/tool-registry';
import type { SkillManifest } from '@/types';
import * as path from 'path';

export interface RuntimeContext {
  skill: SkillManifest;
  skillLoader: SkillLoader;
  sandbox: Sandbox;
  toolRegistry: ToolRegistry;
}

let runtimeContext: RuntimeContext | null = null;

export async function initRuntime(): Promise<RuntimeContext> {
  if (runtimeContext) {
    return runtimeContext;
  }

  console.log('[Runtime] Initializing Skill Runtime...');

  // 1. 加载 Skill
  const skillLoader = getSkillLoader();
  const skill = await skillLoader.load();
  console.log(`[Runtime] Loaded skill: ${skill.displayName} v${skill.version}`);

  // 2. 初始化沙盒
  const skillPath = path.join(process.cwd(), process.env.SKILL_PATH || './skills/ai-investor-v8');
  const sandbox = getSandbox(skillPath);
  console.log(`[Runtime] Sandbox initialized with path: ${skillPath}`);

  // 3. 初始化工具注册中心
  const toolRegistry = getToolRegistry();
  toolRegistry.setSandbox(sandbox);
  
  // 4. 注册 Skill 工具
  toolRegistry.registerSkillTools(skill.tools);
  console.log(`[Runtime] Registered ${skill.tools.length} skill tools`);

  // 5. 注册内置工具
  toolRegistry.registerBuiltinTools();
  console.log(`[Runtime] Registered builtin tools`);

  // 6. TODO: 连接 MCP Servers (可选，先跳过)
  // const mcpConnector = new MCPConnector();
  // await mcpConnector.connect(skill.config.mcp_dependencies || []);
  // toolRegistry.registerMCPTools(mcpConnector);

  console.log(`[Runtime] Available tools: ${toolRegistry.getRegisteredTools().join(', ')}`);

  runtimeContext = { skill, skillLoader, sandbox, toolRegistry };
  return runtimeContext;
}

export function getRuntime(): RuntimeContext {
  if (!runtimeContext) {
    throw new Error('Runtime not initialized. Call initRuntime() first.');
  }
  return runtimeContext;
}

export async function getOrInitRuntime(): Promise<RuntimeContext> {
  if (runtimeContext) {
    return runtimeContext;
  }
  return initRuntime();
}
