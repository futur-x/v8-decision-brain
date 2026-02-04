// ============================================================
// Supabase Database Types
// ============================================================

export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[];

export interface Database {
  public: {
    Tables: {
      user_subscriptions: {
        Row: {
          id: string;
          user_id: string;
          plan: 'trial' | 'starter' | 'pro';
          stripe_customer_id: string | null;
          stripe_subscription_id: string | null;
          std_credits_remaining: number;
          pro_credits_remaining: number;
          created_at: string;
          updated_at: string;
        };
        Insert: {
          id?: string;
          user_id: string;
          plan?: 'trial' | 'starter' | 'pro';
          stripe_customer_id?: string | null;
          stripe_subscription_id?: string | null;
          std_credits_remaining?: number;
          pro_credits_remaining?: number;
          created_at?: string;
          updated_at?: string;
        };
        Update: {
          id?: string;
          user_id?: string;
          plan?: 'trial' | 'starter' | 'pro';
          stripe_customer_id?: string | null;
          stripe_subscription_id?: string | null;
          std_credits_remaining?: number;
          pro_credits_remaining?: number;
          created_at?: string;
          updated_at?: string;
        };
      };
      analysis_sessions: {
        Row: {
          id: string;
          user_id: string;
          ticker: string;
          verdict: 'PASS' | 'WATCH' | 'PROCEED' | null;
          score: number | null;
          model_used: string | null;
          created_at: string;
          updated_at: string;
        };
        Insert: {
          id?: string;
          user_id: string;
          ticker: string;
          verdict?: 'PASS' | 'WATCH' | 'PROCEED' | null;
          score?: number | null;
          model_used?: string | null;
          created_at?: string;
          updated_at?: string;
        };
        Update: {
          id?: string;
          user_id?: string;
          ticker?: string;
          verdict?: 'PASS' | 'WATCH' | 'PROCEED' | null;
          score?: number | null;
          model_used?: string | null;
          created_at?: string;
          updated_at?: string;
        };
      };
      messages: {
        Row: {
          id: string;
          session_id: string;
          role: 'user' | 'assistant' | 'system';
          content: string;
          verdict_data: Json | null;
          created_at: string;
        };
        Insert: {
          id?: string;
          session_id: string;
          role: 'user' | 'assistant' | 'system';
          content: string;
          verdict_data?: Json | null;
          created_at?: string;
        };
        Update: {
          id?: string;
          session_id?: string;
          role?: 'user' | 'assistant' | 'system';
          content?: string;
          verdict_data?: Json | null;
          created_at?: string;
        };
      };
      user_settings: {
        Row: {
          id: string;
          user_id: string;
          preferred_model: string;
          language: string;
          created_at: string;
          updated_at: string;
        };
        Insert: {
          id?: string;
          user_id: string;
          preferred_model?: string;
          language?: string;
          created_at?: string;
          updated_at?: string;
        };
        Update: {
          id?: string;
          user_id?: string;
          preferred_model?: string;
          language?: string;
          created_at?: string;
          updated_at?: string;
        };
      };
    };
    Views: {
      [_ in never]: never;
    };
    Functions: {
      [_ in never]: never;
    };
    Enums: {
      [_ in never]: never;
    };
  };
}

export type UserSubscription = Database['public']['Tables']['user_subscriptions']['Row'];
export type AnalysisSession = Database['public']['Tables']['analysis_sessions']['Row'];
export type Message = Database['public']['Tables']['messages']['Row'];
export type UserSettings = Database['public']['Tables']['user_settings']['Row'];
