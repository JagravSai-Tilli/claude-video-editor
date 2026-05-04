export interface ClipReference {
  id: string;
  assetId: string;
  sourceStart: number;  // seconds into the original asset
  sourceEnd: number;    // seconds into the original asset
  timelineStart: number; // where this clip sits on the timeline
  duration: number;
  speed: number;
  filters: FilterEffect[];
  colorGrade?: ColorGrade;
}

export interface FilterEffect {
  type: 'blur' | 'sharpen' | 'vignette' | 'grayscale';
  intensity: number; // 0-1
}

export interface ColorGrade {
  brightness: number;   // -100 to 100
  contrast: number;     // -100 to 100
  saturation: number;   // -100 to 100
  temperature: number;  // -100 to 100 (negative=cool, positive=warm)
}

export interface TextOverlay {
  id: string;
  text: string;
  font: string;
  size: number;
  color: string;
  backgroundColor?: string;
  position: { x: number; y: number }; // 0-1 normalized
  timeRange: { start: number; end: number };
  animation?: 'none' | 'fade' | 'slide-up' | 'slide-down' | 'scale';
}

export interface Transition {
  id: string;
  type: 'cut' | 'crossfade' | 'fade-to-black' | 'fade-from-black' | 'wipe' | 'ai-morph';
  duration: number;     // seconds
  clipBeforeId: string;
  clipAfterId: string;
  aiTransitionAssetId?: string; // for ai-morph type
}

export interface AudioTrackItem {
  id: string;
  assetId: string;
  sourceStart: number;
  sourceEnd: number;
  timelineStart: number;
  duration: number;
  volume: number;       // 0-1
  fadeIn: number;       // seconds
  fadeOut: number;      // seconds
  muted: boolean;
  ducking: boolean;     // auto-duck when speech detected
}

export interface CaptionItem {
  id: string;
  text: string;
  startTime: number;
  endTime: number;
  words?: CaptionWord[];
  style: CaptionStyle;
}

export interface CaptionWord {
  word: string;
  startTime: number;
  endTime: number;
}

export interface CaptionStyle {
  font: string;
  size: number;
  color: string;
  backgroundColor: string;
  position: 'top' | 'center' | 'bottom';
  animation: 'none' | 'fade' | 'word-highlight';
}

export interface Track {
  id: string;
  type: 'video' | 'audio' | 'text' | 'caption';
  items: (ClipReference | AudioTrackItem | TextOverlay | CaptionItem)[];
}

export interface Timeline {
  duration: number;
  tracks: Track[];
  transitions: Transition[];
}
