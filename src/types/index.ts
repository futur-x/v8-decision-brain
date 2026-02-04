// ============================================================
// V8 Decision Brain - Type Definitions
// ============================================================

// Skill Types
export interface SkillManifest {
  name: string;
  displayName: string;
  description: string;
  version: string;
  systemPrompt: string;
  config: SkillConfig;
  tools: SkillTool[];
  ui?: SkillUI;
}

export interface SkillConfig {
  version: string;
  metadata?: {
    name?: string;
    display_name?: string;
  };
  layer_0_constitution: {
    sys_000_meta_protocol: {
      veto_score_threshold: number;
      min_regret_priority: boolean;
    };
    sys_001_global_anchor: {
      cross_verify_deviation_threshold: number;
      data_lag_warning_minutes: number;
    };
  };
  layer_1_analyst: {
    ma_ap_001_macro_climate: {
      vix_panic_threshold: number;
      spx_ma_periods: number[];
    };
    sop_004_deep_dive: {
      valuation_tightening_factor: number;
      moat_checklist: string[];
    };
    sop_003_red_team: {
      min_fatal_reasons: number;
      attack_vectors: string[];
    };
  };
  layer_2_verdict: {
    sop_005_verdict: {
      kill_switch_conditions: string[];
      scoring_dimensions: {
        logic_completeness: number;
        data_solidity: number;
        odds_asymmetry: number;
        timing_alignment: number;
      };
      min_risk_reward_ratio: number;
      action_thresholds: {
        reject: number;
        watch: number;
        approve: number;
      };
      watch_max_position_percent: number;
    };
  };
  layer_3_tactician: Record<string, unknown>;
  layer_4_trader: Record<string, unknown>;
  macro_events: {
    high_impact_events: string[];
    blackout_hours_before: number;
    observation_hours_after: number;
  };
  api: {
    data_sources: string[];
    timeout: number;
    max_retries: number;
  };
  api_keys: {
    fmp: string;
    brave: string;
    finnhub: string;
  };
  output: {
    language: string;
    price_decimals: number;
    percentage_decimals: number;
    show_module_codes: boolean;
    show_detailed_technicals: boolean;
    show_risk_warnings: boolean;
  };
}

export interface SkillTool {
  name: string;
  script: string;
  description: string;
  parameters?: ToolParameter[];
}

export interface ToolParameter {
  name: string;
  type: string;
  description: string;
  required?: boolean;
}

export interface SkillUI {
  branding?: {
    name: string;
    tagline: string;
  };
  theme?: {
    primary_color: string;
    verdict_colors: {
      PASS: string;
      WATCH: string;
      PROCEED: string;
    };
  };
  output_format?: {
    type: string;
  };
}

// Verdict Types
export type VerdictResult = 'PASS' | 'WATCH' | 'PROCEED';

export interface VerdictCard {
  ticker: string;
  timestamp: string;
  
  macro: {
    marketState: 'bullish' | 'bearish' | 'sideways';
    driver: string;
    vix: number;
    vixStatus: 'normal' | 'panic';
  };
  
  blueTeam: string[];
  redTeam: string[];
  
  verdict: {
    score: number;
    result: VerdictResult;
    dimensions: {
      logicCompleteness: { score: number; max: number; note: string };
      dataSolidity: { score: number; max: number; note: string };
      oddsAsymmetry: { score: number; max: number; note: string };
      timingAlignment: { score: number; max: number; note: string };
    };
  };
  
  tradeParams: {
    action: 'BUY' | 'WATCH' | 'SELL' | 'HOLD';
    entryPrice: string;
    positionSize: string;
    hardStop: string;
    takeProfit?: string[];
  };
  
  risks: string[];
}

// Message Types
export interface Message {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  verdictData?: VerdictCard;
  createdAt: Date;
}

export interface AnalysisSession {
  id: string;
  userId: string;
  ticker: string;
  verdict?: VerdictResult;
  score?: number;
  modelUsed: string;
  messages: Message[];
  createdAt: Date;
  updatedAt: Date;
}

// User Types
export interface UserSubscription {
  id: string;
  userId: string;
  plan: 'trial' | 'starter' | 'pro';
  stripeCustomerId?: string;
  stripeSubscriptionId?: string;
  stdCreditsRemaining: number;
  proCreditsRemaining: number;
  createdAt: Date;
}

export interface UserSettings {
  id: string;
  userId: string;
  preferredModel: 'auto' | 'claude' | 'gemini';
  language: 'zh' | 'en';
  createdAt: Date;
}

// Tool Types
export interface ToolDefinition {
  name: string;
  description: string;
  parameters: {
    type: 'object';
    properties: Record<string, {
      type: string;
      description: string;
      enum?: string[];
    }>;
    required?: string[];
  };
}

export interface ToolCallResult {
  success: boolean;
  data?: unknown;
  error?: string;
}

// API Types
export interface AnalyzeRequest {
  query: string;
  sessionId?: string;
  model?: 'auto' | 'claude' | 'gemini';
}

export interface AnalyzeResponse {
  sessionId: string;
  message: Message;
  verdictCard?: VerdictCard;
  creditsUsed: number;
  creditsRemaining: {
    std: number;
    pro: number;
  };
}

export interface ChatRequest {
  sessionId: string;
  message: string;
}

export interface ChatResponse {
  message: Message;
  creditsUsed: number;
}

// Market Data Types
export interface MarketData {
  ticker: string;
  price: number;
  change: number;
  changePercent: number;
  volume: number;
  high: number;
  low: number;
  open: number;
  previousClose: number;
  timestamp: string;
}

export interface TechnicalIndicators {
  ticker: string;
  rsi: number;
  ma5: number;
  ma10: number;
  ma20: number;
  ma60: number;
  ma200: number;
  bollingerUpper: number;
  bollingerMiddle: number;
  bollingerLower: number;
  macd: {
    macd: number;
    signal: number;
    histogram: number;
  };
}

export interface MacroEvent {
  name: string;
  date: string;
  time: string;
  impact: 'high' | 'medium' | 'low';
  previous?: string;
  forecast?: string;
  actual?: string;
}
