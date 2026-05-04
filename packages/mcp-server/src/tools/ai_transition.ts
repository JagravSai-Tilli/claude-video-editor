import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import { GenerateAiTransitionSchema } from '../utils/validation.js';
import { z } from 'zod';

export function registerAiTransitionTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'generate_ai_transition',
    'Generate an AI-powered morphing transition between two clips. Extracts the last frame of clip A and first frame of clip B, sends them to an AI video generation model, and produces a 0.5-1s transition clip. Falls back to FFmpeg crossfade if no AI provider is configured. Use sparingly — 2-3 per video max for key scene changes.',
    GenerateAiTransitionSchema.shape,
    async (params) => {
      const result = await bridge.send('generate_ai_transition', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'list_transition_providers',
    'List available AI transition providers and their configuration status. Shows which providers have API keys configured and are ready to use.',
    {},
    async () => {
      const result = await bridge.send('list_transition_providers', {});
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );
}
