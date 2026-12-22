"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

type MiraMarkdownProps = {
  content: string;
};

function safeUrl(url: string): string {
  if (/^(https?:|mailto:|\/|#)/i.test(url)) return url;
  return "";
}

export function MiraMarkdown({ content }: MiraMarkdownProps) {
  return (
    <div className="mira-markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]} urlTransform={safeUrl}>
        {content}
      </ReactMarkdown>
    </div>
  );
}
