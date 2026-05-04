import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js';
import { PythonBridge } from '../engine/bridge.js';
import { ReviewEditSchema } from '../utils/validation.js';

export function registerReviewTools(server: McpServer, bridge: PythonBridge): void {
  server.tool(
    'review_edit',
    'Run a 5-dimension quality review on a rendered video. Scores: pacing (scene timing, hook), visual consistency (exposure, color), audio quality (levels, clipping, silence), composition (text placement, safe zones), and platform compliance (resolution, duration, file size). Each dimension scored 1-10. Overall must be >= 8.0 to pass. Use after render_preview to decide if edits need refinement.',
    ReviewEditSchema.shape,
    async (params) => {
      const result = await bridge.send('review_edit', params) as Record<string, unknown>;

      // Format a human-readable summary
      const scores = result as {
        pacing: { score: number };
        visual: { score: number };
        audio: { score: number };
        composition: { score: number };
        compliance: { score: number };
        overall: number;
        passed: boolean;
      };

      const passSymbol = (score: number) => score >= 8.0 ? '✓' : '✗';

      const summary = [
        `Quality Review Results:`,
        `  Pacing:      ${scores.pacing.score}/10 ${passSymbol(scores.pacing.score)}`,
        `  Visual:      ${scores.visual.score}/10 ${passSymbol(scores.visual.score)}`,
        `  Audio:       ${scores.audio.score}/10 ${passSymbol(scores.audio.score)}`,
        `  Composition: ${scores.composition.score}/10 ${passSymbol(scores.composition.score)}`,
        `  Compliance:  ${scores.compliance.score}/10 ${passSymbol(scores.compliance.score)}`,
        `  ────────────────────`,
        `  Overall:     ${scores.overall}/10 ${scores.passed ? 'PASS ✓' : 'FAIL ✗'}`,
      ].join('\n');

      return {
        content: [
          {
            type: 'text' as const,
            text: summary + '\n\nDetailed breakdown:\n' + JSON.stringify(result, null, 2),
          },
        ],
      };
    }
  );
}
