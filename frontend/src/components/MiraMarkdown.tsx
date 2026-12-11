"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type MiraMarkdownProps = {
  content: string;
};

export function MiraMarkdown({ content }: MiraMarkdownProps) {
  return (
    <div className="mira-markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
    </div>
  );
}