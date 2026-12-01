// Shapes returned by backend/api.py (run.json + plan + script). Older runs may lack
// newer fields, so most are optional.

export type RunStatus = "running" | "passed" | "failed" | "error";
export type StepResult = "passed" | "failed" | "not_run" | "unknown";
export type LoginMode = "before_test" | "in_test";

export interface PipelineStep {
  name: string;
  status: "ok" | "failed";
  duration_sec: number;
}

export interface TokenUsage {
  step: string;
  input_tokens: number;
  output_tokens: number;
}

export interface Failure {
  test: string;
  message: string;
  details: string;
}

export interface ExecutorResult {
  status: "passed" | "failed" | "error";
  total: number;
  passed: number;
  failed: number;
  errors: number;
  skipped: number;
  duration_sec: number;
  failures: Failure[];
  screenshots: string[];
  traces: string[];
  videos?: string[];
}

export interface StepStatus {
  step: number;
  action: string;
  status: StepResult;
  message: string;
}

export interface PlanStep {
  step: number;
  action: string;
  target: string;
  value: string | null;
  expected: string | null;
}

export interface Plan {
  test_name: string;
  summary: string;
  start_url: string;
  steps: PlanStep[];
  final_expected: string;
  assumptions: string[];
}

export interface Run {
  run_id?: string;
  scenario: string;
  url: string;
  target_url?: string | null;
  login?: boolean;
  login_mode?: LoginMode | null;
  fake_ai?: boolean;
  started_at: string;
  finished_at?: string;
  status: RunStatus;
  current_step?: string | null;
  failed_step?: string | null;
  error?: string | null;
  steps: PipelineStep[];
  tokens: TokenUsage[];
  executor?: ExecutorResult | null;
  step_statuses?: StepStatus[];
  final_check_failed?: boolean;
  videos?: string[];
  final_screenshot?: string | null;
  duration_sec?: number;
  plan: Plan | null;
  script: string | null;
}

export interface RunSummary {
  run_id: string;
  scenario: string | null;
  url: string | null;
  status: RunStatus | null;
  fake_ai?: boolean;
  started_at: string | null;
  duration_sec: number | null;
  total_tokens: number;
}
