import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import { ExportVideoSchema } from '../utils/validation.js';

export function registerExportTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'export_video',
    'Export the final video at full quality. Supports MP4 (H.264), WebM (VP9), and MOV formats with configurable quality levels (low/medium/high/maximum).',
    ExportVideoSchema.shape,
    async (params) => {
      const result = await bridge.send('export_video', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );
}
