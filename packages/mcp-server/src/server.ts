import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from './engine/bridge.js';
import { registerProjectTools } from './tools/project.js';
import { registerEditingTools } from './tools/editing.js';
import { registerPreviewTools } from './tools/preview.js';
import { registerReviewTools } from './tools/review.js';
import { registerAudioTools } from './tools/audio.js';
import { registerAiTransitionTools } from './tools/ai_transition.js';
import { registerMemoryTools } from './tools/memory.js';
import { registerExportTools } from './tools/export.js';

export async function createServer(): Promise<{ server: McpServer; bridge: PythonBridge }> {
  const bridge = new PythonBridge();

  const server = new McpServer({
    name: 'claude-video-editor',
    version: '1.0.0',
  });

  // Register all tool groups
  registerProjectTools(server, bridge);
  registerEditingTools(server, bridge);
  registerPreviewTools(server, bridge);
  registerReviewTools(server, bridge);
  registerAudioTools(server, bridge);
  registerAiTransitionTools(server, bridge);
  registerMemoryTools(server, bridge);
  registerExportTools(server, bridge);

  // Start the Python bridge
  await bridge.start();

  return { server, bridge };
}
