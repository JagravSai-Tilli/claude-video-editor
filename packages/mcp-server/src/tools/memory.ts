import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import { SaveMemorySchema } from '../utils/validation.js';
import { z } from 'zod';

export function registerMemoryTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'get_memory',
    'Read the persistent editor memory (EDITOR_MEMORY.md). Contains learned preferences, patterns, what worked, and what didn\'t from previous editing sessions. Call this at the start of every new editing session to apply accumulated knowledge.',
    {},
    async () => {
      const result = await bridge.send('get_memory', {});
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'save_memory',
    'Save editing knowledge to persistent memory (EDITOR_MEMORY.md). Call after user approves a final edit to record: style preferences, what worked well, what was rejected, and learned patterns. This makes the editor smarter over time.',
    SaveMemorySchema.shape,
    async (params) => {
      const result = await bridge.send('save_memory', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );
}
