interface AvatarStageProps {
  name: string;
  avatarDataUrl: string;
  speaking: boolean;
  listening: boolean;
  thinking: boolean;
  personaLabel: string;
  onStopSpeaking: () => void;
}

export function AvatarStage({
  name,
  avatarDataUrl,
  speaking,
  listening,
  thinking,
  personaLabel,
  onStopSpeaking,
}: AvatarStageProps) {
  const statusText = listening
    ? 'Sun rahi hoon... (Listening)'
    : speaking
      ? 'Bol rahi hoon... (Tap to interrupt)'
      : thinking
        ? 'Soch rahi hoon...'
        : 'Online · Ready';

  return (
    <div className="avatar-stage">
      <div
        className={`avatar-ring ${speaking ? 'speaking' : ''} ${listening ? 'listening' : ''} ${thinking ? 'thinking' : ''}`}
        onClick={() => {
          if (speaking) onStopSpeaking();
        }}
        title={speaking ? 'Tap to interrupt (barge-in)' : name}
      >
        <img src={avatarDataUrl} alt={`${name} avatar`} className="avatar-img" />
        <span className="avatar-pulse" aria-hidden="true" />
      </div>

      <div className="avatar-meta">
        <div className="avatar-title-row">
          <span className="avatar-name">{name}</span>
          <span className="persona-pill">{personaLabel}</span>
        </div>
        <div className="avatar-status">
          <span className={`dot ${speaking ? 'speaking' : listening ? 'listening' : 'idle'}`} />
          <span>{statusText}</span>
        </div>
        {speaking && (
          <div className="waveform" aria-hidden="true">
            <span />
            <span />
            <span />
            <span />
            <span />
          </div>
        )}
      </div>
    </div>
  );
}
