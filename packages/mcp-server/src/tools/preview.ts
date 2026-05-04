import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import { RenderPreviewSchema, TakeSnapshotSchema, GetAudioWaveformSchema } from '../utils/validation.js';

export function registerPreviewTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'render_preview',
    'Render a storyboard preview of the video: extracts keyframes and composites them into a visual grid. Returns a base64 JPEG image that Claude can see and evaluate. This is the primary tool for visual feedback.',
    RenderPreviewSchema.shape,
    async (params) => {
      const result = await bridge.send('render_preview', params) as Record<string, unknown>;
      const image = result.image as string;
      const mimeType = (result.mimeType as string) || 'image/jpeg';

      return {
        content: [
          {
            type: 'image' as const,
            data: image,
            mimeType,
          },
          {
            type: 'text' as const,
            text: JSON.stringify({
              frameCount: result.frameCount,
              grid: result.grid,
              duration: result.duration,
              fileSize: result.fileSize,
              path: result.path,
            }, null, 2),
          },
        ],
      };
    }
  );

  server.tool(
    'take_snapshot',
    'Take a single frame snapshot at a specific timestamp. Returns a base64 JPEG image. Use this to inspect specific moments in the video.',
    TakeSnapshotSchema.shape,
    async (params) => {
      const result = await bridge.send('take_snapshot', params) as Record<string, unknown>;
      const image = result.image as string;
      const mimeType = (result.mimeType as string) || 'image/jpeg';

      return {
        content: [
          {
            type: 'image' as const,
            data: image,
            mimeType,
          },
          {
            type: 'text' as const,
            text: JSON.stringify({
              timestamp: result.timestamp,
              fileSize: result.fileSize,
              path: result.path,
            }, null, 2),
          },
        ],
      };
    }
  );

  server.tool(
    'get_audio_waveform',
    'Generate an audio waveform visualization of the video/audio file. Returns a base64 PNG image showing volume levels over time with color coding (green=quiet, yellow=medium, red=loud).',
    GetAudioWaveformSchema.shape,
    async (params) => {
      const result = await bridge.send('get_audio_waveform', params) as Record<string, unknown>;
      const image = result.image as string;
      const mimeType = (result.mimeType as string) || 'image/png';

      return {
        content: [
          {
            type: 'image' as const,
            data: image,
            mimeType,
          },
          {
            type: 'text' as const,
            text: JSON.stringify({
              sampleCount: result.sampleCount,
              peakRms: result.peakRms,
              fileSize: result.fileSize,
              path: result.path,
            }, null, 2),
          },
        ],
      };
    }
  );
}
