"use client";

import React from "react";
import { AlertTriangle, Trash2, X } from "lucide-react";

interface DeleteChatModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  chatTitle: string;
  isArabic: boolean;
}

export const DeleteChatModal: React.FC<DeleteChatModalProps> = ({
  isOpen,
  onClose,
  onConfirm,
  chatTitle,
  isArabic,
}) => {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-xs animate-fadeIn">
      <div className="relative w-full max-w-md bg-[var(--bg-surface)] border border-[var(--border-app)] rounded-2xl shadow-2xl p-6 space-y-5">
        {/* Header with Warning Icon */}
        <div className="flex items-start gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400 flex items-center justify-center shrink-0">
            <Trash2 className="w-5 h-5" />
          </div>
          <div className="space-y-1">
            <h3 className="text-base font-bold text-[var(--text-primary)]">
              {isArabic ? "حذف هذه الاستشارة؟" : "Delete chat?"}
            </h3>
            <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
              {isArabic
                ? `سيتم حذف المحادثة "${chatTitle}" نهائياً من سجلك. لا يمكن التراجع عن هذا الإجراء.`
                : `This will delete "${chatTitle}". This action cannot be undone.`}
            </p>
          </div>
        </div>

        {/* Action Buttons (Cancel / Delete) */}
        <div className="flex items-center justify-end gap-2.5 pt-2">
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 rounded-xl text-xs font-semibold bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition"
          >
            {isArabic ? "إلغاء" : "Cancel"}
          </button>

          <button
            type="button"
            onClick={() => {
              onConfirm();
              onClose();
            }}
            className="px-4 py-2 rounded-xl text-xs font-semibold bg-rose-600 hover:bg-rose-700 text-white transition flex items-center gap-1.5 shadow-sm"
          >
            <Trash2 className="w-3.5 h-3.5" />
            <span>{isArabic ? "حذف نهائي" : "Delete"}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
