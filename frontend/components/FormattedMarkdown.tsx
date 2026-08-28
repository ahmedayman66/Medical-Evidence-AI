"use client";

import React from "react";

interface FormattedMarkdownProps {
  content: string;
  className?: string;
  isArabic?: boolean;
}

export const FormattedMarkdown: React.FC<FormattedMarkdownProps> = ({
  content,
  className = "",
  isArabic = false,
}) => {
  if (!content) return null;

  // Helper to parse inline markdown (bold, italic, code) within a line
  const parseInlineMarkdown = (text: string): React.ReactNode[] => {
    // Regex for bold **text**, italic *text*, and code `text`
    const regex = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g;
    const parts = text.split(regex);

    return parts.map((part, index) => {
      if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
        const boldText = part.slice(2, -2);
        return (
          <strong
            key={index}
            className="font-bold text-[var(--text-primary)]"
          >
            {boldText}
          </strong>
        );
      }
      if (part.startsWith("*") && part.endsWith("*") && !part.startsWith("**") && part.length > 2) {
        const italicText = part.slice(1, -1);
        return (
          <em key={index} className="italic text-[var(--text-secondary)]">
            {italicText}
          </em>
        );
      }
      if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
        const codeText = part.slice(1, -1);
        return (
          <code
            key={index}
            className="px-1.5 py-0.5 rounded-md bg-[var(--bg-subtle)] border border-[var(--border-subtle)] font-mono text-xs text-blue-600 dark:text-blue-400"
          >
            {codeText}
          </code>
        );
      }
      return part;
    });
  };

  const lines = content.split("\n");

  // Auto-detect whether the content itself is in Arabic
  const isContentArabic = Boolean(content && /[\u0600-\u06FF]/.test(content));

  return (
    <div
      dir={isContentArabic ? "rtl" : "ltr"}
      className={`space-y-1.5 text-sm sm:text-[14.5px] leading-relaxed text-[var(--text-primary)] ${
        isContentArabic ? "arabic-font text-right" : "text-left"
      } ${className}`}
    >
      {lines.map((line, lineIdx) => {
        const trimmed = line.trim();

        // Empty line -> spacing
        if (!trimmed) {
          return <div key={lineIdx} className="h-2" />;
        }

        // Header 3: ### Title
        if (trimmed.startsWith("### ")) {
          return (
            <h4
              key={lineIdx}
              className="text-base font-bold text-blue-600 dark:text-blue-400 pt-2 pb-0.5 border-b border-[var(--border-subtle)]"
            >
              {parseInlineMarkdown(trimmed.slice(4))}
            </h4>
          );
        }

        // Header 2: ## Title
        if (trimmed.startsWith("## ")) {
          return (
            <h3
              key={lineIdx}
              className="text-base font-extrabold text-[var(--text-primary)] pt-3 pb-1 border-b border-[var(--border-app)]"
            >
              {parseInlineMarkdown(trimmed.slice(3))}
            </h3>
          );
        }

        // Bullet list item: • or - or *
        if (
          trimmed.startsWith("• ") ||
          trimmed.startsWith("- ") ||
          (trimmed.startsWith("* ") && !trimmed.startsWith("**"))
        ) {
          const itemText = trimmed.replace(/^[•\-*]\s+/, "");
          return (
            <div
              key={lineIdx}
              className="flex items-start gap-2 pr-1 pl-1 py-0.5"
            >
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-blue-500 mt-2 shrink-0" />
              <div className="flex-1 leading-relaxed">
                {parseInlineMarkdown(itemText)}
              </div>
            </div>
          );
        }

        // Numbered list item: 1. or 2.
        const numMatch = trimmed.match(/^(\d+)\.\s+(.*)/);
        if (numMatch) {
          return (
            <div
              key={lineIdx}
              className="flex items-start gap-2 pr-1 pl-1 py-0.5"
            >
              <span className="font-bold text-blue-600 dark:text-blue-400 text-xs shrink-0 mt-0.5 px-1.5 py-0.5 rounded bg-blue-500/10">
                {numMatch[1]}
              </span>
              <div className="flex-1 leading-relaxed">
                {parseInlineMarkdown(numMatch[2])}
              </div>
            </div>
          );
        }

        // Standard paragraph line
        return (
          <p key={lineIdx} className="leading-relaxed">
            {parseInlineMarkdown(line)}
          </p>
        );
      })}
    </div>
  );
};
