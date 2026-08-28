"use client";

import React, { useEffect, useRef, useState } from "react";
import { Header, NavTab } from "../components/Header";
import { ChatSidebar, ConversationThread } from "../components/ChatSidebar";
import { ChatMessage, ChatWorkspace } from "../components/ChatWorkspace";
import { EvidenceDrawer } from "../components/EvidenceDrawer";
import { VignetteAnalyzer } from "../components/VignetteAnalyzer";
import { GuidelineExplorer } from "../components/GuidelineExplorer";
import { AuditReportModal } from "../components/AuditReportModal";
import { LandingHero } from "../components/LandingHero";
import { AdminDashboard } from "../components/AdminDashboard";
import { DeveloperApiModal } from "../components/DeveloperApiModal";
import {
  createUserConversation,
  deleteUserConversation,
  fetchUserConversations,
  queryMedicalEvidence,
  queryMedicalEvidenceStream,
  saveConversationMessage,
  updateConversationTitle,
} from "../lib/api";
import { Citation, QueryResponse } from "../types";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<NavTab>("query");
  const [isArabic, setIsArabic] = useState<boolean>(false);
  const [isDarkMode, setIsDarkMode] = useState<boolean>(true);
  const [isSidebarOpen, setIsSidebarOpen] = useState<boolean>(true);

  // User & Auth State
  const [currentUser, setCurrentUser] = useState<any | null>(null);
  const [authToken, setAuthToken] = useState<string | null>(null);

  // Multi-Turn Conversations State
  const [conversations, setConversations] = useState<ConversationThread[]>([]);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [messagesMap, setMessagesMap] = useState<Record<string, ChatMessage[]>>({});

  // Active Query & Streaming State
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [loadingConvId, setLoadingConvId] = useState<string | null>(null);
  const [loadingStage, setLoadingStage] = useState<string>("");

  // Slide-over Evidence Drawer State
  const [isDrawerOpen, setIsDrawerOpen] = useState<boolean>(false);
  const [selectedCitationId, setSelectedCitationId] = useState<string | null>(null);
  const [selectedCitationMeta, setSelectedCitationMeta] = useState<Citation | null>(null);

  // Modals
  const [isReportModalOpen, setIsReportModalOpen] = useState<boolean>(false);
  const [reportTargetResponse, setReportTargetResponse] = useState<QueryResponse | null>(null);
  const [reportTargetQuery, setReportTargetQuery] = useState<string>("");
  const [isApiModalOpen, setIsApiModalOpen] = useState<boolean>(false);

  const abortControllerRef = useRef<AbortController | null>(null);

  // Sync dark mode class
  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  }, [isDarkMode]);

  // Sync Language and RTL direction on html
  useEffect(() => {
    if (isArabic) {
      document.documentElement.setAttribute("dir", "rtl");
      document.documentElement.setAttribute("lang", "ar");
    } else {
      document.documentElement.setAttribute("dir", "ltr");
      document.documentElement.setAttribute("lang", "en");
    }
  }, [isArabic]);

  // Load Auth, Language & Theme on Mount
  useEffect(() => {
    try {
      const savedLang = localStorage.getItem("med_lang");
      if (savedLang) {
        setIsArabic(savedLang === "ar");
      } else {
        setIsArabic(true);
        localStorage.setItem("med_lang", "ar");
      }

      const savedTheme = localStorage.getItem("med_theme");
      if (savedTheme) {
        setIsDarkMode(savedTheme === "dark");
      }

      const savedUser = localStorage.getItem("med_auth_user");
      const savedToken = localStorage.getItem("med_auth_token");
      if (savedUser && savedToken) {
        const userObj = JSON.parse(savedUser);
        setCurrentUser(userObj);
        setAuthToken(savedToken);
        loadUserConversations(savedToken);
      }
    } catch {
      // Guest mode
    }
  }, []);

  const loadUserConversations = async (token: string) => {
    try {
      const dbThreads = await fetchUserConversations(token);
      if (dbThreads && dbThreads.length > 0) {
        const formattedThreads: ConversationThread[] = dbThreads.map((t) => ({
          id: t.id,
          title: t.title,
          updatedAt: t.updated_at || new Date().toISOString(),
          messageCount: t.message_count || 0,
        }));
        setConversations(formattedThreads);
        setActiveConversationId(formattedThreads[0].id);
      } else {
        setConversations([]);
        setActiveConversationId(null);
      }
    } catch (err) {
      console.warn("Could not sync DB conversations:", err);
      setConversations([]);
      setActiveConversationId(null);
    }
  };

  const handleAuthSuccess = async (user: any, token: string) => {
    setCurrentUser(user);
    setAuthToken(token);
    localStorage.setItem("med_auth_user", JSON.stringify(user));
    localStorage.setItem("med_auth_token", token);
    setActiveTab("query");
    loadUserConversations(token);
  };

  const handleLogout = () => {
    setCurrentUser(null);
    setAuthToken(null);
    localStorage.removeItem("med_auth_user");
    localStorage.removeItem("med_auth_token");
    setConversations([]);
    setMessagesMap({});
    setActiveConversationId(null);
  };

  // Clicking New Consultation resets active view to clean empty prompt (no ghost DB record!)
  const handleNewConversationClick = () => {
    setActiveConversationId(null);
  };

  const handleDeleteConversation = (id: string) => {
    setConversations((prev) => prev.filter((c) => c.id !== id));
    setMessagesMap((prev) => {
      const next = { ...prev };
      delete next[id];
      return next;
    });
    if (activeConversationId === id) {
      const remaining = conversations.filter((c) => c.id !== id);
      if (remaining.length > 0) {
        setActiveConversationId(remaining[0].id);
      } else {
        setActiveConversationId(null);
      }
    }
    if (authToken) {
      deleteUserConversation(id, authToken).catch(() => {});
    }
  };

  const handleRenameConversation = (id: string, newTitle: string) => {
    setConversations((prev) =>
      prev.map((c) => (c.id === id ? { ...c, title: newTitle } : c))
    );
    if (authToken) {
      updateConversationTitle(id, newTitle, authToken).catch(() => {});
    }
  };

  const handleSendMessage = async (queryText: string, useStreaming: boolean = true) => {
    const cleanText = queryText.trim();
    if (!cleanText || isLoading) return;

    let convId = activeConversationId;
    let isBrandNew = false;

    // If no active conversation or switching from empty state, create thread lazily on first send
    if (!convId || !messagesMap[convId]) {
      convId = `conv_${Date.now()}`;
      isBrandNew = true;
      const shortTitle = cleanText.length > 38 ? `${cleanText.slice(0, 38)}...` : cleanText;
      const newThread: ConversationThread = {
        id: convId,
        title: shortTitle,
        updatedAt: new Date().toISOString(),
        messageCount: 1,
      };
      setConversations((prev) => [newThread, ...prev]);
      setActiveConversationId(convId);

      if (authToken) {
        createUserConversation(shortTitle, authToken).catch(() => {});
      }
    }

    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    const controller = new AbortController();
    abortControllerRef.current = controller;

    // 1. Append User Message
    const userMsgId = `user_${Date.now()}`;
    const userMessage: ChatMessage = {
      id: userMsgId,
      role: "user",
      content: cleanText,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    const currentMessages = messagesMap[convId] || [];
    if (!isBrandNew) {
      setConversations((prev) =>
        prev.map((c) => (c.id === convId ? { ...c, messageCount: (c.messageCount || 0) + 1 } : c))
      );
    }

    setMessagesMap((prev) => ({
      ...prev,
      [convId!]: [...(prev[convId!] || []), userMessage],
    }));

    if (authToken) {
      saveConversationMessage(convId, "user", cleanText, authToken).catch(() => {});
    }

    setIsLoading(true);
    setLoadingConvId(convId);
    setLoadingStage(isArabic ? "استرجاع الأدلة السريرية من NICE و WHO..." : "Retrieving NICE & WHO guideline evidence...");

    // Prepare conversational history turns for multi-turn context
    const historyPayload = currentMessages
      .filter((m) => !m.isStreaming && m.content)
      .slice(-4)
      .map((m) => ({ role: m.role, content: m.content }));

    if (useStreaming) {
      const assistantMsgId = `asst_${Date.now()}`;
      let accumulatedTokens = "";

      const initialAssistantMessage: ChatMessage = {
        id: assistantMsgId,
        role: "assistant",
        content: "",
        isStreaming: true,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };

      setMessagesMap((prev) => ({
        ...prev,
        [convId!]: [...(prev[convId!] || []), initialAssistantMessage],
      }));

      const activeAuthToken = authToken || (typeof window !== "undefined" ? localStorage.getItem("med_auth_token") : null) || "med_demo_live_2026";
      try {
        await queryMedicalEvidenceStream(
          cleanText,
          activeAuthToken,
          (token) => {
            accumulatedTokens += token;
            setMessagesMap((prev) => ({
              ...prev,
              [convId!]: (prev[convId!] || []).map((m) =>
                m.id === assistantMsgId
                  ? { ...m, content: accumulatedTokens, isStreaming: true }
                  : m
              ),
            }));
          },
          (info) => {
            setLoadingStage(
              isArabic
                ? `تم استرجاع ${info.chunk_count} فقرات أدلة...`
                : `Retrieved ${info.chunk_count} guideline evidence chunks...`
            );
          },
          (finalResponse) => {
            setMessagesMap((prev) => ({
              ...prev,
              [convId!]: (prev[convId!] || []).map((m) =>
                m.id === assistantMsgId
                  ? {
                    ...m,
                    content: finalResponse.answer || accumulatedTokens,
                    responsePayload: finalResponse,
                    isStreaming: false,
                  }
                  : m
              ),
            }));
            setIsLoading(false);
            setLoadingConvId(null);

            if (authToken) {
              saveConversationMessage(
                convId!,
                "assistant",
                finalResponse.answer || accumulatedTokens,
                authToken,
                finalResponse.status,
                finalResponse.confidence,
                finalResponse.claims,
                finalResponse.citations,
                finalResponse.latency_ms
              ).catch(() => {});
            }
          },
          (err) => {
            setMessagesMap((prev) => ({
              ...prev,
              [convId!]: (prev[convId!] || []).map((m) =>
                m.id === assistantMsgId
                  ? {
                    ...m,
                    content: m.content || `Notice: ${err.message}`,
                    isStreaming: false,
                  }
                  : m
              ),
            }));
            setIsLoading(false);
            setLoadingConvId(null);
          },
          controller.signal,
          historyPayload
        );
      } catch (err: any) {
        setIsLoading(false);
        setLoadingConvId(null);
      }
    } else {
      try {
        const activeAuthToken = authToken || (typeof window !== "undefined" ? localStorage.getItem("med_auth_token") : null) || "med_demo_live_2026";
        const result = await queryMedicalEvidence(cleanText, activeAuthToken, undefined, controller.signal, historyPayload);
        const assistantMessage: ChatMessage = {
          id: `asst_${Date.now()}`,
          role: "assistant",
          content: result.answer || (isArabic ? "لم يتم إرجاع نص استجابة." : "No response content returned."),
          responsePayload: result,
          isStreaming: false,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        };
        setMessagesMap((prev) => ({
          ...prev,
          [convId!]: [...(prev[convId!] || []), assistantMessage],
        }));
        if (authToken) {
          saveConversationMessage(
            convId,
            "assistant",
            result.answer || "",
            authToken,
            result.status,
            result.confidence,
            result.claims,
            result.citations,
            result.latency_ms
          ).catch(() => {});
        }
      } catch (err: any) {
        const errorMessage: ChatMessage = {
          id: `err_${Date.now()}`,
          role: "assistant",
          content: `⚠️ ${isArabic ? "حدث خطأ سريري:" : "Clinical query error:"} ${err.message}`,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        };
        setMessagesMap((prev) => ({
          ...prev,
          [convId!]: [...(prev[convId!] || []), errorMessage],
        }));
      } finally {
        setIsLoading(false);
        setLoadingConvId(null);
      }
    }
  };

  const handleOpenCitationDrawer = (citationId: string, meta?: Citation) => {
    setSelectedCitationId(citationId);
    setSelectedCitationMeta(meta || null);
    setIsDrawerOpen(true);
  };

  const handleOpenAuditReport = (response: QueryResponse, query: string) => {
    setReportTargetResponse(response);
    setReportTargetQuery(query);
    setIsReportModalOpen(true);
  };

  const currentMessages = (activeConversationId && messagesMap[activeConversationId]) || [];

  return (
    <div
      dir={isArabic ? "rtl" : "ltr"}
      className={`min-h-screen flex flex-col bg-[var(--bg-app)] text-[var(--text-primary)] transition-colors duration-200 ${
        isArabic ? "arabic-font" : ""
      }`}
    >
      {/* Top Header */}
        <Header
          activeTab={activeTab}
          onTabChange={setActiveTab}
          isArabic={isArabic}
          onToggleLanguage={() => {
            const next = !isArabic;
            setIsArabic(next);
            localStorage.setItem("med_lang", next ? "ar" : "en");
          }}
          isDarkMode={isDarkMode}
          onToggleDarkMode={() => {
            const next = !isDarkMode;
            setIsDarkMode(next);
            localStorage.setItem("med_theme", next ? "dark" : "light");
          }}
          onToggleSidebar={() => setIsSidebarOpen(!isSidebarOpen)}
          isSidebarOpen={isSidebarOpen}
          currentUser={currentUser}
          onLogout={handleLogout}
          onOpenApiModal={() => setIsApiModalOpen(true)}
        />

      {/* Main Layout Body */}
      <div className="flex-1 flex overflow-hidden">
        {/* If NOT logged in: Show Guest Landing Page ONLY */}
        {!currentUser ? (
          <div className="flex-1 overflow-y-auto">
            <LandingHero
              isArabic={isArabic}
            />
          </div>
        ) : (
          /* If LOGGED IN: Show Full Platform Features */
          <>
            {/* Left Chat Sidebar (Visible only in Evidence Chat Tab) */}
            {activeTab === "query" && (
              <ChatSidebar
                isOpen={isSidebarOpen}
                onToggleOpen={() => setIsSidebarOpen(!isSidebarOpen)}
                conversations={conversations}
                activeConversationId={activeConversationId}
                onSelectConversation={setActiveConversationId}
                onNewConversation={handleNewConversationClick}
                onDeleteConversation={handleDeleteConversation}
                onRenameConversation={handleRenameConversation}
                isArabic={isArabic}
              />
            )}

            {/* Workspace Area */}
            <div className="flex-1 overflow-y-auto">
              {/* TAB 1: Evidence Chat Workspace (ChatGPT / Claude Style) */}
              {activeTab === "query" && (
                <ChatWorkspace
                  messages={currentMessages}
                  onSendMessage={handleSendMessage}
                  isLoading={isLoading && activeConversationId === loadingConvId}
                  loadingStage={loadingStage}
                  onSelectCitation={handleOpenCitationDrawer}
                  onOpenReportModal={handleOpenAuditReport}
                  onOpenApiModal={() => setIsApiModalOpen(true)}
                  isArabic={isArabic}
                />
              )}

              {/* TAB 2: Patient Case Simulator */}
              {activeTab === "vignette" && (
                <div className="container mx-auto px-4 sm:px-6 py-8 max-w-6xl">
                  <VignetteAnalyzer
                    onSelectEvidence={(cit) => handleOpenCitationDrawer(cit.evidence_id, cit)}
                    apiKey="med_demo_live_2026"
                    isArabic={isArabic}
                  />
                </div>
              )}

              {/* TAB 3: Clinical Guideline & Evidence Explorer */}
              {activeTab === "compare" && (
                <div className="container mx-auto px-4 sm:px-6 py-8 max-w-6xl">
                  <GuidelineExplorer
                    onSelectEvidence={(cit) => handleOpenCitationDrawer(cit.evidence_id, cit)}
                    isArabic={isArabic}
                  />
                </div>
              )}

              {/* TAB 4: Admin Dashboard (Protected for Admin) */}
              {activeTab === "admin" && currentUser.role === "admin" && (
                <AdminDashboard
                  token={authToken || ""}
                  isArabic={isArabic}
                />
              )}
            </div>
          </>
        )}
      </div>

      {/* Slide-over Evidence Drawer */}
      <EvidenceDrawer
        isOpen={isDrawerOpen}
        onClose={() => setIsDrawerOpen(false)}
        citationId={selectedCitationId}
        citationMeta={selectedCitationMeta}
        isArabic={isArabic}
      />

      {/* Stamped Clinical Audit Report Modal */}
      {reportTargetResponse && (
        <AuditReportModal
          response={reportTargetResponse}
          query={reportTargetQuery}
          isOpen={isReportModalOpen}
          onClose={() => setIsReportModalOpen(false)}
          isArabic={isArabic}
        />
      )}

      {/* Developer API & Integration Modal */}
      <DeveloperApiModal
        isOpen={isApiModalOpen}
        onClose={() => setIsApiModalOpen(false)}
        isArabic={isArabic}
        currentUser={currentUser}
        authToken={authToken}
      />
    </div>
  );
}
