"use client";

import React, { useState } from "react";
import {
  ChevronDown,
  ChevronUp,
  MessageSquare,
  PanelLeftClose,
  Pencil,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import { DeleteChatModal } from "./DeleteChatModal";
import { RenameChatModal } from "./RenameChatModal";

export interface ConversationThread {
  id: string;
  title: string;
  createdAt?: string;
  updatedAt?: string;
  messageCount?: number;
}

interface ChatSidebarProps {
  isOpen: boolean;
  onToggleOpen: () => void;
  conversations: ConversationThread[];
  activeConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
  onDeleteConversation: (id: string) => void;
  onRenameConversation: (id: string, newTitle: string) => void;
  isArabic: boolean;
}

const INITIAL_DISPLAY_LIMIT = 8;

export const ChatSidebar: React.FC<ChatSidebarProps> = ({
  isOpen,
  onToggleOpen,
  conversations,
  activeConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  onRenameConversation,
  isArabic,
}) => {
  const [deleteTarget, setDeleteTarget] = useState<{ id: string; title: string } | null>(null);
  const [renameTarget, setRenameTarget] = useState<{ id: string; title: string } | null>(null);
  const [isExpandedAll, setIsExpandedAll] = useState<boolean>(false);
  const [searchQuery, setSearchQuery] = useState<string>("");

  const handleTrashClick = (c: ConversationThread, e: React.MouseEvent) => {
    e.stopPropagation();
    setDeleteTarget({ id: c.id, title: c.title });
  };

  const handleRenameClick = (c: ConversationThread, e: React.MouseEvent) => {
    e.stopPropagation();
    setRenameTarget({ id: c.id, title: c.title });
  };

  const filteredConversations = conversations.filter((c) =>
    c.title.toLowerCase().includes(searchQuery.toLowerCase().trim())
  );

  const displayedConversations = isExpandedAll || searchQuery.trim() !== ""
    ? filteredConversations
    : filteredConversations.slice(0, INITIAL_DISPLAY_LIMIT);

  const remainingCount = filteredConversations.length - INITIAL_DISPLAY_LIMIT;

  return (
    <>
      {/* Mobile Backdrop Overlay */}
      {isOpen && (
        <div
          onClick={onToggleOpen}
          className="fixed inset-0 z-40 bg-black/50 md:hidden backdrop-blur-xs transition-opacity"
        />
      )}

      {/* Main Sidebar Container */}
      <aside
        className={`fixed md:static inset-y-0 left-0 rtl:right-0 rtl:left-auto z-40 flex flex-col w-64 max-w-[280px] h-[calc(100vh-4rem)] bg-[var(--bg-surface)] border-r border-[var(--border-app)] rtl:border-l rtl:border-r-0 transition-all duration-200 ease-in-out ${
          isOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0 md:w-0 md:border-none md:overflow-hidden"
        }`}
      >
        {/* Top Header */}
        <div className="p-3.5 flex items-center justify-between border-b border-[var(--border-subtle)] shrink-0">
          <div className="flex items-center gap-2">
            <MessageSquare className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <span className="font-bold text-xs uppercase tracking-wider text-[var(--text-secondary)]">
              {isArabic ? "سجل الاستشارات" : "Consultations"}
            </span>
          </div>

          <button
            onClick={onToggleOpen}
            className="p-1 rounded-lg text-[var(--text-muted)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)] transition"
            title="Collapse Sidebar"
          >
            <PanelLeftClose className="w-4 h-4" />
          </button>
        </div>

        {/* Action Button: New Consultation */}
        <div className="p-3 shrink-0">
          <button
            onClick={onNewConversation}
            className="w-full clinical-btn-primary py-2.5 px-3 text-xs font-semibold flex items-center justify-center gap-2 shadow-xs hover:shadow-md transition"
          >
            <Plus className="w-4 h-4" />
            <span>{isArabic ? "استشارة سريرية جديدة" : "New Consultation"}</span>
          </button>
        </div>

        {/* Search Input Filter */}
        <div className="px-3 pb-2 shrink-0">
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute top-2.5 left-2.5 text-[var(--text-muted)] rtl:right-2.5 rtl:left-auto" />
            <input
              type="text"
              placeholder={isArabic ? "بحث في المحادثات..." : "Search consultations..."}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full text-xs py-1.5 pl-8 pr-2.5 rtl:pr-8 rtl:pl-2.5 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-subtle)] text-[var(--text-primary)] focus:bg-[var(--bg-surface)] focus:border-blue-500 focus:outline-none transition"
            />
          </div>
        </div>

        {/* Scrollable Conversations List */}
        <div className="flex-1 overflow-y-auto px-2 space-y-1 divide-y divide-transparent">
          {filteredConversations.length === 0 ? (
            <div className="p-6 text-center text-xs text-[var(--text-muted)] space-y-1">
              <p>{isArabic ? "لا توجد استشارات سابقة" : "No consultations yet"}</p>
            </div>
          ) : (
            displayedConversations.map((c) => {
              const isActive = c.id === activeConversationId;

              return (
                <div
                  key={c.id}
                  onClick={() => onSelectConversation(c.id)}
                  className={`group relative flex items-center justify-between p-2 rounded-xl text-xs font-medium cursor-pointer transition-all ${
                    isActive
                      ? "bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 font-semibold border border-blue-200 dark:border-blue-800/60 shadow-2xs"
                      : "text-[var(--text-secondary)] hover:bg-[var(--bg-subtle)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  {/* Title */}
                  <span className="truncate pr-2 rtl:pr-0 rtl:pl-2 text-left rtl:text-right flex-1">
                    {c.title}
                  </span>

                  {/* Action Icons (Rename & Delete) */}
                  <div className="opacity-0 group-hover:opacity-100 flex items-center gap-0.5 shrink-0 transition">
                    <button
                      onClick={(e) => handleRenameClick(c, e)}
                      className="p-1 rounded-md text-[var(--text-muted)] hover:text-blue-600 hover:bg-blue-500/10 transition"
                      title={isArabic ? "تعديل الاسم" : "Rename"}
                    >
                      <Pencil className="w-3.5 h-3.5" />
                    </button>
                    <button
                      onClick={(e) => handleTrashClick(c, e)}
                      className="p-1 rounded-md text-[var(--text-muted)] hover:text-red-500 hover:bg-red-500/10 transition"
                      title={isArabic ? "حذف المحادثة" : "Delete Thread"}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              );
            })
          )}

          {/* Expand/Collapse Button */}
          {filteredConversations.length > INITIAL_DISPLAY_LIMIT && searchQuery.trim() === "" && (
            <button
              onClick={() => setIsExpandedAll(!isExpandedAll)}
              className="w-full py-2 px-3 text-[11px] font-medium text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] rounded-lg transition flex items-center justify-center gap-1"
            >
              {isExpandedAll ? (
                <>
                  <ChevronUp className="w-3.5 h-3.5" />
                  <span>{isArabic ? "عرض أقل" : "Show Less"}</span>
                </>
              ) : (
                <>
                  <ChevronDown className="w-3.5 h-3.5" />
                  <span>{isArabic ? `عرض المزيد (+${remainingCount})` : `Show More (+${remainingCount})`}</span>
                </>
              )}
            </button>
          )}
        </div>
      </aside>

      {/* Centered Delete Confirmation Alert Modal */}
      {deleteTarget && (
        <DeleteChatModal
          isOpen={true}
          onClose={() => setDeleteTarget(null)}
          onConfirm={() => {
            onDeleteConversation(deleteTarget.id);
            setDeleteTarget(null);
          }}
          chatTitle={deleteTarget.title}
          isArabic={isArabic}
        />
      )}

      {/* Centered Rename Consultation Alert Modal */}
      {renameTarget && (
        <RenameChatModal
          isOpen={true}
          onClose={() => setRenameTarget(null)}
          onConfirm={(newTitle) => {
            onRenameConversation(renameTarget.id, newTitle);
            setRenameTarget(null);
          }}
          currentTitle={renameTarget.title}
          isArabic={isArabic}
        />
      )}
    </>
  );
};
