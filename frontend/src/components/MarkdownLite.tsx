import React from 'react';

export const MarkdownLite: React.FC<{ content: string }> = ({ content }) => {
  const lines = content.split('\n');
  return (
    <div className="space-y-1.5 text-sm leading-relaxed">
      {lines.map((line, i) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={i} className="h-1" />;

        const isBullet = trimmed.startsWith('- ') || trimmed.startsWith('* ');
        const isNumbered = /^\d+\.\s+/.test(trimmed);
        const text = isBullet
          ? trimmed.slice(2)
          : isNumbered
          ? trimmed.replace(/^\d+\.\s+/, '')
          : trimmed;

        const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g).map((seg, idx) => {
          if (seg.startsWith('**') && seg.endsWith('**')) {
            return (
              <strong key={idx} className="font-semibold">
                {seg.slice(2, -2)}
              </strong>
            );
          }
          if (seg.startsWith('`') && seg.endsWith('`')) {
            return (
              <code key={idx} className="rounded bg-slate-100 px-1 py-0.5 text-xs font-mono text-medical-700">
                {seg.slice(1, -1)}
              </code>
            );
          }
          if (seg.startsWith('*') && seg.endsWith('*') && seg.length > 2) {
            return <em key={idx}>{seg.slice(1, -1)}</em>;
          }
          return <React.Fragment key={idx}>{seg}</React.Fragment>;
        });

        if (isBullet) {
          return (
            <div key={i} className="flex items-start gap-2 pl-1">
              <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-medical-600" />
              <span>{parts}</span>
            </div>
          );
        }
        if (isNumbered) {
          const num = trimmed.match(/^(\d+)\./)?.[1];
          return (
            <div key={i} className="flex items-start gap-2 pl-1">
              <span className="font-semibold text-medical-700 shrink-0">{num}.</span>
              <span>{parts}</span>
            </div>
          );
        }
        return <p key={i}>{parts}</p>;
      })}
    </div>
  );
};
