import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import { AdjustAudioSchema, AddBackgroundMusicSchema, AddCaptionsSchema } from '../utils/validation.js';

export function registerAudioTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'adjust_audio',
    'Adjust audio properties of a video: volume level, fade in/out, or mute entirely.',
    AdjustAudioSchema.shape,
    async (params) => {
      const result = await bridge.send('adjust_audio', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'add_background_music',
    'Add background music to a video with volume control, optional looping, and auto-ducking (music quiets during speech).',
    AddBackgroundMusicSchema.shape,
    async (params) => {
      const result = await bridge.send('add_background_music', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'add_captions',
    'Generate and burn captions into a video using Whisper speech-to-text. Supports word-highlight, fade, or static styles. Requires whisper-timestamped Python package for full functionality.',
    AddCaptionsSchema.shape,
    async (params) => {
      const result = await bridge.send('add_captions', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );
}
