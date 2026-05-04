import { spawn, ChildProcess } from 'child_process';
import { randomUUID } from 'crypto';
import { resolve, dirname } from 'path';
import { fileURLToPath } from 'url';

interface BridgeRequest {
  id: string;
  command: string;
  params: Record<string, unknown>;
}

interface BridgeResponse {
  id: string;
  status: 'ok' | 'error';
  result?: Record<string, unknown>;
  error?: string;
}

type PendingRequest = {
  resolve: (value: BridgeResponse) => void;
  reject: (reason: Error) => void;
};

export class PythonBridge {
  private process: ChildProcess | null = null;
  private pending: Map<string, PendingRequest> = new Map();
  private buffer: string = '';
  private ready: boolean = false;
  private enginePath: string;

  constructor() {
    // Resolve path to Python engine relative to this file
    const __filename = fileURLToPath(import.meta.url);
    const __dirname = dirname(__filename);
    this.enginePath = resolve(__dirname, '..', '..', '..', 'video-engine', 'src', 'claude_video_engine');
  }

  async start(): Promise<void> {
    if (this.process) {
      return;
    }

    return new Promise<void>((resolveStart, rejectStart) => {
      const pythonCmd = process.env.PYTHON_CMD || 'python3';

      this.process = spawn(pythonCmd, ['-m', 'claude_video_engine'], {
        cwd: resolve(this.enginePath, '..'),
        stdio: ['pipe', 'pipe', 'pipe'],
        env: {
          ...process.env,
          PYTHONUNBUFFERED: '1',
          PYTHONPATH: resolve(this.enginePath, '..'),
        },
      });

      // Handle stdout (JSON responses)
      this.process.stdout!.on('data', (data: Buffer) => {
        this.buffer += data.toString();
        this.processBuffer();
      });

      // Handle stderr (logging)
      this.process.stderr!.on('data', (data: Buffer) => {
        const msg = data.toString().trim();
        if (msg) {
          console.error(`[python-engine] ${msg}`);
        }
        // Detect ready state
        if (msg.includes('Ready for commands')) {
          this.ready = true;
          resolveStart();
        }
      });

      this.process.on('error', (err) => {
        console.error(`[bridge] Process error: ${err.message}`);
        if (!this.ready) {
          rejectStart(err);
        }
      });

      this.process.on('exit', (code, signal) => {
        console.error(`[bridge] Python process exited: code=${code}, signal=${signal}`);
        this.process = null;
        this.ready = false;
        // Reject all pending requests
        for (const [id, pending] of this.pending) {
          pending.reject(new Error(`Python process exited unexpectedly (code=${code})`));
        }
        this.pending.clear();
      });

      // Timeout for startup
      setTimeout(() => {
        if (!this.ready) {
          // Try sending a ping to check if it's ready
          this.send('ping', {}).then(() => {
            this.ready = true;
            resolveStart();
          }).catch(() => {
            rejectStart(new Error('Python engine failed to start within timeout'));
          });
        }
      }, 5000);
    });
  }

  async send(command: string, params: Record<string, unknown>): Promise<Record<string, unknown>> {
    if (!this.process || !this.process.stdin) {
      throw new Error('Python bridge not started. Call start() first.');
    }

    const id = randomUUID();
    const request: BridgeRequest = { id, command, params };

    return new Promise<Record<string, unknown>>((resolve, reject) => {
      this.pending.set(id, {
        resolve: (response: BridgeResponse) => {
          if (response.status === 'ok') {
            resolve(response.result || {});
          } else {
            reject(new Error(response.error || 'Unknown error from Python engine'));
          }
        },
        reject,
      });

      const line = JSON.stringify(request) + '\n';
      this.process!.stdin!.write(line, (err) => {
        if (err) {
          this.pending.delete(id);
          reject(new Error(`Failed to write to Python stdin: ${err.message}`));
        }
      });

      // Timeout per request (2 minutes for heavy operations like AI transitions)
      setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id);
          reject(new Error(`Request ${command} timed out after 120s`));
        }
      }, 120000);
    });
  }

  private processBuffer(): void {
    const lines = this.buffer.split('\n');
    // Keep the last incomplete line in the buffer
    this.buffer = lines.pop() || '';

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;

      try {
        const response: BridgeResponse = JSON.parse(trimmed);
        const pending = this.pending.get(response.id);
        if (pending) {
          this.pending.delete(response.id);
          pending.resolve(response);
        }
      } catch (err) {
        console.error(`[bridge] Failed to parse response: ${trimmed}`);
      }
    }
  }

  async stop(): Promise<void> {
    if (this.process) {
      this.process.kill('SIGTERM');
      this.process = null;
      this.ready = false;
    }
  }

  isRunning(): boolean {
    return this.ready && this.process !== null;
  }
}
