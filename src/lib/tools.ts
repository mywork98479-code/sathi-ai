import { MemoryItem, ProviderConfig, ReminderItem } from '../types';

export function buildCompanionSystemPrompt(
  config: ProviderConfig,
  memories: MemoryItem[],
  reminders: ReminderItem[]
): string {
  const parts: string[] = [
    `Your name is ${config.companionName || 'Sathi'}.`,
    config.systemPrompt,
    `Current local date & time: ${new Date().toLocaleString()}.`,
  ];

  if (memories.length > 0) {
    parts.push(
      'Long-term memories about the user:\n' +
        memories.map((m) => `- ${m.fact}`).join('\n')
    );
  }

  const openReminders = reminders.filter((r) => !r.done);
  if (openReminders.length > 0) {
    parts.push(
      'Active user reminders:\n' +
        openReminders.map((r) => `- ${r.text}`).join('\n')
    );
  }

  const toolLines: string[] = [];
  if (config.tools.memory) {
    toolLines.push(
      '- To save an important user fact/preference, append: [TOOL:remember fact="<short fact>"]'
    );
  }
  if (config.tools.reminders) {
    toolLines.push(
      '- To add a reminder/task, append: [TOOL:remind text="<reminder text>"]'
    );
  }
  if (config.tools.webSearch) {
    toolLines.push(
      '- To look up live web info, append: [TOOL:search query="<search query>"]'
    );
  }
  if (config.tools.openUrl) {
    toolLines.push(
      '- To open a website for the user, append: [TOOL:open_url url="https://..."]'
    );
  }

  if (toolLines.length > 0) {
    parts.push(
      'Optional Jarvis Tools (use ONLY when helpful, at the end of your reply):\n' +
        toolLines.join('\n')
    );
  }

  return parts.join('\n\n');
}

export interface ToolExecutionResult {
  cleanedText: string;
  usedLabels: string[];
  newMemories: string[];
  newReminders: string[];
  searchQueries: string[];
}

export async function processAssistantTools(
  rawText: string,
  config: ProviderConfig
): Promise<ToolExecutionResult> {
  const usedLabels: string[] = [];
  const newMemories: string[] = [];
  const newReminders: string[] = [];
  const searchQueries: string[] = [];

  const regex = /\[TOOL:(remember|remind|search|open_url)\s+([^\]]+)\]/g;
  let match: RegExpExecArray | null;

  while ((match = regex.exec(rawText)) !== null) {
    const tool = match[1];
    const attrs = match[2];
    const valMatch = attrs.match(/(?:fact|text|query|url)="([^"]+)"/);
    const val = valMatch?.[1]?.trim();
    if (!val) continue;

    if (tool === 'remember' && config.tools.memory) {
      newMemories.push(val);
      usedLabels.push(`Saved memory: "${val}"`);
    } else if (tool === 'remind' && config.tools.reminders) {
      newReminders.push(val);
      usedLabels.push(`Added reminder: "${val}"`);
    } else if (tool === 'search' && config.tools.webSearch) {
      searchQueries.push(val);
      usedLabels.push(`Searched: "${val}"`);
    } else if (tool === 'open_url' && config.tools.openUrl) {
      if (/^https?:\/\//i.test(val) && typeof window !== 'undefined') {
        window.open(val, '_blank', 'noopener,noreferrer');
        usedLabels.push(`Opened: ${val}`);
      }
    }
  }

  let cleanedText = rawText.replace(regex, '').trim();

  if (searchQueries.length > 0) {
    const summaries: string[] = [];
    for (const q of searchQueries) {
      try {
        const res = await fetch('/api/web-search', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ query: q }),
        });
        const data = await res.json();
        if (data.ok && data.summary) {
          summaries.push(`Web (${q}): ${data.summary}`);
        }
      } catch {
        // ignore network error
      }
    }
    if (summaries.length > 0) {
      cleanedText = `${cleanedText}\n\n${summaries.join('\n')}`.trim();
    }
  }

  return {
    cleanedText,
    usedLabels,
    newMemories,
    newReminders,
    searchQueries,
  };
}
