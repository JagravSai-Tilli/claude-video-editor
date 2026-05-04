import type { Timeline } from './timeline.js';

export type TargetPlatform =
  | 'instagram-reels'
  | 'tiktok'
  | 'youtube-shorts'
  | 'twitter'
  | 'youtube'
  | 'custom';

export type AspectRatio = '9:16' | '16:9' | '1:1' | '4:5' | 'custom';

export type MediaType = 'video' | 'audio' | 'image' | 'font';

export interface Asset {
  id: string;
  originalPath: string;
  projectPath: string;
  type: MediaType;
  metadata: AssetMetadata;
  importedAt: string; // ISO date
}

export interface AssetMetadata {
  duration?: number;       // seconds (video/audio only)
  width?: number;          // pixels (video/image only)
  height?: number;         // pixels (video/image only)
  codec?: string;          // video/audio codec
  fps?: number;            // frames per second (video only)
  bitrate?: number;        // bits per second
  sampleRate?: number;     // audio sample rate
  channels?: number;       // audio channels
  fileSize: number;        // bytes
  format: string;          // container format or file extension
}

export interface ProjectConfig {
  targetPlatform: TargetPlatform;
  aspectRatio: AspectRatio;
  maxDuration: number;     // seconds
  resolution: { width: number; height: number };
  fps: number;
  colorProfile?: string;
  aiTransitionProvider?: string;
}

export interface Project {
  id: string;
  name: string;
  config: ProjectConfig;
  assets: Asset[];
  timeline: Timeline;
  workspacePath: string;
  createdAt: string;
  updatedAt: string;
  lastRender?: RenderInfo;
}

export interface RenderInfo {
  path: string;
  renderedAt: string;
  duration: number;
  resolution: { width: number; height: number };
  fileSize: number;
}

export interface ReviewScore {
  pacing: DimensionScore;
  visual: DimensionScore;
  audio: DimensionScore;
  composition: DimensionScore;
  compliance: DimensionScore;
  overall: number;
  passed: boolean;
}

export interface DimensionScore {
  score: number;
  weight: number;
  notes: string[];
  penalties: Penalty[];
}

export interface Penalty {
  reason: string;
  amount: number;
}

export interface PlatformSpec {
  aspectRatio: AspectRatio;
  resolution: { width: number; height: number };
  maxDuration: number;
  minDuration: number;
  maxFileSize: number;     // bytes
  codec: string;
  audioCodec: string;
  fps: number;
  videoBitrate: string;
  captionSafeZone: number; // percentage from bottom reserved for platform UI
  hookWindow: number;      // seconds
}

export const PLATFORM_SPECS: Record<TargetPlatform, PlatformSpec> = {
  'instagram-reels': {
    aspectRatio: '9:16',
    resolution: { width: 1080, height: 1920 },
    maxDuration: 90,
    minDuration: 3,
    maxFileSize: 250 * 1024 * 1024,
    codec: 'h264',
    audioCodec: 'aac',
    fps: 30,
    videoBitrate: '5M',
    captionSafeZone: 20,
    hookWindow: 3,
  },
  'tiktok': {
    aspectRatio: '9:16',
    resolution: { width: 1080, height: 1920 },
    maxDuration: 60,
    minDuration: 1,
    maxFileSize: 287 * 1024 * 1024,
    codec: 'h264',
    audioCodec: 'aac',
    fps: 30,
    videoBitrate: '5M',
    captionSafeZone: 15,
    hookWindow: 2,
  },
  'youtube-shorts': {
    aspectRatio: '9:16',
    resolution: { width: 1080, height: 1920 },
    maxDuration: 60,
    minDuration: 1,
    maxFileSize: 256 * 1024 * 1024,
    codec: 'h264',
    audioCodec: 'aac',
    fps: 30,
    videoBitrate: '5M',
    captionSafeZone: 20,
    hookWindow: 3,
  },
  'twitter': {
    aspectRatio: '16:9',
    resolution: { width: 1920, height: 1080 },
    maxDuration: 140,
    minDuration: 0.5,
    maxFileSize: 512 * 1024 * 1024,
    codec: 'h264',
    audioCodec: 'aac',
    fps: 30,
    videoBitrate: '5M',
    captionSafeZone: 0,
    hookWindow: 4,
  },
  'youtube': {
    aspectRatio: '16:9',
    resolution: { width: 1920, height: 1080 },
    maxDuration: Infinity,
    minDuration: 0,
    maxFileSize: 256 * 1024 * 1024 * 1024,
    codec: 'h264',
    audioCodec: 'aac',
    fps: 30,
    videoBitrate: '8M',
    captionSafeZone: 0,
    hookWindow: 10,
  },
  'custom': {
    aspectRatio: '16:9',
    resolution: { width: 1920, height: 1080 },
    maxDuration: Infinity,
    minDuration: 0,
    maxFileSize: Infinity,
    codec: 'h264',
    audioCodec: 'aac',
    fps: 30,
    videoBitrate: '8M',
    captionSafeZone: 0,
    hookWindow: 5,
  },
};
