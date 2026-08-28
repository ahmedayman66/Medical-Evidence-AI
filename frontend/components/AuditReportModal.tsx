"use client";

import React from "react";
import {
  CheckCircle2,
  Download,
  FileCheck,
  Printer,
  QrCode,
  X,
} from "lucide-react";
import { QueryResponse } from "../types";
import { FormattedMarkdown } from "./FormattedMarkdown";

interface AuditReportModalProps {
  response: QueryResponse;
  query: string;
  isOpen: boolean;
  onClose: () => void;
  isArabic: boolean;
}

export const AuditReportModal: React.FC<AuditReportModalProps> = ({
  response,
  query,
  isOpen,
  onClose,
  isArabic,
}) => {
  if (!isOpen) return null;

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadJson = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(response, null, 2));
    const downloadAnchor = document.createElement("a");
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `clinical_audit_${response.request_id || "record"}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  const currentDate = new Date().toLocaleDateString(isArabic ? "ar-EG" : "en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  const isQueryArabic = Boolean(query && /[\u0600-\u06FF]/.test(query));

  const getStatusLabel = (st: string) => {
    if (!isArabic) return st.toUpperCase();
    switch (st.toLowerCase()) {
      case "answered":
        return "تمت الإجابة بنجاح";
      case "insufficient_evidence":
        return "أدلة غير كافية";
      case "out_of_scope":
        return "خارج النطاق الطبي";
      default:
        return st;
    }
  };

  const getConfidenceLabel = (level?: string) => {
    if (!level) return "N/A";
    if (!isArabic) return level.toUpperCase();
    switch (level.toLowerCase()) {
      case "high":
        return "عالية (High)";
      case "medium":
        return "متوسطة (Med)";
      case "low":
        return "منخفضة (Low)";
      default:
        return level;
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/70 backdrop-blur-sm animate-fadeIn print:p-0 print:bg-white">
      <div
        dir={isArabic ? "rtl" : "ltr"}
        className={`relative w-full max-w-4xl max-h-[90vh] bg-[var(--bg-surface)] border border-[var(--border-app)] rounded-2xl shadow-2xl overflow-y-auto p-6 md:p-8 space-y-6 text-[var(--text-primary)] print:shadow-none print:border-none print:max-h-none ${
          isArabic ? "arabic-font" : ""
        }`}
      >
        {/* Header Actions */}
        <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-4 print:border-b-2 print:border-slate-800">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-xl bg-blue-500/10 text-blue-600 dark:text-blue-400 print:bg-slate-100">
              <FileCheck className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-lg font-bold text-[var(--text-primary)]">
                {isArabic ? "تقرير تدقيق الأدلة السريرية" : "Clinical Evidence Audit Report"}
              </h3>
              <p className="text-xs text-[var(--text-muted)]">
                {isArabic ? "سجل تدقيق معتمد" : "Audit Record"} • {response.request_id} • {currentDate}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2 print:hidden">
            <button
              onClick={handleDownloadJson}
              className="px-3 py-2 rounded-xl bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-xs font-semibold text-[var(--text-secondary)] transition flex items-center gap-1.5 border border-[var(--border-app)]"
              title={isArabic ? "تحميل بيانات التقرير JSON" : "Download JSON Record"}
            >
              <Download className="w-3.5 h-3.5" />
              <span>{isArabic ? "تصدير JSON" : "Export JSON"}</span>
            </button>

            <button
              onClick={handlePrint}
              className="clinical-btn-primary py-2 px-3.5 text-xs font-semibold"
              title={isArabic ? "طباعة أو حفظ التقرير PDF" : "Print or Save as PDF"}
            >
              <Printer className="w-4 h-4" />
              <span>{isArabic ? "طباعة / PDF" : "Print / PDF"}</span>
            </button>

            <button
              onClick={onClose}
              className="p-2 rounded-xl border border-[var(--border-app)] text-[var(--text-muted)] hover:text-[var(--text-primary)] transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="space-y-6">
          {/* Metadata Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-4 rounded-xl bg-[var(--bg-subtle)] border border-[var(--border-app)] text-xs">
            <div>
              <span className="text-[var(--text-muted)] block">{isArabic ? "حالة الإجابة:" : "Answer Status:"}</span>
              <span className="font-bold uppercase text-[var(--text-primary)]">{getStatusLabel(response.status)}</span>
            </div>
            <div>
              <span className="text-[var(--text-muted)] block">{isArabic ? "درجة الموثوقية:" : "Confidence Level:"}</span>
              <span className="font-bold uppercase text-emerald-600 dark:text-emerald-400">
                {getConfidenceLabel(response.confidence?.level)}
              </span>
            </div>
            <div>
              <span className="text-[var(--text-muted)] block">{isArabic ? "زمن الاستجابة:" : "Latency:"}</span>
              <span className="font-mono text-[var(--text-primary)]">{response.latency_ms} ms</span>
            </div>
            <div>
              <span className="text-[var(--text-muted)] block">{isArabic ? "المراجع الموثقة:" : "Citations:"}</span>
              <span className="font-bold text-blue-600 dark:text-blue-400">{response.citations.length} {isArabic ? "مراجع معتمدة" : "Verified"}</span>
            </div>
          </div>

          {/* Clinical Query */}
          <div className="space-y-1">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--text-muted)]">
              {isArabic ? "السؤال السريري المطروح:" : "Clinical Inquiry Query:"}
            </span>
            <div
              dir={isQueryArabic ? "rtl" : "ltr"}
              className={`p-3.5 rounded-xl bg-[var(--bg-subtle)] border border-[var(--border-app)] text-sm font-medium leading-relaxed ${
                isQueryArabic ? "arabic-font text-right" : "text-left"
              }`}
            >
              {query}
            </div>
          </div>

          {/* Answer */}
          <div className="space-y-1">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--text-muted)]">
              {isArabic ? "الإجابة السريرية المثبتة بالأدلة:" : "Grounded Guideline Synthesis:"}
            </span>
            <div className="p-4 rounded-xl bg-blue-500/5 border border-blue-500/20 text-sm leading-relaxed">
              <FormattedMarkdown content={response.answer || ""} isArabic={isArabic} />
            </div>
          </div>

          {/* Claims List */}
          {response.claims && response.claims.length > 0 && (
            <div className="space-y-2">
              <span className="text-xs font-bold uppercase tracking-wider text-[var(--text-muted)]">
                {isArabic ? "تفصيل توثيق الادعاءات السريرية:" : "Claim Verification Breakdown:"}
              </span>
              <div className="space-y-1.5">
                {response.claims.map((claim, idx) => {
                  const isClaimAr = Boolean(claim.claim && /[\u0600-\u06FF]/.test(claim.claim));
                  return (
                    <div
                      key={idx}
                      dir={isClaimAr ? "rtl" : "ltr"}
                      className={`p-3 rounded-lg bg-[var(--bg-subtle)] text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2 ${
                        isClaimAr ? "arabic-font text-right" : "text-left"
                      }`}
                    >
                      <div className="flex items-start gap-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                        <span className="leading-relaxed">{claim.claim}</span>
                      </div>
                      <div className="flex items-center gap-1 shrink-0">
                        {claim.evidence_ids.map((eid, i) => (
                          <span key={i} className="px-2 py-0.5 rounded text-[10px] font-mono bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 border border-[var(--border-app)]">
                            {eid}
                          </span>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Footer & QR */}
          <div className="p-4 rounded-xl bg-[var(--bg-subtle)] flex items-center justify-between gap-4 text-xs text-[var(--text-muted)]">
            <div className="flex items-center gap-3">
              <QrCode className="w-7 h-7 text-blue-600 dark:text-blue-400" />
              <div>
                <span className="font-bold text-[var(--text-primary)] block">
                  {isArabic ? "سجل دعم القرار السريري المعتمد" : "Verified Decision Support Record"}
                </span>
                <span>
                  {isArabic
                    ? "موثق ومطابق لنصوص إرشادات NICE NG136 ومنظمة الصحة العالمية WHO 2021"
                    : "Traceable against NICE NG136 & WHO 2021 Corpus"}
                </span>
              </div>
            </div>
            <div className="text-right rtl:text-left text-[11px]">
              <span>{isArabic ? "مخصص لدعم قرار الممارس الصحي" : "For Healthcare Professional Decision Support"}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
