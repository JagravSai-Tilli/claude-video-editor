import { z } from 'zod';

// Common parameter schemas
export const ProjectIdSchema = z.object({
  projectId: z.string().describe('Project ID'),
});

export const ClipIdSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
});

export const TimeRangeSchema = z.object({
  start: z.number().min(0).describe('Start time in seconds'),
  end: z.number().min(0).describe('End time in seconds'),
});

export const PositionSchema = z.object({
  x: z.number().min(0).max(1).default(0.5).describe('X position (0-1)'),
  y: z.number().min(0).max(1).default(0.9).describe('Y position (0-1)'),
});

export const ColorGradeSchema = z.object({
  brightness: z.number().min(-100).max(100).default(0).describe('Brightness (-100 to 100)'),
  contrast: z.number().min(-100).max(100).default(0).describe('Contrast (-100 to 100)'),
  saturation: z.number().min(-100).max(100).default(0).describe('Saturation (-100 to 100)'),
  temperature: z.number().min(-100).max(100).default(0).describe('Temperature (-100 warm, +100 cool)'),
});

// Tool parameter schemas

export const CreateProjectSchema = z.object({
  name: z.string().describe('Project name'),
  targetPlatform: z.enum(['instagram-reels', 'tiktok', 'youtube-shorts', 'twitter', 'youtube', 'custom'])
    .default('custom')
    .describe('Target platform'),
  aspectRatio: z.enum(['9:16', '16:9', '1:1', '4:5', 'custom'])
    .default('16:9')
    .describe('Aspect ratio'),
  maxDuration: z.number().positive().default(60).describe('Max duration in seconds'),
});

export const ImportMediaSchema = z.object({
  projectId: z.string().describe('Project ID'),
  filePath: z.string().describe('Absolute path to the media file'),
});

export const TrimClipSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
  startTime: z.number().min(0).describe('Start time in seconds'),
  endTime: z.number().min(0).describe('End time in seconds'),
});

export const CutClipSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
  timestamp: z.number().min(0).describe('Cut point in seconds'),
});

export const MergeClipsSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipIds: z.array(z.string()).min(2).describe('Array of clip IDs to merge in order'),
});

export const AddTextOverlaySchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
  text: z.string().describe('Text to overlay'),
  font: z.string().optional().describe('Font file path'),
  size: z.number().positive().default(48).describe('Font size in pixels'),
  color: z.string().default('white').describe('Text color'),
  backgroundColor: z.string().optional().describe('Background color (e.g., "black@0.6")'),
  position: PositionSchema.optional().describe('Position on screen (0-1)'),
  timeRange: TimeRangeSchema.optional().describe('When to show the text'),
  animation: z.enum(['none', 'fade', 'slide-up', 'slide-down', 'scale']).default('none').describe('Animation style'),
});

export const AddTransitionSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipBeforeId: z.string().describe('First clip ID'),
  clipAfterId: z.string().describe('Second clip ID'),
  type: z.enum(['crossfade', 'fade-to-black', 'fade-from-black', 'wipe']).default('crossfade').describe('Transition type'),
  duration: z.number().positive().default(0.5).describe('Transition duration in seconds'),
});

export const ColorGradeToolSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
  brightness: z.number().min(-100).max(100).default(0).describe('Brightness'),
  contrast: z.number().min(-100).max(100).default(0).describe('Contrast'),
  saturation: z.number().min(-100).max(100).default(0).describe('Saturation'),
  temperature: z.number().min(-100).max(100).default(0).describe('Temperature'),
});

export const SetSpeedSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
  factor: z.number().min(0.25).max(4.0).describe('Speed factor (0.25=quarter speed, 2.0=double speed)'),
});

export const CropResizeSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
  aspectRatio: z.enum(['9:16', '16:9', '1:1', '4:5']).optional().describe('Target aspect ratio'),
  width: z.number().positive().optional().describe('Target width'),
  height: z.number().positive().optional().describe('Target height'),
});

export const ApplyFilterSchema = z.object({
  projectId: z.string().describe('Project ID'),
  clipId: z.string().describe('Clip/Asset ID'),
  filter: z.enum(['blur', 'sharpen', 'vignette', 'grayscale']).describe('Filter to apply'),
});

export const RemoveElementSchema = z.object({
  projectId: z.string().describe('Project ID'),
  elementId: z.string().describe('Element ID to remove'),
  elementType: z.enum(['clip', 'transition', 'text', 'caption', 'audio']).describe('Type of element'),
});

export const RenderPreviewSchema = z.object({
  videoPath: z.string().describe('Path to the video file'),
  numFrames: z.number().positive().default(20).describe('Number of frames to extract'),
  cols: z.number().positive().default(5).describe('Grid columns'),
});

export const TakeSnapshotSchema = z.object({
  videoPath: z.string().describe('Path to the video file'),
  timestamp: z.number().min(0).default(0).describe('Timestamp in seconds'),
});

export const GetAudioWaveformSchema = z.object({
  videoPath: z.string().describe('Path to the video/audio file'),
  width: z.number().positive().default(1200).describe('Waveform image width'),
  height: z.number().positive().default(200).describe('Waveform image height'),
});

export const ReviewEditSchema = z.object({
  videoPath: z.string().describe('Path to the rendered video'),
  targetPlatform: z.enum(['instagram-reels', 'tiktok', 'youtube-shorts', 'twitter', 'youtube', 'custom'])
    .default('custom')
    .describe('Target platform for compliance check'),
  maxDuration: z.number().positive().default(60).describe('Target max duration'),
  textOverlays: z.array(z.object({
    text: z.string(),
    position: PositionSchema.optional(),
    size: z.number().optional(),
    timeRange: TimeRangeSchema.optional(),
  })).optional().describe('Text overlays for composition scoring'),
});

export const AdjustAudioSchema = z.object({
  videoPath: z.string().describe('Path to the video file'),
  volume: z.number().min(0).max(5).default(1.0).describe('Volume multiplier'),
  fadeIn: z.number().min(0).default(0).describe('Fade in duration in seconds'),
  fadeOut: z.number().min(0).default(0).describe('Fade out duration in seconds'),
  mute: z.boolean().default(false).describe('Mute all audio'),
});

export const AddBackgroundMusicSchema = z.object({
  videoPath: z.string().describe('Path to the video file'),
  musicPath: z.string().describe('Path to the music file'),
  volume: z.number().min(0).max(1).default(0.2).describe('Music volume relative to original'),
  loop: z.boolean().default(true).describe('Loop music to fill video duration'),
  ducking: z.boolean().default(true).describe('Auto-duck music during speech'),
});

export const AddCaptionsSchema = z.object({
  videoPath: z.string().describe('Path to the video file'),
  language: z.string().default('en').describe('Language code'),
  style: z.enum(['word-highlight', 'fade', 'none']).default('word-highlight').describe('Caption animation style'),
  fontSize: z.number().positive().default(48).describe('Font size'),
  color: z.string().default('white').describe('Text color'),
  backgroundColor: z.string().default('black@0.6').describe('Background color'),
  position: z.enum(['top', 'center', 'bottom']).default('bottom').describe('Caption position'),
});

export const GenerateAiTransitionSchema = z.object({
  clipAPath: z.string().describe('Path to first clip'),
  clipBPath: z.string().describe('Path to second clip'),
  duration: z.number().min(0.5).max(2.0).default(1.0).describe('Transition duration in seconds'),
  provider: z.enum(['auto', 'replicate', 'fal', 'ffmpeg']).default('auto').describe('AI provider to use'),
  prompt: z.string().default('Smooth cinematic transition morphing between two scenes').describe('Generation prompt'),
});

export const SaveMemorySchema = z.object({
  section: z.string().optional().describe('Section to update (e.g., "User Preferences", "What Worked")'),
  content: z.string().describe('Content to save'),
  replace: z.boolean().default(false).describe('Replace entire section (true) or append (false)'),
});

export const ExportVideoSchema = z.object({
  videoPath: z.string().describe('Path to the video to export'),
  outputPath: z.string().optional().describe('Output file path'),
  quality: z.enum(['low', 'medium', 'high', 'maximum']).default('high').describe('Export quality'),
  format: z.enum(['mp4', 'webm', 'mov']).default('mp4').describe('Output format'),
});
