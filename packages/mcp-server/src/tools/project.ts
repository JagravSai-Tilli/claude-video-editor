import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import { CreateProjectSchema, ImportMediaSchema, ProjectIdSchema } from '../utils/validation.js';

export function registerProjectTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'create_project',
    'Create a new video editing project with workspace directories and PROJECT.md. Returns projectId for all subsequent operations.',
    CreateProjectSchema.shape,
    async (params) => {
      const result = await bridge.send('create_project', params);
      return {
        content: [
          {
            type: 'text' as const,
            text: JSON.stringify(result, null, 2),
          },
        ],
      };
    }
  );

  server.tool(
    'import_media',
    'Import a media file (video, audio, image, font) into the project. Auto-detects type, copies to workspace, returns metadata (duration, resolution, codec, etc.).',
    ImportMediaSchema.shape,
    async (params) => {
      const result = await bridge.send('import_media', params);
      return {
        content: [
          {
            type: 'text' as const,
            text: JSON.stringify(result, null, 2),
          },
        ],
      };
    }
  );

  server.tool(
    'get_project_status',
    'Get current project status including timeline state, asset list, and last render info.',
    ProjectIdSchema.shape,
    async (params) => {
      const result = await bridge.send('get_project_status', params);
      return {
        content: [
          {
            type: 'text' as const,
            text: JSON.stringify(result, null, 2),
          },
        ],
      };
    }
  );
}
