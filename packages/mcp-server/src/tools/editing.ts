import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import {
  TrimClipSchema,
  CutClipSchema,
  MergeClipsSchema,
  AddTextOverlaySchema,
  AddTransitionSchema,
  ColorGradeToolSchema,
  SetSpeedSchema,
  CropResizeSchema,
  ApplyFilterSchema,
  RemoveElementSchema,
} from '../utils/validation.js';

export function registerEditingTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'cut_clip',
    'Cut a clip at a specific timestamp, producing two separate clips. Uses FFmpeg stream copy for speed.',
    CutClipSchema.shape,
    async (params) => {
      const result = await bridge.send('cut_clip', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'trim_clip',
    'Trim a clip to a specific start/end time range. Uses FFmpeg stream copy for speed.',
    TrimClipSchema.shape,
    async (params) => {
      const result = await bridge.send('trim_clip', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'merge_clips',
    'Merge multiple clips into a single video in the specified order. Uses FFmpeg concat demuxer.',
    MergeClipsSchema.shape,
    async (params) => {
      const result = await bridge.send('merge_clips', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'add_text_overlay',
    'Add text overlay to a clip with configurable font, size, color, position, timing, and animation.',
    AddTextOverlaySchema.shape,
    async (params) => {
      const result = await bridge.send('add_text_overlay', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'add_transition',
    'Add a transition between two clips (crossfade, fade-to-black, etc.). For AI-powered transitions, use generate_ai_transition instead.',
    AddTransitionSchema.shape,
    async (params) => {
      const result = await bridge.send('add_transition', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'color_grade',
    'Apply color grading to a clip: adjust brightness, contrast, saturation, and color temperature.',
    ColorGradeToolSchema.shape,
    async (params) => {
      const result = await bridge.send('color_grade', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'set_speed',
    'Change clip playback speed. Factor: 0.25 (quarter speed) to 4.0 (4x speed). Adjusts both video and audio.',
    SetSpeedSchema.shape,
    async (params) => {
      const result = await bridge.send('set_speed', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'crop_resize',
    'Crop and/or resize a clip to a target aspect ratio or specific dimensions.',
    CropResizeSchema.shape,
    async (params) => {
      const result = await bridge.send('crop_resize', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'apply_filter',
    'Apply a visual filter to a clip: blur, sharpen, vignette, or grayscale.',
    ApplyFilterSchema.shape,
    async (params) => {
      const result = await bridge.send('apply_filter', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );

  server.tool(
    'remove_element',
    'Remove an element (clip, transition, text overlay, caption, or audio) from the timeline.',
    RemoveElementSchema.shape,
    async (params) => {
      const result = await bridge.send('remove_element', params);
      return {
        content: [{ type: 'text' as const, text: JSON.stringify(result, null, 2) }],
      };
    }
  );
}
