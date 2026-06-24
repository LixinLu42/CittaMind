"use client";

import { Fragment, useState, type ReactNode } from "react";
import { Check, Clipboard } from "lucide-react";

const inlinePattern = /(!?\[[^\]]+\]\([^)]+\)|`[^`]+`|\*\*[^*]+\*\*)/g;

function renderInline(text: string): ReactNode[] {
  return text.split(inlinePattern).filter(Boolean).map((part, index) => {
    const image = part.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
    if (image) {
      return <img className="markdown-image" src={image[2]} alt={image[1]} key={index} />;
    }
    const link = part.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
    if (link) {
      return (
        <a href={link[2]} target="_blank" rel="noreferrer" key={index}>
          {link[1]}
        </a>
      );
    }
    if (part.startsWith("`") && part.endsWith("`")) return <code key={index}>{part.slice(1, -1)}</code>;
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={index}>{part.slice(2, -2)}</strong>;
    return <Fragment key={index}>{part}</Fragment>;
  });
}

function renderTextBlock(block: string, key: number) {
  const lines = block.split("\n");
  const rendered: ReactNode[] = [];
  let list: string[] = [];

  const flushList = () => {
    if (!list.length) return;
    rendered.push(
      <ul key={`list-${rendered.length}`}>
        {list.map((item, index) => <li key={index}>{renderInline(item)}</li>)}
      </ul>
    );
    list = [];
  };

  lines.forEach((line, index) => {
    const listItem = line.match(/^[-*]\s+(.+)/);
    if (listItem) {
      list.push(listItem[1]);
      return;
    }
    flushList();
    if (!line.trim()) return;
    const heading = line.match(/^(#{1,3})\s+(.+)/);
    if (heading) {
      const Tag = `h${heading[1].length + 1}` as "h2" | "h3" | "h4";
      rendered.push(<Tag key={index}>{renderInline(heading[2])}</Tag>);
    } else if (line.startsWith("> ")) {
      rendered.push(<blockquote key={index}>{renderInline(line.slice(2))}</blockquote>);
    } else {
      rendered.push(<p key={index}>{renderInline(line)}</p>);
    }
  });
  flushList();
  return <Fragment key={key}>{rendered}</Fragment>;
}

export function MarkdownContent({ content }: { content: string }) {
  const parts: ReactNode[] = [];
  const pattern = /```([\w.+-]*)\n([\s\S]*?)(?:```|$)/g;
  let cursor = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(content)) !== null) {
    if (match.index > cursor) parts.push(renderTextBlock(content.slice(cursor, match.index), parts.length));
    parts.push(<CodeBlock code={match[2].replace(/\n$/, "")} language={match[1]} key={`code-${parts.length}`} />);
    cursor = pattern.lastIndex;
  }
  if (cursor < content.length) parts.push(renderTextBlock(content.slice(cursor), parts.length));
  return <div className="markdown-content">{parts}</div>;
}

function CodeBlock({ code, language }: { code: string; language: string }) {
  const [copied, setCopied] = useState(false);

  const copyCode = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1200);
  };

  return (
    <div className="code-block">
      <div className="code-block-header">
        {language ? <span className="code-language">{language}</span> : <span />}
        <button className="code-copy-button" type="button" onClick={() => void copyCode()} title={copied ? "Copied" : "Copy code"}>
          {copied ? <Check size={14} /> : <Clipboard size={14} />}
          <span>{copied ? "Copied" : "Copy"}</span>
        </button>
      </div>
      <pre><code>{code}</code></pre>
    </div>
  );
}
