"use client";

import React, { useEffect, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  ArrowDown,
  ArrowRight,
  ArrowUp,
  BookmarkCheck,
  BookOpen,
  Check,
  ChevronDown,
  ChevronUp,
  Clock,
  Copy,
  FileText,
  Gauge,
  Key,
  Loader2,
  Mic,
  MicOff,
  ShieldCheck,
  Volume2,
  VolumeX,
} from "lucide-react";
import { Citation, Claim, QueryResponse } from "../types";
import { FormattedMarkdown } from "./FormattedMarkdown";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  responsePayload?: QueryResponse | null;
  streamingTokens?: string;
  isStreaming?: boolean;
  timestamp: string;
}

interface ChatWorkspaceProps {
  messages: ChatMessage[];
  onSendMessage: (query: string, useStreaming: boolean) => void;
  isLoading: boolean;
  loadingStage?: string;
  onSelectCitation: (citationId: string, citationMeta?: Citation) => void;
  onOpenReportModal: (response: QueryResponse, queryText: string) => void;
  onRetryMessage?: (queryText: string) => void;
  onOpenApiModal?: () => void;
  isArabic: boolean;
}

const STARTER_PROMPTS_EN = [
  {
    title: "NICE Step 1 Drug Choice",
    desc: "First-line medication for adults under 55 without diabetes",
    query: "What is the recommended first-line pharmacological treatment for an adult aged under 55 without diabetes according to NICE?",
  },
  {
    title: "WHO 3 Core Classes",
    desc: "Universal antihypertensive classes recommended by WHO 2021",
    query: "What are the three classes of antihypertensive medications recommended as initial treatment by WHO 2021?",
  },
  {
    title: "Step 4 Resistant HTN",
    desc: "Potassium-guided pathway for resistant hypertension",
    query: "What drug is recommended at Step 4 for resistant hypertension when blood potassium is 4.5 mmol/l or lower?",
  },
  {
    title: "ABPM Diagnosis Criteria",
    desc: "Thresholds for confirming Stage 1 and Stage 2 hypertension",
    query: "What are the ABPM diagnostic thresholds for Stage 1 and Stage 2 hypertension according to NICE NG136?",
  },
];

const STARTER_PROMPTS_AR = [
  {
    title: "الخطوة الأولى للعلاج (NICE)",
    desc: "العلاج الدوائي الأولي للبالغين تحت سن 55 عاماً بدون سكري",
    query: "ما هو العلاج الدوائي للخطوة الأولى الموصى به للبالغين أقل من 55 عاماً بدون سكري وفق إرشادات NICE؟",
  },
  {
    title: "مجموعات الخط الأول (WHO)",
    desc: "الفئات الدوائية الأساسية الثلاث وفق منظمة الصحة العالمية",
    query: "ما هي المجموعات الدوائية الثلاث الموصى بها كخط أول وفق إرشادات منظمة الصحة العالمية WHO 2021؟",
  },
  {
    title: "الضغط المقاوم (Step 4)",
    desc: "خطة الخطوة الرابعة المعتمدة على مستوى البوتاسيوم في الدم",
    query: "ما هو الدواء الموصى به في الخطوة الرابعة لارتفاع ضغط الدم المقاوم عندما يكون البوتاسيوم 4.5 mmol/L أو أقل؟",
  },
  {
    title: "عتبات تشخيص الضغط (ABPM)",
    desc: "أرقام تأكيد تشخيص المرحلة الأولى والثانية بالقياس المتنقل",
    query: "ما هي عتبات تشخيص ارتفاع ضغط الدم للمرحلة الأولى والثانية بالقياس المتنقل ABPM وفق NICE NG136؟",
  },
];

export const ChatWorkspace: React.FC<ChatWorkspaceProps> = ({
  messages,
  onSendMessage,
  isLoading,
  loadingStage,
  onSelectCitation,
  onOpenReportModal,
  onRetryMessage,
  onOpenApiModal,
  isArabic,
}) => {
  const [inputQuery, setInputQuery] = useState<string>("");
  const [isListening, setIsListening] = useState<boolean>(false);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [speakingMsgId, setSpeakingMsgId] = useState<string | null>(null);
  const [thinkingPhase, setThinkingPhase] = useState<number>(0);
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({});

  const toggleSources = (msgId: string) => {
    setExpandedSources((prev) => ({
      ...prev,
      [msgId]: !prev[msgId],
    }));
  };

  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const scrollContainerRef = useRef<HTMLDivElement | null>(null);
  const textareaRef = useRef<HTMLTextAreaElement | null>(null);
  const isUserScrolledUpRef = useRef<boolean>(false);
  const [showScrollBottomBtn, setShowScrollBottomBtn] = useState<boolean>(false);

  const handleScroll = () => {
    if (!scrollContainerRef.current) return;
    const { scrollTop, scrollHeight, clientHeight } = scrollContainerRef.current;
    const distanceFromBottom = scrollHeight - scrollTop - clientHeight;
    const isScrolledUp = distanceFromBottom > 150;
    isUserScrolledUpRef.current = isScrolledUp;
    setShowScrollBottomBtn(isScrolledUp);
  };

  const scrollToBottom = (smooth = true) => {
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollTo({
        top: scrollContainerRef.current.scrollHeight,
        behavior: smooth ? "smooth" : "auto",
      });
      isUserScrolledUpRef.current = false;
      setShowScrollBottomBtn(false);
    }
  };

  // Dynamic Thinking Stage Animation cycle
  useEffect(() => {
    if (isLoading) {
      setThinkingPhase(0);
      const interval = setInterval(() => {
        setThinkingPhase((prev) => (prev + 1) % 4);
      }, 1600);
      return () => clearInterval(interval);
    }
  }, [isLoading]);

  // Smart user-friendly auto-scroll: ONLY scroll down if the user has NOT scrolled up to read
  useEffect(() => {
    if (!isUserScrolledUpRef.current && scrollContainerRef.current) {
      scrollContainerRef.current.scrollTop = scrollContainerRef.current.scrollHeight;
    }
  }, [messages, isLoading]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!inputQuery.trim() || isLoading) return;
    const q = inputQuery.trim();
    setInputQuery("");
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
    }
    isUserScrolledUpRef.current = false;
    setShowScrollBottomBtn(false);
    onSendMessage(q, true);
    setTimeout(() => scrollToBottom(true), 50);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleCopy = (msgId: string, text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(msgId);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const toggleSpeak = (msgId: string, text: string) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      console.warn(isArabic ? "خاصية القراءة الصوتية غير مدعومة في متصفحك." : "Text-to-speech is not supported in this browser.");
      return;
    }

    if (speakingMsgId === msgId) {
      window.speechSynthesis.cancel();
      setSpeakingMsgId(null);
      return;
    }

    window.speechSynthesis.cancel();

    // Clean text of markdown and technical markers
    const cleanSpeechText = text
      .replace(/\[\d+\]/g, "")
      .replace(/[*#`_~]/g, "")
      .replace(/§\d+(\.\d+)*/g, "")
      .trim();

    if (!cleanSpeechText) return;

    const utterance = new SpeechSynthesisUtterance(cleanSpeechText);
    const isTextAr = /[\u0600-\u06FF]/.test(cleanSpeechText);
    utterance.lang = isTextAr ? "ar-SA" : "en-US";
    utterance.rate = 0.95;
    utterance.pitch = 1.0;

    utterance.onend = () => setSpeakingMsgId(null);
    utterance.onerror = () => setSpeakingMsgId(null);

    window.speechSynthesis.speak(utterance);
    setSpeakingMsgId(msgId);
  };

  const toggleSpeech = () => {
    if (!("webkitSpeechRecognition" in window || "SpeechRecognition" in window)) {
      console.warn("Speech recognition is not supported in your browser.");
      return;
    }
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    recognition.lang = isArabic ? "ar-SA" : "en-US";
    recognition.continuous = false;

    if (!isListening) {
      setIsListening(true);
      recognition.start();
      recognition.onresult = (event: any) => {
        const transcript = event.results[0][0].transcript;
        setInputQuery((prev) => (prev ? `${prev} ${transcript}` : transcript));
        setIsListening(false);
      };
      recognition.onerror = () => setIsListening(false);
      recognition.onend = () => setIsListening(false);
    } else {
      recognition.stop();
      setIsListening(false);
    }
  };

  const thinkingStepsEn = [
    "Scanning NICE NG136 & WHO 2021 clinical guideline corpora...",
    "Executing dense 1024-dim vector & BM25 hybrid retrieval...",
    "Evaluating clinical safety guardrails & dosage criteria...",
    "Synthesizing verified, evidence-grounded recommendation...",
  ];

  const thinkingStepsAr = [
    "جاري فحص وتصفح أدلة NICE NG136 ومنظمة الصحة العالمية...",
    "مطابقة واسترجاع الأدلة الدلالية والنصية الدقيقة...",
    "تقييم حواجز الأمان السريرية ومعايير الجرعات الدوائية...",
    "توليد وصياغة التوصية السريرية الموثقة...",
  ];

  return (
    <div className="flex flex-col h-[calc(100vh-4.5rem)] relative">
      {/* Messages Scroll Area */}
      <div
        ref={scrollContainerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto px-4 sm:px-6 py-6 space-y-6 pb-36 max-w-4xl mx-auto w-full"
      >
        {/* Empty State / New Chat Prompt Starters */}
        {messages.length === 0 && (
          <div className="py-12 text-center space-y-8 animate-fadeIn max-w-2xl mx-auto">
            <div className="space-y-3">
              <div className="w-12 h-12 rounded-2xl bg-blue-600 flex items-center justify-center text-white mx-auto shadow-md">
                <Activity className="w-6 h-6" />
              </div>
              <h2 className="text-2xl font-bold text-[var(--text-primary)]">
                {isArabic ? "كيف يمكنني مساعدتك سريرياً اليوم؟" : "What clinical evidence can I help you with?"}
              </h2>
              <p className="text-xs text-[var(--text-muted)] max-w-md mx-auto leading-relaxed">
                {isArabic
                  ? "اسأل أي استفسار دوائي أو تشخيصي لضغط الدم وسأقوم باستخراج التوصيات الدقيقة المعتمدة من NICE و WHO مع الاستشهادات الكاملة."
                  : "Ask any hypertension inquiry and receive verified, citation-first answers grounded in NICE NG136 & WHO 2021 clinical guidelines."}
              </p>
            </div>

            {/* Prompt Starter Cards Grid */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-left rtl:text-right">
              {(isArabic ? STARTER_PROMPTS_AR : STARTER_PROMPTS_EN).map((starter, idx) => (
                <button
                  key={idx}
                  onClick={() => onSendMessage(starter.query, true)}
                  className="p-4 rounded-xl bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] border border-[var(--border-app)] hover:border-blue-500/50 transition text-left rtl:text-right space-y-1 group shadow-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-xs text-[var(--text-primary)] group-hover:text-blue-600 dark:group-hover:text-blue-400 transition">
                      {starter.title}
                    </span>
                    <ArrowRight className="w-3.5 h-3.5 text-[var(--text-muted)] group-hover:text-blue-500 transition" />
                  </div>
                  <p className="text-[11px] text-[var(--text-muted)] line-clamp-1">{starter.desc}</p>
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Message Thread */}
        {messages.map((msg, index) => {
          const isUser = msg.role === "user";
          const res = msg.responsePayload;
          const isMsgArabic = /[\u0600-\u06FF]/.test(msg.content);

          return (
            <div
              key={msg.id}
              className={`flex gap-3.5 animate-fadeIn ${isUser ? "justify-end" : "justify-start"}`}
            >
              {/* Assistant Icon */}
              {!isUser && (
                <div className="w-8 h-8 rounded-xl bg-blue-600 text-white flex items-center justify-center shrink-0 shadow-xs mt-0.5">
                  <Activity className="w-4 h-4" />
                </div>
              )}

              {/* Message Bubble Content */}
              <div
                dir={isMsgArabic ? "rtl" : "ltr"}
                className={`max-w-3xl space-y-3 ${
                  isUser
                    ? `bg-blue-600 text-white px-4 py-3 rounded-2xl rounded-tr-xs shadow-xs text-sm font-medium ${
                        isMsgArabic ? "arabic-font text-right" : "text-left"
                      }`
                    : "clinical-card p-5 sm:p-6 w-full text-[var(--text-primary)] transition-all duration-200"
                }`}
              >
                {/* Message Body or Animated WhatsApp Bouncing Dots */}
                {msg.content ? (
                  isUser ? (
                    <div
                      dir={isMsgArabic ? "rtl" : "ltr"}
                      className={`text-sm leading-relaxed whitespace-pre-line ${
                        isMsgArabic ? "arabic-font text-right font-normal" : "text-left"
                      }`}
                    >
                      {msg.content}
                    </div>
                  ) : (
                    <div>
                      <FormattedMarkdown
                        content={msg.content}
                        isArabic={isMsgArabic}
                      />
                      {msg.isStreaming && (
                        <span className="inline-block w-2 h-4 bg-blue-500 ml-1.5 mr-1.5 animate-pulse rounded-xs align-middle" />
                      )}
                    </div>
                  )
                ) : msg.isStreaming ? (
                  <div className="flex items-center gap-3 py-1 animate-fadeIn">
                    <div className="flex items-center gap-1.5 px-3 py-2 rounded-full bg-[var(--bg-subtle)] border border-[var(--border-app)] shadow-2xs">
                      <span className="typing-dot typing-dot-1" />
                      <span className="typing-dot typing-dot-2" />
                      <span className="typing-dot typing-dot-3" />
                    </div>
                    <span className="text-xs font-semibold text-blue-600 dark:text-blue-400 animate-pulse">
                      {isArabic ? "جاري استرجاع الأدلة وكتابة الرد..." : "Searching guidelines & formulating response..."}
                    </span>
                  </div>
                ) : null}

                {/* ChatGPT-Style Bottom Action Bar with Collapsible Sources Toggle */}
                {!isUser && res && !msg.isStreaming && (
                  <div className="pt-3 border-t border-[var(--border-subtle)] flex flex-wrap items-center justify-between gap-2.5">
                    {/* Action Buttons: Copy, Audit Report, Latency */}
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => handleCopy(msg.id, msg.content)}
                        className="px-2.5 py-1 rounded-md bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-xs text-[var(--text-muted)] hover:text-[var(--text-primary)] transition flex items-center gap-1.5"
                        title={isArabic ? "نسخ الإجابة" : "Copy Answer"}
                      >
                        {copiedId === msg.id ? (
                          <>
                            <Check className="w-3.5 h-3.5 text-emerald-500" />
                            <span className="text-emerald-500 text-[11px] font-medium">{isArabic ? "تم النسخ" : "Copied"}</span>
                          </>
                        ) : (
                          <>
                            <Copy className="w-3.5 h-3.5" />
                            <span className="text-[11px] font-medium">{isArabic ? "نسخ" : "Copy"}</span>
                          </>
                        )}
                      </button>

                      <button
                        onClick={() => onOpenReportModal(res, messages[index - 1]?.content || msg.content)}
                        className="px-2.5 py-1 rounded-md bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-xs text-[var(--text-secondary)] transition flex items-center gap-1.5"
                        title={isArabic ? "تصدير تقرير طبي معتمد" : "Export Clinical Audit Report"}
                      >
                        <FileText className="w-3.5 h-3.5 text-blue-500" />
                        <span className="text-[11px] font-medium">{isArabic ? "تقرير سريري" : "Audit Report"}</span>
                      </button>

                      {/* Text-To-Speech Clinical Audio Narration */}
                      <button
                        onClick={() => toggleSpeak(msg.id, msg.content)}
                        className={`px-2.5 py-1 rounded-md text-xs font-semibold transition flex items-center gap-1.5 border ${
                          speakingMsgId === msg.id
                            ? "bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/30 animate-pulse shadow-2xs"
                            : "bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-[var(--text-secondary)] border-transparent"
                        }`}
                        title={isArabic ? "استمع للتوصية السريرية" : "Listen to clinical recommendation"}
                      >
                        {speakingMsgId === msg.id ? (
                          <>
                            <VolumeX className="w-3.5 h-3.5 text-purple-500" />
                            <span className="text-[11px]">{isArabic ? "إيقاف" : "Stop"}</span>
                          </>
                        ) : (
                          <>
                            <Volume2 className="w-3.5 h-3.5 text-purple-500" />
                            <span className="text-[11px]">{isArabic ? "استماع" : "Listen"}</span>
                          </>
                        )}
                      </button>

                      <span className="text-[10px] font-mono text-[var(--text-muted)] px-2 py-0.5 rounded bg-[var(--bg-subtle)] flex items-center gap-1">
                        <Clock className="w-2.5 h-2.5" />
                        <span>{res.latency_ms} ms</span>
                      </span>
                    </div>

                    {/* Collapsible Sources Trigger with Arrow */}
                    {res.citations && res.citations.length > 0 && (
                      <button
                        onClick={() => toggleSources(msg.id)}
                        className="px-3 py-1 rounded-lg bg-blue-500/10 hover:bg-blue-500/20 text-blue-600 dark:text-blue-400 border border-blue-500/20 text-xs font-semibold transition flex items-center gap-1.5 shadow-2xs group"
                      >
                        <BookOpen className="w-3.5 h-3.5" />
                        <span>
                          {isMsgArabic
                            ? `${res.citations.length} مراجع سريرية موثقة`
                            : `${res.citations.length} Verified Sources`}
                        </span>
                        {expandedSources[msg.id] ? (
                          <ChevronUp className="w-3.5 h-3.5 transition-transform duration-200" />
                        ) : (
                          <ChevronDown className="w-3.5 h-3.5 transition-transform duration-200 group-hover:translate-y-0.5" />
                        )}
                      </button>
                    )}
                  </div>
                )}

                {/* Collapsible Evidence Breakdown Accordion (Opens on arrow click) */}
                {!isUser && res && expandedSources[msg.id] && (
                  <div
                    dir={isMsgArabic ? "rtl" : "ltr"}
                    className="mt-3 pt-3 border-t border-dashed border-[var(--border-app)] space-y-3 animate-fadeIn bg-[var(--bg-subtle)]/60 p-3.5 rounded-xl"
                  >
                    {/* Status & Confidence Header */}
                    <div className="flex items-center justify-between flex-wrap gap-2 pb-2 border-b border-[var(--border-subtle)]">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span
                          className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider flex items-center gap-1 ${
                            res.status === "answered"
                              ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20"
                              : "bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20"
                          }`}
                        >
                          <ShieldCheck className="w-3 h-3" />
                          <span>{res.status.replace(/_/g, " ")}</span>
                        </span>

                        {res.confidence && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
                            {res.confidence.level.toUpperCase()} CONFIDENCE
                          </span>
                        )}
                      </div>

                      <span className="text-[11px] text-[var(--text-muted)]">
                        {isMsgArabic ? "أدلة سريرية مسترجعة من إرشادات NICE و WHO" : "Grounded evidence from NICE & WHO"}
                      </span>
                    </div>

                    {/* Clinical Limitation Notice if any */}
                    {res.limitation && (
                      <div className="p-2.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-xs text-amber-800 dark:text-amber-300 space-y-0.5">
                        <span className="font-bold flex items-center gap-1 text-[11px]">
                          <AlertCircle className="w-3.5 h-3.5" /> Scope Notice:
                        </span>
                        <p className={isMsgArabic ? "arabic-font text-right" : "text-left"}>{res.limitation}</p>
                      </div>
                    )}

                    {/* Claims and Clickable Citation Chips */}
                    {res.claims && res.claims.length > 0 && (
                      <div className="space-y-1.5">
                        <span className="text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)] block">
                          {isMsgArabic ? "الادعاءات السريرية والفقرات المرجعية:" : "Verified Claims & Evidence Excerpts:"}
                        </span>
                        {res.claims.map((claim, cIdx) => (
                          <div
                            key={cIdx}
                            className="p-2.5 rounded-lg bg-[var(--bg-surface)] border border-[var(--border-app)] text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2 shadow-2xs"
                          >
                            <span className={`text-[var(--text-secondary)] leading-relaxed ${isMsgArabic ? "arabic-font text-right" : "text-left"}`}>
                              {claim.claim}
                            </span>
                            <div className="flex items-center gap-1 flex-wrap shrink-0">
                              {claim.evidence_ids.map((eid, eIdx) => {
                                const matchingCitation = res.citations.find((c) => c.evidence_id === eid);
                                return (
                                  <button
                                    key={eIdx}
                                    onClick={() => onSelectCitation(eid, matchingCitation)}
                                    className="px-2 py-0.5 rounded text-[10px] font-mono font-semibold bg-[var(--bg-subtle)] text-blue-600 dark:text-blue-400 border border-[var(--border-app)] hover:border-blue-500 hover:bg-blue-50 dark:hover:bg-blue-950 transition flex items-center gap-1"
                                    title="Click to view full guideline text in side drawer"
                                  >
                                    <BookmarkCheck className="w-2.5 h-2.5" />
                                    <span>{eid}</span>
                                  </button>
                                );
                              })}
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                  </div>
                )}
              </div>
            </div>
          );
        })}

        {/* WhatsApp / Messenger Style Typing Wave Indicator + Thinking Stages */}
        {isLoading && !messages.some((m) => m.isStreaming) && (
          <div className="flex gap-3.5 animate-fadeIn">
            <div className="w-8 h-8 rounded-xl bg-blue-600 text-white flex items-center justify-center shrink-0 shadow-sm animate-pulse">
              <Activity className="w-4 h-4" />
            </div>

            <div className="clinical-card p-4 sm:p-5 max-w-lg w-full space-y-3.5 border-blue-500/30 bg-[var(--bg-surface)] shadow-md">
              {/* WhatsApp/Messenger Bouncing Dots Typing Bubble */}
              <div className="flex items-center gap-2.5">
                <div className="flex items-center gap-1.5 px-3 py-2 rounded-2xl bg-[var(--bg-subtle)] border border-[var(--border-app)] shadow-2xs">
                  <span className="typing-dot typing-dot-1" />
                  <span className="typing-dot typing-dot-2" />
                  <span className="typing-dot typing-dot-3" />
                </div>
                <span className="text-xs font-semibold text-blue-600 dark:text-blue-400">
                  {isArabic ? "المساعد السريري يكتب الرد الآن..." : "Medical Assistant is typing..."}
                </span>
              </div>

              {/* Dynamic Live Thinking Step */}
              <div className="p-3 rounded-xl bg-[var(--bg-subtle)] border border-[var(--border-subtle)] flex items-center gap-2.5 text-xs text-[var(--text-primary)] font-medium">
                <Loader2 className="w-3.5 h-3.5 text-blue-500 animate-spin shrink-0" />
                <span className="animate-fadeIn">
                  {loadingStage || (isArabic ? thinkingStepsAr[thinkingPhase] : thinkingStepsEn[thinkingPhase])}
                </span>
              </div>

              {/* Animated Progress Bar */}
              <div className="grid grid-cols-4 gap-1.5 pt-0.5">
                {[0, 1, 2, 3].map((step) => (
                  <div
                    key={step}
                    className={`h-1.5 rounded-full transition-all duration-300 ${
                      step <= thinkingPhase ? "bg-blue-600 shadow-xs" : "bg-slate-200 dark:bg-slate-800"
                    }`}
                  />
                ))}
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Floating Scroll to Bottom Button if user scrolled up */}
      {showScrollBottomBtn && (
        <button
          onClick={() => scrollToBottom(true)}
          className="absolute bottom-28 left-1/2 -translate-x-1/2 z-30 px-3.5 py-1.5 rounded-full bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] border border-[var(--border-app)] text-[var(--text-secondary)] hover:text-blue-500 shadow-lg text-xs font-semibold flex items-center gap-1.5 transition-all animate-fadeIn"
        >
          <ArrowDown className="w-3.5 h-3.5" />
          <span>{isArabic ? "الانتقال لآخر رد" : "Scroll to bottom"}</span>
        </button>
      )}

      {/* Floating Bottom Chat Composer (ChatGPT/Claude Style) */}
      <div className="absolute bottom-0 inset-x-0 p-4 bg-gradient-to-t from-[var(--bg-app)] via-[var(--bg-app)]/90 to-transparent">
        <div className="max-w-4xl mx-auto space-y-2">
          <form
            onSubmit={handleSubmit}
            className="clinical-card p-3 shadow-md focus-within:border-blue-500 focus-within:ring-2 focus-within:ring-blue-500/20 transition flex flex-col gap-2"
          >
            <textarea
              ref={textareaRef}
              value={inputQuery}
              onChange={(e) => setInputQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={
                isArabic
                  ? "اكتب سؤالك السريري هنا... (Enter للإرسال، Shift+Enter لسطر جديد)"
                  : "Ask a clinical question... (Press Enter to send, Shift+Enter for new line)"
              }
              rows={1}
              className={`w-full bg-transparent border-none text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] resize-none focus:outline-none max-h-32 px-1 ${
                isArabic ? "arabic-font" : ""
              }`}
            />

            {/* Bottom Toolbar inside Chatbox */}
            <div className="flex items-center justify-between gap-3 pt-2 border-t border-[var(--border-subtle)]">
              {/* Voice Dictation (Clinical Speech-to-Text) & API Quota Indicator */}
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={toggleSpeech}
                  className={`px-2.5 py-1 rounded-lg text-xs flex items-center gap-1.5 transition ${
                    isListening
                      ? "bg-rose-500 text-white animate-pulse font-semibold shadow-xs"
                      : "text-[var(--text-muted)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-subtle)]"
                  }`}
                  title={isArabic ? "الإملاء الصوتي السريري" : "Clinical voice dictation"}
                >
                  {isListening ? (
                    <>
                      <span className="w-2 h-2 rounded-full bg-white animate-ping" />
                      <MicOff className="w-4 h-4" />
                      <span className="text-[11px]">{isArabic ? "جاري الاستماع..." : "Listening..."}</span>
                    </>
                  ) : (
                    <>
                      <Mic className="w-4 h-4" />
                      <span className="text-[11px] hidden sm:inline">{isArabic ? "إملاء صوتي" : "Voice"}</span>
                    </>
                  )}
                </button>

                {/* ChatGPT-Style API & Daily Quota Pill */}
                {onOpenApiModal && (
                  <button
                    type="button"
                    onClick={onOpenApiModal}
                    className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-xs text-[var(--text-muted)] hover:text-blue-500 hover:bg-[var(--bg-subtle)] border border-transparent hover:border-[var(--border-app)] transition group"
                    title={isArabic ? "إدارة مفتاح الربط والحصة اليومية للاستشارات" : "Manage API keys & daily consultation quota"}
                  >
                    <Gauge className="w-3.5 h-3.5 text-blue-500 group-hover:scale-110 transition-transform" />
                    <span className="text-[11px] font-medium hidden sm:inline">
                      {isArabic ? "الحصة اليومية (1000/يوم)" : "Daily Limit (1000/day)"}
                    </span>
                  </button>
                )}
              </div>

              {/* Send Button */}
              <button
                type="submit"
                disabled={!inputQuery.trim() || isLoading}
                className="w-8 h-8 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-30 text-white flex items-center justify-center transition shadow-xs"
                title={isArabic ? "إرسال (Enter)" : "Send (Enter)"}
              >
                <ArrowUp className="w-4 h-4" />
              </button>
            </div>
          </form>

          <p className="text-[11px] text-center text-[var(--text-muted)]">
            {isArabic
              ? "الأدلة مستخرجة من إرشادات NICE NG136 و WHO 2021. لا تُعد بديلاً عن التقدير السريري للطبيب."
              : "Medical Evidence AI RAG is grounded in NICE NG136 & WHO 2021 guidelines. Verify clinical findings before prescribing."}
          </p>
        </div>
      </div>
    </div>
  );
};
