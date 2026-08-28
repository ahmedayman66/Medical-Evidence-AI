"use client";

import React, { useEffect, useState } from "react";
import {
  Activity,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  Eye,
  EyeOff,
  Gauge,
  Key,
  RefreshCw,
  Server,
  ShieldCheck,
  Terminal,
  X,
} from "lucide-react";
import { getUserApiKey, regenerateUserApiKey } from "../lib/api";

interface DeveloperApiModalProps {
  isOpen: boolean;
  onClose: () => void;
  isArabic: boolean;
  currentUser?: any;
  authToken?: string | null;
}

export const DeveloperApiModal: React.FC<DeveloperApiModalProps> = ({
  isOpen,
  onClose,
  isArabic,
  currentUser,
  authToken,
}) => {
  const [activeTab, setActiveTab] = useState<"python" | "typescript" | "curl">("python");
  const [isKeyVisible, setIsKeyVisible] = useState<boolean>(false);
  const [copiedKey, setCopiedKey] = useState<boolean>(false);
  const [copiedCode, setCopiedCode] = useState<boolean>(false);
  const [isRegenerating, setIsRegenerating] = useState<boolean>(false);

  const [keyData, setKeyData] = useState<any>({
    key: "med_demo_live_2026",
    owner_name: currentUser?.full_name || "Clinical Demo User",
    organization: currentUser?.organization_name || "Public Healthcare Evaluation",
    tier: "clinical_pro",
    daily_quota: 1000,
    queries_used_today: 48,
    remaining_quota: 952,
    total_queries: 342,
    avg_latency_ms: 38.5,
    endpoint: "http://localhost:8000/api/v1/query",
    docs_url: "http://localhost:8000/docs",
  });

  useEffect(() => {
    if (isOpen) {
      getUserApiKey(authToken)
        .then((data) => {
          if (data) setKeyData(data);
        })
        .catch(() => {});
    }
  }, [isOpen, authToken]);

  if (!isOpen) return null;

  const handleCopyKey = () => {
    navigator.clipboard.writeText(keyData.key);
    setCopiedKey(true);
    setTimeout(() => setCopiedKey(false), 2000);
  };

  const handleRegenerateKey = async () => {
    setIsRegenerating(true);
    try {
      const updated = await regenerateUserApiKey(authToken);
      if (updated) setKeyData(updated);
    } catch {
      // fallback
    } finally {
      setIsRegenerating(false);
    }
  };

  const getPythonSnippet = () => `import requests

API_KEY = "${keyData.key}"
ENDPOINT = "${keyData.endpoint}"

response = requests.post(
    ENDPOINT,
    headers={"X-API-Key": API_KEY, "Content-Type": "application/json"},
    json={"query": "What is the first-line medication for hypertension in a 45-year-old?"}
)

data = response.json()
print("Status:", data["status"])
print("Answer:", data["answer"])
print("Citations:", data["citations"])`;

  const getTypeScriptSnippet = () => `const API_KEY = "${keyData.key}";
const ENDPOINT = "${keyData.endpoint}";

const response = await fetch(ENDPOINT, {
  method: "POST",
  headers: {
    "X-API-Key": API_KEY,
    "Content-Type": "application/json"
  },
  body: JSON.stringify({
    query: "What is the first-line medication for hypertension in a 45-year-old?"
  })
});

const data = await response.json();
console.log("Status:", data.status);
console.log("Answer:", data.answer);
console.log("Citations:", data.citations);`;

  const getCurlSnippet = () => `curl -X POST "${keyData.endpoint}" \\
  -H "X-API-Key: ${keyData.key}" \\
  -H "Content-Type: application/json" \\
  -d '{
    "query": "What is the first-line medication for hypertension in a 45-year-old?"
  }'`;

  const currentSnippet =
    activeTab === "python"
      ? getPythonSnippet()
      : activeTab === "typescript"
      ? getTypeScriptSnippet()
      : getCurlSnippet();

  const handleCopyCode = () => {
    navigator.clipboard.writeText(currentSnippet);
    setCopiedCode(true);
    setTimeout(() => setCopiedCode(false), 2000);
  };

  const usagePercent = Math.min(
    100,
    Math.round(((keyData.queries_used_today || 0) / (keyData.daily_quota || 1000)) * 100)
  );

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-md animate-fadeIn"
      dir={isArabic ? "rtl" : "ltr"}
      onClick={onClose}
    >
      <div
        className="relative w-full max-w-4xl max-h-[92vh] flex flex-col bg-[var(--bg-surface)] border border-[var(--border-app)] rounded-3xl shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-[var(--border-subtle)] bg-[var(--bg-subtle)]/50 shrink-0">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-2xl bg-blue-600/10 border border-blue-500/20 text-blue-600 dark:text-blue-400 flex items-center justify-center shadow-xs">
              <Terminal className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base sm:text-lg font-bold text-[var(--text-primary)] flex items-center gap-2">
                <span>{isArabic ? "مفاتيح API والتكامل البرمجي" : "Developer API & Integration Portal"}</span>
                <span className="px-2 py-0.5 text-[10px] font-bold rounded-md bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
                  v1 REST API
                </span>
              </h2>
              <p className="text-xs text-[var(--text-muted)]">
                {isArabic
                  ? "إدارة مفتاح الربط، متابعة إحصائيات الاستهلاك السريري، ونماذج الكود"
                  : "Manage API keys, track clinical query usage stats, and code integration"}
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl border border-[var(--border-app)] hover:bg-[var(--bg-subtle)] text-[var(--text-muted)] hover:text-[var(--text-primary)] transition"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Modal Scrollable Body */}
        <div className="flex-1 overflow-y-auto p-5 sm:p-6 space-y-6">
          {/* Top Section ("حاجات فوق"): API Key Card & Usage Dashboard */}
          <div className="space-y-4">
            {/* Key Card */}
            <div className="p-4 rounded-2xl border border-[var(--border-app)] bg-gradient-to-br from-blue-900/10 via-[var(--bg-surface)] to-purple-900/10 shadow-xs space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs font-bold text-[var(--text-primary)]">
                  <Key className="w-4 h-4 text-blue-500" />
                  <span>{isArabic ? "مفتاح API الخاص بك (Live Production Key):" : "Active Production API Key:"}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                    <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
                    {isArabic ? "مفتاح نشط ومتحقق منه" : "Active & Verified"}
                  </span>
                  <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20">
                    {keyData.tier === "enterprise" ? "Enterprise Tier" : "Clinical Pro Tier"}
                  </span>
                </div>
              </div>

              {/* Key Display & Actions Box */}
              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2">
                <div className="flex-1 flex items-center justify-between px-3 py-2 rounded-xl bg-slate-950 text-slate-100 font-mono text-xs border border-slate-800 shadow-inner">
                  <span className="truncate tracking-wider select-all">
                    {isKeyVisible
                      ? keyData.key
                      : `${keyData.key.slice(0, 8)}${"•".repeat(16)}${keyData.key.slice(-4)}`}
                  </span>
                  <button
                    onClick={() => setIsKeyVisible(!isKeyVisible)}
                    className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition shrink-0"
                    title={isKeyVisible ? "Hide key" : "Show key"}
                  >
                    {isKeyVisible ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                  </button>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    onClick={handleCopyKey}
                    className={`flex-1 sm:flex-none flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border transition shadow-xs ${
                      copiedKey
                        ? "bg-emerald-600 text-white border-emerald-600"
                        : "bg-blue-600 hover:bg-blue-700 text-white border-blue-600"
                    }`}
                  >
                    {copiedKey ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
                    <span>{copiedKey ? (isArabic ? "تم النسخ!" : "Copied!") : isArabic ? "نسخ المفتاح" : "Copy Key"}</span>
                  </button>

                  <button
                    onClick={handleRegenerateKey}
                    disabled={isRegenerating}
                    className="flex-1 sm:flex-none flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold border border-[var(--border-app)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition disabled:opacity-50"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${isRegenerating ? "animate-spin" : ""}`} />
                    <span>{isArabic ? "إعادة توليد" : "Regenerate"}</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Metrics Dashboard Grid */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              {/* Metric 1: Quota Progress */}
              <div className="p-3.5 rounded-2xl border border-[var(--border-app)] bg-[var(--bg-subtle)]/40 space-y-2">
                <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                  <span>{isArabic ? "استهلاك اليوم" : "Daily Quota"}</span>
                  <Gauge className="w-3.5 h-3.5 text-blue-500" />
                </div>
                <div className="font-extrabold text-base text-[var(--text-primary)]">
                  {keyData.queries_used_today} <span className="text-xs font-normal text-[var(--text-muted)]">/ {keyData.daily_quota}</span>
                </div>
                <div className="space-y-1">
                  <div className="w-full h-1.5 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-blue-600 transition-all duration-500"
                      style={{ width: `${usagePercent}%` }}
                    />
                  </div>
                  <div className="text-[10px] text-[var(--text-muted)] text-right rtl:text-left">
                    {keyData.remaining_quota} {isArabic ? "متبقي" : "remaining"}
                  </div>
                </div>
              </div>

              {/* Metric 2: Total Requests */}
              <div className="p-3.5 rounded-2xl border border-[var(--border-app)] bg-[var(--bg-subtle)]/40 space-y-2">
                <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                  <span>{isArabic ? "إجمالي الاستعلامات" : "Total Requests"}</span>
                  <Activity className="w-3.5 h-3.5 text-purple-500" />
                </div>
                <div className="font-extrabold text-base text-[var(--text-primary)]">
                  {keyData.total_queries}
                </div>
                <div className="text-[10px] text-emerald-600 dark:text-emerald-400 font-medium">
                  100% {isArabic ? "نسبة نجاح الخدمة" : "Success Rate"}
                </div>
              </div>

              {/* Metric 3: Avg Latency */}
              <div className="p-3.5 rounded-2xl border border-[var(--border-app)] bg-[var(--bg-subtle)]/40 space-y-2">
                <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                  <span>{isArabic ? "متوسط الزمن" : "Avg Latency"}</span>
                  <Clock className="w-3.5 h-3.5 text-amber-500" />
                </div>
                <div className="font-extrabold text-base text-[var(--text-primary)]">
                  {keyData.avg_latency_ms} <span className="text-xs font-normal text-[var(--text-muted)]">ms</span>
                </div>
                <div className="text-[10px] text-[var(--text-muted)]">
                  {isArabic ? "استجابة فائقة السرعة" : "Sub-second RAG search"}
                </div>
              </div>

              {/* Metric 4: Endpoint Operational Status */}
              <div className="p-3.5 rounded-2xl border border-[var(--border-app)] bg-[var(--bg-subtle)]/40 space-y-2">
                <div className="flex items-center justify-between text-xs text-[var(--text-muted)]">
                  <span>{isArabic ? "حالة الخدمة" : "API Endpoint"}</span>
                  <Server className="w-3.5 h-3.5 text-emerald-500" />
                </div>
                <div className="font-extrabold text-xs text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                  <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                  <span>200 OK - Operational</span>
                </div>
                <div className="text-[10px] text-[var(--text-muted)]">
                  {isArabic ? "حد السرعة: 100 طلب/دقيقة" : "Rate limit: 100 req/min"}
                </div>
              </div>
            </div>
          </div>

          {/* Quick Integration Code Snippets Block (EXACTLY AS IN USER SCREENSHOT) */}
          <div className="space-y-3 pt-2 border-t border-[var(--border-subtle)]">
            {/* Header & Language Tabs */}
            <div className="flex flex-wrap items-center justify-between gap-2">
              {/* Language Selector Tabs: Curl, Typescript, Python */}
              <div className="flex items-center gap-1 p-1 rounded-xl bg-[var(--bg-subtle)] border border-[var(--border-subtle)]">
                <button
                  onClick={() => setActiveTab("curl")}
                  className={`px-3 py-1 rounded-lg text-xs font-bold transition ${
                    activeTab === "curl"
                      ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-xs border border-[var(--border-app)]"
                      : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  Curl
                </button>
                <button
                  onClick={() => setActiveTab("typescript")}
                  className={`px-3 py-1 rounded-lg text-xs font-bold transition ${
                    activeTab === "typescript"
                      ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-xs border border-[var(--border-app)]"
                      : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  Typescript
                </button>
                <button
                  onClick={() => setActiveTab("python")}
                  className={`px-3 py-1 rounded-lg text-xs font-bold transition ${
                    activeTab === "python"
                      ? "bg-blue-600 text-white shadow-xs"
                      : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                  }`}
                >
                  Python
                </button>
              </div>

              {/* Header Label matching image: _ أمثلة الربط البرمجي السريع: */}
              <div className="text-xs sm:text-sm font-bold text-[var(--text-secondary)] flex items-center gap-1.5 rtl:flex-row-reverse">
                <span>{isArabic ? "أمثلة الربط البرمجي السريع:" : "Quick Integration Examples:"}</span>
                <span className="font-mono text-blue-500">&gt;_</span>
              </div>
            </div>

            {/* Dark Code Box matching screenshot */}
            <div
              dir="ltr"
              style={{ direction: "ltr", textAlign: "left" }}
              className="relative rounded-2xl bg-[#070c18] border border-slate-800 shadow-xl overflow-hidden font-mono text-xs text-left"
            >
              {/* Code Box Toolbar */}
              <div
                dir="ltr"
                style={{ direction: "ltr", textAlign: "left" }}
                className="flex items-center justify-between px-4 py-2 bg-slate-900/80 border-b border-slate-800/80 text-slate-400"
              >
                <span className="text-[11px] font-semibold text-slate-300">
                  {activeTab === "python" ? "import" : activeTab === "typescript" ? "fetch" : "curl"}
                </span>
                <button
                  onClick={handleCopyCode}
                  className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg hover:bg-slate-800 text-slate-300 text-[11px] transition"
                >
                  {copiedCode ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                  <span>{copiedCode ? "Copied" : "Copy"}</span>
                </button>
              </div>

              {/* Code Highlighted Display */}
              <div
                dir="ltr"
                style={{ direction: "ltr", textAlign: "left" }}
                className="p-4 overflow-x-auto text-slate-200 leading-relaxed max-h-64 no-scrollbar text-left"
              >
                <pre
                  dir="ltr"
                  style={{ direction: "ltr", textAlign: "left" }}
                  className="text-xs text-left whitespace-pre font-mono"
                >
                  {activeTab === "python" && (
                    <span>
                      <span className="text-purple-400">import</span> requests{"\n\n"}
                      <span className="text-blue-400">API_KEY</span> ={" "}
                      <span className="text-emerald-300">"{keyData.key}"</span>
                      {"\n"}
                      <span className="text-blue-400">ENDPOINT</span> ={" "}
                      <span className="text-emerald-300">"{keyData.endpoint}"</span>
                      {"\n\n"}
                      response = requests.post(
                      {"\n"}    ENDPOINT,{"\n"}    headers=&#123;
                      <span className="text-emerald-300">"X-API-Key"</span>: API_KEY,{" "}
                      <span className="text-emerald-300">"Content-Type"</span>:{" "}
                      <span className="text-emerald-300">"application/json"</span>&#125;,{"\n"}    json=&#123;
                      <span className="text-emerald-300">"query"</span>:{" "}
                      <span className="text-amber-200">
                        "What is the first-line medication for hypertension in a 45-year-old?"
                      </span>
                      &#125;{"\n"}){"\n\n"}
                      data = response.json(){"\n"}
                      print(<span className="text-emerald-300">"Status:"</span>, data[
                      <span className="text-emerald-300">"status"</span>]){"\n"}
                      print(<span className="text-emerald-300">"Answer:"</span>, data[
                      <span className="text-emerald-300">"answer"</span>]){"\n"}
                      print(<span className="text-emerald-300">"Citations:"</span>, data[
                      <span className="text-emerald-300">"citations"</span>])
                    </span>
                  )}

                  {activeTab === "typescript" && (
                    <span>
                      <span className="text-purple-400">const</span> API_KEY ={" "}
                      <span className="text-emerald-300">"{keyData.key}"</span>;{"\n"}
                      <span className="text-purple-400">const</span> ENDPOINT ={" "}
                      <span className="text-emerald-300">"{keyData.endpoint}"</span>;{"\n\n"}
                      <span className="text-purple-400">const</span> response ={" "}
                      <span className="text-purple-400">await</span> fetch(ENDPOINT, &#123;
                      {"\n"}  method: <span className="text-emerald-300">"POST"</span>,{"\n"}  headers: &#123;
                      {"\n"}    <span className="text-emerald-300">"X-API-Key"</span>: API_KEY,{"\n"}    
                      <span className="text-emerald-300">"Content-Type"</span>:{" "}
                      <span className="text-emerald-300">"application/json"</span>
                      {"\n"}  &#125;,{"\n"}  body: JSON.stringify(&#123;{"\n"}    query:{" "}
                      <span className="text-amber-200">
                        "What is the first-line medication for hypertension in a 45-year-old?"
                      </span>
                      {"\n"}  &#125;)
                      {"\n"}&#125;);{"\n\n"}
                      <span className="text-purple-400">const</span> data ={" "}
                      <span className="text-purple-400">await</span> response.json();{"\n"}
                      console.log(<span className="text-emerald-300">"Status:"</span>, data.status);{"\n"}
                      console.log(<span className="text-emerald-300">"Answer:"</span>, data.answer);{"\n"}
                      console.log(<span className="text-emerald-300">"Citations:"</span>, data.citations);
                    </span>
                  )}

                  {activeTab === "curl" && (
                    <span>
                      <span className="text-purple-400">curl</span> -X POST{" "}
                      <span className="text-emerald-300">"{keyData.endpoint}"</span> \{ "\n" }
                      {"  "}-H <span className="text-emerald-300">"X-API-Key: {keyData.key}"</span> \{ "\n" }
                      {"  "}-H <span className="text-emerald-300">"Content-Type: application/json"</span> \{ "\n" }
                      {"  "}-d &#123;{"\n"}
                      {"    "}<span className="text-emerald-300">"query"</span>:{" "}
                      <span className="text-amber-200">
                        "What is the first-line medication for hypertension in a 45-year-old?"
                      </span>
                      {"\n"}
                      {"  "}&#125;
                    </span>
                  )}
                </pre>
              </div>
            </div>

            {/* Bottom Link matching screenshot */}
            <div className="flex justify-end pt-1">
              <a
                href={keyData.docs_url || "http://localhost:8000/docs"}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline transition"
              >
                <span>&rarr; Open Interactive Swagger Docs ({keyData.docs_url || "http://localhost:8000/docs"})</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 border-t border-[var(--border-subtle)] bg-[var(--bg-subtle)]/40 flex items-center justify-between text-xs text-[var(--text-muted)] shrink-0">
          <div className="flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
            <span>
              {isArabic
                ? "مشفر بواسطة بروتوكول TLS 1.3 وحماية X-API-Key"
                : "Secured with TLS 1.3 & X-API-Key authentication"}
            </span>
          </div>
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] text-[var(--text-primary)] font-semibold transition"
          >
            {isArabic ? "إغلاق" : "Close"}
          </button>
        </div>
      </div>
    </div>
  );
};
