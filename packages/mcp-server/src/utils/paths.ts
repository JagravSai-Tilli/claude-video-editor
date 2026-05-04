import { resolve, join } from 'path';
import { existsSync, mkdirSync } from 'fs';

export function resolveWorkspacePath(...segments: string[]): string {
  return resolve(join(...segments));
}

export function ensureDir(dirPath: string): string {
  if (!existsSync(dirPath)) {
    mkdirSync(dirPath, { recursive: true });
  }
  return dirPath;
}

export function getProjectWorkspace(basePath: string, projectName: string, projectId: string): string {
  const safeName = projectName.replace(/[^a-zA-Z0-9-_]/g, '-').toLowerCase();
  return join(basePath, `${safeName}-${projectId}`);
}

export function getDefaultWorkspaceBase(): string {
  return resolve(process.env.CLAUDE_VIDEO_WORKSPACE || join(process.env.HOME || '/tmp', 'claude-video-editor-projects'));
}
