import { useState } from 'react';
import { Moon, ShieldAlert, Mic, Volume2, Square, Check, X, Code2, Film, Monitor } from 'lucide-react';
import { EmotionState } from '../types';

interface SathiHarnessDrawerProps {
  memoriesCount: number;
  remindersCount: number;
  speaking: boolean;
  listening: boolean;
  dreaming: boolean;
  emotion: EmotionState;
  warmth: number;
  onEmotionChange: (e: EmotionState) => void;
  onWarmthChange: (v: number) => void;
  onToggleMic: () => void;
  onSpeakSample: () => void;
  onBargeIn: () => void;
  onDreamConsolidate: () => void;
  onMcpResult: (msg: string) => void;
}

export function SathiHarnessDrawer({
  memoriesCount,
  remindersCount,
  speaking,
  listening,
  dreaming,
  emotion,
  warmth,
  onEmotionChange,
  onWarmthChange,
  onToggleMic,
  onSpeakSample,
  onBargeIn,
  onDreamConsolidate,
  onMcpResult,
}: SathiHarnessDrawerProps) {
  const [gateThreshold, setGateThreshold] = useState(0.72);
  const [consolidatedCount, setConsolidatedCount] = useState(3);
  const [pendingApproval, setPendingApproval] = useState<{
    server: string;
    tool: string;
  } | null>(null);

  const triggerGuardedTool = async (server: string, tool: string, approved = false) => {
    try {
      const res = await fetch('/api/mcp/execute', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ server, tool, args: {}, approved }),
      });
      const data = await res.json();
      if (data.status === 'approval_required') {
        setPendingApproval({ server, tool });
        return;
      }
      setPendingApproval(null);
      onMcpResult(data.ok ? `MCP executed: ${tool}` : `MCP denied: ${tool}`);
    } catch {
      setPendingApproval({ server, tool });
    }
  };

  const triggerScaffold = async (template: string) => {
    const name = `sathi-${template.split('-')[0]}-app`;
    try {
      const res = await fetch('/api/coding/scaffold', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, template }),
      });
      const data = await res.json();
      onMcpResult(data.ok ? `Created app at ${data.app_dir}` : 'App scaffold failed');
    } catch {
      onMcpResult('Failed to reach coding service');
    }
  };

  const triggerVideo = async (engine: string) => {
    try {
      const res = await fetch('/api/video/scaffold', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ engine, title: `demo-${engine}`, topic: 'Sathi AI Demo' }),
      });
      const data = await res.json();
      onMcpResult(data.ok ? `Video (${engine}): ${data.project_dir}` : 'Video scaffold failed');
    } catch {
      onMcpResult('Failed to reach video service');
    }
  };

  const triggerScreenDryRun = async () => {
    try {
      const infoRes = await fetch('/api/screen/info');
      const info = await infoRes.json();
      const actRes = await fetch('/api/screen/action', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'move',
          x: Math.round((info.width || 1280) / 2),
          y: Math.round((info.height || 720) / 2),
          dry_run: true,
        }),
      });
      const act = await actRes.json();
      onMcpResult(`Screen (${info.active_window}): ${act.message}`);
    } catch {
      onMcpResult('Failed to reach Screen Agent');
    }
  };

  return (
    <div className="sathi-drawer">
      <div className="sathi-row">
        <div className="sathi-controls">
          <button
            type="button"
            className={`btn small ${listening ? 'danger' : 'secondary'}`}
            onClick={onToggleMic}
          >
            <Mic size={13} /> {listening ? 'Listening' : 'Mic'}
          </button>
          <button
            type="button"
            className={`btn small ${speaking ? 'primary' : 'secondary'}`}
            onClick={onSpeakSample}
          >
            <Volume2 size={13} /> Speak
          </button>
          <button
            type="button"
            className="btn small ghost"
            onClick={onBargeIn}
          >
            <Square size={13} /> Barge-In
          </button>
          <button
            type="button"
            className={`btn small ${dreaming ? 'primary' : 'secondary'}`}
            onClick={() => {
              setConsolidatedCount((c) => c + 1);
              onDreamConsolidate();
            }}
          >
            <Moon size={13} /> Dream
          </button>
        </div>

        <div className="sathi-counters">
          <span>Working: {remindersCount}</span>
          <span>Episodic: {memoriesCount}</span>
          <span>Consolidated: {consolidatedCount}</span>
        </div>
      </div>

      <div className="sathi-row">
        <label className="sathi-slider">
          <span>Gate: {gateThreshold.toFixed(2)}</span>
          <input
            type="range"
            min="0.1"
            max="0.95"
            step="0.05"
            value={gateThreshold}
            onChange={(e) => setGateThreshold(Number(e.target.value))}
          />
        </label>
        <label className="sathi-slider">
          <span>Mood: {Math.round(warmth * 100)}%</span>
          <input
            type="range"
            min="0"
            max="1"
            step="0.05"
            value={warmth}
            onChange={(e) => onWarmthChange(Number(e.target.value))}
          />
        </label>
        <label className="sathi-slider">
          <span>Emotion:</span>
          <select
            className="emotion-select"
            value={emotion}
            onChange={(e) => onEmotionChange(e.target.value as EmotionState)}
          >
            {(['caring', 'happy', 'playful', 'excited', 'focused', 'empathy', 'neutral'] as EmotionState[]).map(
              (em) => (
                <option key={em} value={em}>
                  {em}
                </option>
              )
            )}
          </select>
        </label>
        <div className="sathi-mcp-btns">
          <button
            type="button"
            className="btn small secondary"
            onClick={() => triggerScaffold('html-tailwind')}
          >
            <Code2 size={13} /> Build Web App
          </button>
          <button
            type="button"
            className="btn small secondary"
            onClick={() => triggerScaffold('python-fastapi')}
          >
            <Code2 size={13} /> Build FastAPI
          </button>
          <button
            type="button"
            className="btn small ghost"
            onClick={() => triggerGuardedTool('filesystem', 'shell')}
          >
            <ShieldAlert size={13} /> Shell Guard
          </button>
          <button
            type="button"
            className="btn small ghost"
            onClick={() => triggerGuardedTool('mail', 'send_email')}
          >
            <ShieldAlert size={13} /> Email Guard
          </button>
          <button type="button" className="btn small secondary" onClick={() => triggerVideo('hyperframes')}>
            <Film size={13} /> HyperFrames
          </button>
          <button type="button" className="btn small secondary" onClick={() => triggerVideo('remotion')}>
            <Film size={13} /> Remotion
          </button>
          <button type="button" className="btn small secondary" onClick={() => triggerVideo('manim')}>
            <Film size={13} /> Manim
          </button>
          <button type="button" className="btn small secondary" onClick={() => triggerVideo('moneyprinter')}>
            <Film size={13} /> MoneyPrinter
          </button>
          <button type="button" className="btn small secondary" onClick={triggerScreenDryRun}>
            <Monitor size={13} /> Screen Dry-Run
          </button>
        </div>
      </div>

      {pendingApproval && (
        <div className="approval-banner">
          <span>
            MCP Guard: Approve <strong>{pendingApproval.tool}</strong> on{' '}
            <code>{pendingApproval.server}</code>?
          </span>
          <div className="approval-actions">
            <button
              type="button"
              className="btn primary small"
              onClick={() =>
                triggerGuardedTool(pendingApproval.server, pendingApproval.tool, true)
              }
            >
              <Check size={13} /> Approve
            </button>
            <button
              type="button"
              className="btn ghost small"
              onClick={() => {
                setPendingApproval(null);
                onMcpResult('Guarded action denied by user.');
              }}
            >
              <X size={13} /> Deny
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
