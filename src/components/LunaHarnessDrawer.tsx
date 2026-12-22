import { useState } from 'react';
import { Moon, ShieldAlert, Mic, Volume2, Square, Check, X } from 'lucide-react';

interface LunaHarnessDrawerProps {
  memoriesCount: number;
  remindersCount: number;
  speaking: boolean;
  listening: boolean;
  dreaming: boolean;
  warmth: number;
  onWarmthChange: (v: number) => void;
  onToggleMic: () => void;
  onSpeakSample: () => void;
  onBargeIn: () => void;
  onDreamConsolidate: () => void;
  onMcpResult: (msg: string) => void;
}

export function LunaHarnessDrawer({
  memoriesCount,
  remindersCount,
  speaking,
  listening,
  dreaming,
  warmth,
  onWarmthChange,
  onToggleMic,
  onSpeakSample,
  onBargeIn,
  onDreamConsolidate,
  onMcpResult,
}: LunaHarnessDrawerProps) {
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

  return (
    <div className="luna-drawer">
      <div className="luna-row">
        <div className="luna-controls">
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

        <div className="luna-counters">
          <span>Working: {remindersCount}</span>
          <span>Episodic: {memoriesCount}</span>
          <span>Consolidated: {consolidatedCount}</span>
        </div>
      </div>

      <div className="luna-row">
        <label className="luna-slider">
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
        <label className="luna-slider">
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
        <div className="luna-mcp-btns">
          <button
            type="button"
            className="btn small ghost"
            onClick={() => triggerGuardedTool('filesystem', 'shell')}
          >
            <ShieldAlert size={13} /> Test Shell Guard
          </button>
          <button
            type="button"
            className="btn small ghost"
            onClick={() => triggerGuardedTool('mail', 'send_email')}
          >
            <ShieldAlert size={13} /> Test Email Guard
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
