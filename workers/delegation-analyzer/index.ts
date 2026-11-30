/**
 * Delegation Analyzer Worker
 * Token-aware task complexity analysis and decomposition API
 * 
 * REST API Endpoints:
 * - POST /analyze - Analyze task complexity and recommend model
 * - POST /decompose - Split large tasks into atomic subtasks
 * - GET /models - Get available model configurations
 * - GET /health - Health check
 */

export interface Env {
  // No D1 needed - pure computation
}

// Model tier definitions
enum ModelTier {
  HAIKU = "us.anthropic.claude-haiku-4-5-20251001-v1:0",
  SONNET = "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
  OPUS = "us.anthropic.claude-3-opus-20240229-v1:0",
}

interface ModelConfig {
  name: string;
  max_output_tokens: number;
  cost_per_1k_tokens: number;
  speed: string;
  use_for: string;
}

const MODEL_CONFIGS: Record<ModelTier, ModelConfig> = {
  [ModelTier.HAIKU]: {
    name: "Haiku 4",
    max_output_tokens: 4096,
    cost_per_1k_tokens: 0.00025,
    speed: "fast",
    use_for: "Simple 1-3 file tasks, quick fixes, testing",
  },
  [ModelTier.SONNET]: {
    name: "Sonnet 4.5",
    max_output_tokens: 8192,
    cost_per_1k_tokens: 0.003,
    speed: "medium",
    use_for: "Multi-file tasks (3-5 files), moderate complexity",
  },
  [ModelTier.OPUS]: {
    name: "Opus 3",
    max_output_tokens: 4096,
    cost_per_1k_tokens: 0.015,
    speed: "slow",
    use_for: "Complex integration, architecture design",
  },
};

interface ComplexityScore {
  score: number; // 0-100
  file_count: number;
  tech_count: number;
  has_integration: boolean;
  estimated_tokens: number;
  recommended_model: ModelTier;
  should_split: boolean;
  reason: string;
  split_strategy?: string;
}

interface AnalyzeRequest {
  task: string;
  context?: string;
}

interface DecomposeRequest {
  task: string;
  context?: string;
  complexity?: ComplexityScore;
}

interface SubTask {
  task_number: number;
  goal: string;
  context: string;
  model: ModelTier;
  max_tokens: number;
  estimated_cost: number;
  complexity: ComplexityScore;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };

    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }

    const startTime = Date.now();

    try {
      // POST /analyze - Analyze task complexity
      if (request.method === 'POST' && url.pathname === '/analyze') {
        const body: AnalyzeRequest = await request.json();
        
        if (!body.task) {
          return jsonResponse({ error: 'Missing required field: task' }, 400, corsHeaders);
        }

        const complexity = scoreTaskComplexity(body.task, body.context || '');
        const config = MODEL_CONFIGS[complexity.recommended_model];
        const estimated_cost = (complexity.estimated_tokens / 1000) * config.cost_per_1k_tokens;

        const result = {
          success: true,
          complexity,
          model_config: config,
          estimated_cost,
          execution_plan: complexity.should_split ? 'decomposed' : 'atomic',
          response_time_ms: Date.now() - startTime,
        };

        return jsonResponse(result, 200, corsHeaders);
      }

      // POST /decompose - Decompose task into subtasks
      if (request.method === 'POST' && url.pathname === '/decompose') {
        const body: DecomposeRequest = await request.json();
        
        if (!body.task) {
          return jsonResponse({ error: 'Missing required field: task' }, 400, corsHeaders);
        }

        const complexity = body.complexity || scoreTaskComplexity(body.task, body.context || '');
        const subtasks = decomposeTask(body.task, body.context || '', complexity);

        // Calculate cost for each subtask
        const subtask_plans: SubTask[] = subtasks.map((st, idx) => {
          const subtask_complexity = scoreTaskComplexity(st.goal, st.context);
          const config = MODEL_CONFIGS[subtask_complexity.recommended_model];
          const cost = (subtask_complexity.estimated_tokens / 1000) * config.cost_per_1k_tokens;

          return {
            task_number: idx + 1,
            goal: st.goal,
            context: st.context,
            model: subtask_complexity.recommended_model,
            max_tokens: config.max_output_tokens,
            estimated_cost: cost,
            complexity: subtask_complexity,
          };
        });

        const total_cost = subtask_plans.reduce((sum, st) => sum + st.estimated_cost, 0);
        const monolithic_config = MODEL_CONFIGS[complexity.recommended_model];
        const monolithic_cost = (complexity.estimated_tokens / 1000) * monolithic_config.cost_per_1k_tokens;

        const result = {
          success: true,
          original_complexity: complexity,
          subtask_count: subtasks.length,
          subtasks: subtask_plans,
          total_estimated_cost: total_cost,
          monolithic_cost,
          cost_savings: monolithic_cost - total_cost,
          response_time_ms: Date.now() - startTime,
        };

        return jsonResponse(result, 200, corsHeaders);
      }

      // GET /models - Get model configurations
      if (request.method === 'GET' && url.pathname === '/models') {
        const models = Object.entries(MODEL_CONFIGS).map(([tier, config]) => ({
          tier,
          ...config,
        }));

        return jsonResponse({
          success: true,
          models,
          count: models.length,
          response_time_ms: Date.now() - startTime,
        }, 200, corsHeaders);
      }

      // GET /health - Health check
      if (request.method === 'GET' && url.pathname === '/health') {
        return jsonResponse({
          status: 'ok',
          service: 'delegation-analyzer-worker',
          version: '1.0.0',
          timestamp: new Date().toISOString(),
          response_time_ms: Date.now() - startTime,
        }, 200, corsHeaders);
      }

      return jsonResponse({ error: 'Not found' }, 404, corsHeaders);

    } catch (error: any) {
      console.error('Worker error:', error);
      return jsonResponse({
        error: 'Internal server error',
        message: error.message,
        response_time_ms: Date.now() - startTime,
      }, 500, corsHeaders);
    }
  },
};

/**
 * Score task complexity
 */
function scoreTaskComplexity(task: string, context: string = ''): ComplexityScore {
  const combined = `${task} ${context}`.toLowerCase();

  // Count file deliverables
  let file_count = 0;

  // Priority 1: Explicit numbers like "20 files", "5 TypeScript files"
  const explicit_patterns = [
    /(\d+)\s+(?:\w+\s+)?files?/g,
    /(\d+)\s+(?:\w+\s+)?modules?/g,
    /(\d+)\s+(?:\w+\s+)?workers?/g,
    /(\d+)\s+(?:\w+\s+)?components?/g,
    /(\d+)\s+(?:\w+\s+)?scripts?/g,
  ];

  for (const pattern of explicit_patterns) {
    const matches = [...combined.matchAll(pattern)];
    file_count += matches.reduce((sum, m) => sum + parseInt(m[1]), 0);
  }

  // Priority 2: Count actual file paths with extensions
  if (file_count === 0) {
    const file_extensions = /\.(ts|py|sql|js|yaml|sh|md|json|toml|txt|html|css|jsx|tsx)/g;
    const matches = combined.match(file_extensions);
    file_count = matches ? matches.length : 0;
  }

  // Priority 3: Count unique file extensions mentioned
  if (file_count === 0) {
    const extensions = combined.match(/\.(ts|py|sql|js|yaml|sh|md|json|toml)/g);
    file_count = extensions ? extensions.length : 0;
  }

  // Count technologies
  const technologies = [
    'typescript', 'python', 'sql', 'javascript', 'rust',
    'worker', 'cloudflare', 'react', 'vue', 'node',
    'postgres', 'sqlite', 'd1', 'redis', 'aws'
  ];
  const tech_count = technologies.filter(tech => combined.includes(tech)).length;

  // Check for integration work
  const integration_keywords = [
    'integrate', 'connect', 'sync', 'merge', 'combine',
    'orchestrate', 'coordinate', 'link'
  ];
  const has_integration = integration_keywords.some(kw => combined.includes(kw));

  // Calculate complexity score
  let score = 0;
  score += file_count * 10; // 10 points per file
  score += tech_count * 15; // 15 points per technology
  score += has_integration ? 20 : 0;
  score = Math.min(score, 100); // Cap at 100

  // Estimate output tokens (conservative)
  let estimated_tokens = file_count * 1000; // ~1000 tokens per file
  if (has_integration) {
    estimated_tokens += 1000;
  }

  // Recommend model tier
  let model: ModelTier;
  let should_split: boolean;

  if (score < 20) {
    model = ModelTier.HAIKU;
    should_split = false;
  } else if (score < 50) {
    model = ModelTier.SONNET;
    should_split = file_count > 5;
  } else if (score < 80) {
    model = ModelTier.SONNET;
    should_split = file_count > 3;
  } else {
    model = ModelTier.OPUS;
    should_split = true;
  }

  // Determine split strategy
  let split_strategy: string | undefined;
  if (should_split) {
    if (file_count > 10) {
      split_strategy = "file_batches";
    } else if (tech_count > 2) {
      split_strategy = "by_technology";
    } else {
      split_strategy = "by_phase";
    }
  }

  return {
    score,
    file_count,
    tech_count,
    has_integration,
    estimated_tokens,
    recommended_model: model,
    should_split,
    reason: `${file_count} files, ${tech_count} technologies, ${has_integration ? 'with' : 'no'} integration`,
    split_strategy,
  };
}

/**
 * Decompose task into subtasks
 */
function decomposeTask(
  task: string,
  context: string,
  complexity: ComplexityScore
): Array<{ goal: string; context: string }> {
  if (!complexity.should_split) {
    return [{ goal: task, context }];
  }

  // Extract file list from task/context
  const combined = `${task}\n${context}`;
  const lines = combined.split('\n');

  // Find lines mentioning files
  const file_lines = lines.filter(line =>
    /\.(ts|py|sql|js|yaml|sh|md|json|toml|txt|html|css)/.test(line)
  ).map(line => line.trim());

  if (file_lines.length === 0) {
    // No explicit file list - split by phases
    return splitByPhases(task, context, complexity);
  }

  // Split into batches of 3 files
  const batch_size = 3;
  const subtasks: Array<{ goal: string; context: string }> = [];

  for (let i = 0; i < file_lines.length; i += batch_size) {
    const batch = file_lines.slice(i, i + batch_size);
    const batch_num = Math.floor(i / batch_size) + 1;

    const already_completed = i > 0 ? file_lines.slice(0, i) : [];
    const remaining = i + batch_size < file_lines.length ? file_lines.slice(i + batch_size) : [];

    const subtask_goal = `Build the following files (batch ${batch_num}):\n${batch.join('\n')}`;

    const subtask_context = `Part of larger task: ${task}

Already completed (DO NOT REBUILD):
${already_completed.length > 0 ? already_completed.join('\n') : 'None - this is the first batch'}

This batch (BUILD THESE):
${batch.join('\n')}

Remaining (DO NOT BUILD YET):
${remaining.length > 0 ? remaining.join('\n') : 'None - this is the last batch'}

${context}`;

    subtasks.push({ goal: subtask_goal, context: subtask_context });
  }

  return subtasks;
}

/**
 * Split by logical phases when no file list available
 */
function splitByPhases(
  task: string,
  context: string,
  complexity: ComplexityScore
): Array<{ goal: string; context: string }> {
  const phases = [
    { name: "schema", desc: "Build database schema and tables" },
    { name: "core_logic", desc: "Build core business logic modules" },
    { name: "integration", desc: "Build integration and API clients" },
    { name: "workers", desc: "Build background workers and jobs" },
    { name: "deployment", desc: "Build deployment and configuration files" },
  ];

  const combined = task.toLowerCase() + context.toLowerCase();
  const matched_phases = phases.filter(phase =>
    combined.includes(phase.name.toLowerCase())
  );

  if (matched_phases.length > 0) {
    return matched_phases.map(phase => ({
      goal: `${phase.desc} for: ${task}`,
      context: `Phase: ${phase.name}\n\n${context}`,
    }));
  }

  // If no phases matched and large file count, split into equal batches
  if (complexity.file_count > 10) {
    const files_per_batch = Math.max(3, Math.floor(complexity.file_count / 3));
    const num_batches = Math.ceil(complexity.file_count / files_per_batch);

    const subtasks: Array<{ goal: string; context: string }> = [];
    for (let i = 0; i < num_batches; i++) {
      const start_file = i * files_per_batch + 1;
      const end_file = Math.min((i + 1) * files_per_batch, complexity.file_count);

      subtasks.push({
        goal: `${task} (Files ${start_file}-${end_file} of ${complexity.file_count})`,
        context: `Batch ${i + 1} of ${num_batches}: Create approximately ${end_file - start_file + 1} files\n\n${context}`,
      });
    }
    return subtasks;
  }

  // Fallback: split in half
  return [
    { goal: `${task} (Part 1 of 2)`, context: `First half:\n${context}` },
    { goal: `${task} (Part 2 of 2)`, context: `Second half:\n${context}` },
  ];
}

/**
 * Helper to create JSON response
 */
function jsonResponse(data: any, status: number, corsHeaders: Record<string, string>): Response {
  return new Response(JSON.stringify(data, null, 2), {
    status,
    headers: {
      ...corsHeaders,
      'Content-Type': 'application/json',
    },
  });
}
