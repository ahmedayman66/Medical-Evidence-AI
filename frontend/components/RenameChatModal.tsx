"use client";

import React, { useEffect, useState } from "react";
import { Check, Pencil, X } from "lucide-react";

interface RenameChatModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: (newTitle: string) => void;
  currentTitle: string;
  isArabic: boolean;
}

export const RenameChatModal: React.FC<RenameChatModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  currentTitle,
  isArabic,
}) => {
  const [title, setTitle] = useState<string>(currentTitle);

  useEffect(() => {
    setTitle(currentTitle);
  }, [currentTitle, isOpen]);

  if (!isOpen) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = title.trim();
    if (trimmed && trimmed.length > 0) {
      onConfirm(trimmed);
      onClose();
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-xs animate-fadeIn">
      <div
        dir={isArabic ? "rtl" : "ltr"}
        className="relative w-full max-w-md bg-[var(--bg-surface)] border border-[var(--border-app)] rounded-2xl shadow-2xl p-6 space-y-5 animate-fadeIn"
      >
        {/* Header with Edit Icon */}
        <div className="flex items-start gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-blue-600/10 text-blue-600 dark:text-blue-400 flex items-center justify-center shrink-0 border border-blue-500/20">
            <Pencil className="w-5 h-5" />
          </div>
          <div className="space-y-1 flex-1">
            <h3 className="text-base font-bold text-[var(--text-primary)]">
              {isArabic ? "تعديل عنوان الاستشارة" : "Rename Consultation"}
            </h3>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              {isArabic
                ? "أدخل الاسم الجديد لتمييز هذه المحادثة في سجلك السريري:"
                : "Enter a new title to identify this consultation in your history:"}
            </p>
          </div>
        </div>

        {/* Input Form */}
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1">
            <input
              type="text"
              required
              autoFocus
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder={isArabic ? "عنوان المحادثة..." : "Consultation title..."}
              className="w-full clinical-input px-3.5 py-2.5 text-xs font-semibold"
            />
          </div>

          {/* Action Buttons (Cancel / Save) */}
          <div className="flex items-center justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-xl text-xs font-semibold bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition"
            >
              {isArabic ? "إلغاء" : "Cancel"}
            </button>

            <button
              type="submit"
              disabled={!title.trim()}
              className="px-4 py-2 rounded-xl text-xs font-semibold bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white transition flex items-center gap-1.5 shadow-sm"
            >
              <Check className="w-3.5 h-3.5" />
              <span>{isArabic ? "حفظ التعديل" : "Save Changes"}</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
