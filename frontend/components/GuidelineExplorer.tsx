"use client";

import React, { useState } from "react";
import {
  BookOpen,
  ChevronRight,
  Search,
} from "lucide-react";
import { Citation } from "../types";

interface GuidelineExplorerProps {
  onSelectEvidence: (citation: Citation) => void;
  isArabic: boolean;
}

interface GuidelineItem {
  id: string;
  org: string;
  title: string;
  year: string;
  isActive: boolean;
  summary: string;
  summaryAr: string;
  recommendations: {
    section: string;
    titleEn: string;
    titleAr: string;
    citation: Citation;
  }[];
}

const GUIDELINES: GuidelineItem[] = [
  {
    id: "nice_ng136",
    org: "NICE (بريطانيا)",
    title: "NICE NG136: Hypertension in Adults",
    year: "2023",
    isActive: true,
    summary: "Official UK guideline for stepped hypertension pharmacological treatment, ABPM thresholds, and targets.",
    summaryAr: "الدليل الإرشادي البريطاني المعتمد لمسارات علاج الضغط المتدرج (Step 1-4) ومعايير التشخيص بالمراقبة المتنقلة.",
    recommendations: [
      {
        section: "§ 1.4.19",
        titleEn: "Step 1: Treatment for adults <55 without diabetes (ACEi / ARB)",
        titleAr: "الخطوة الأولى: علاج البالغين < 55 سنة بدون سكري (ACEi أو ARB)",
        citation: {
          evidence_id: "nice_ng136_c013",
          document_name: "NICE NG136",
          organization: "NICE",
          section_number: "1.4.19",
          section_title: "Treating and monitoring hypertension",
          page_numbers: [18, 19],
          recommendation_ids: ["1.4.19", "1.4.20"],
        },
      },
      {
        section: "§ 1.4.20",
        titleEn: "Step 1: Treatment for adults ≥55 or Black origin (CCB)",
        titleAr: "الخطوة الأولى: لمن هم ≥ 55 سنة أو من أصل أفريقي (CCB)",
        citation: {
          evidence_id: "nice_ng136_c013",
          document_name: "NICE NG136",
          organization: "NICE",
          section_number: "1.4.20",
          section_title: "Step 1 drug choices",
          page_numbers: [19],
          recommendation_ids: ["1.4.20"],
        },
      },
      {
        section: "§ 1.4.26",
        titleEn: "Step 4: Resistant hypertension & potassium-guided spironolactone",
        titleAr: "الخطوة الرابعة: علاج الضغط المقاوم والسبيرونولاكتون حسب البوتاسيوم",
        citation: {
          evidence_id: "nice_ng136_c014",
          document_name: "NICE NG136",
          organization: "NICE",
          section_number: "1.4.26",
          section_title: "Resistant hypertension: Step 4 treatment",
          page_numbers: [21],
          recommendation_ids: ["1.4.26"],
        },
      },
      {
        section: "§ 1.2.8",
        titleEn: "Diagnostic thresholds: Clinic vs Daytime ABPM",
        titleAr: "معايير التشخيص: قياس العيادة مقابل القياس المتنقل (ABPM)",
        citation: {
          evidence_id: "nice_ng136_c004",
          document_name: "NICE NG136",
          organization: "NICE",
          section_number: "1.2.8",
          section_title: "Diagnosing hypertension",
          page_numbers: [9, 10],
          recommendation_ids: ["1.2.8"],
        },
      },
    ],
  },
  {
    id: "who_2021",
    org: "WHO (منظمة الصحة العالمية)",
    title: "WHO 2021: Pharmacological Treatment of Hypertension",
    year: "2021",
    isActive: true,
    summary: "Global recommendations on core drug classes (Thiazide, CCB, ACEi/ARB) and combination therapy.",
    summaryAr: "الإرشادات العالمية لمنظمة الصحة العالمية: 3 فئات دوائية أساسية واستراتيجية الحبة الواحدة المركبة.",
    recommendations: [
      {
        section: "§ 3.4",
        titleEn: "Three core initial drug classes (Thiazide, CCB, ACEi/ARB)",
        titleAr: "الفئات الدوائية الأساسية الثلاث للبدء في العلاج",
        citation: {
          evidence_id: "who_2021_c001",
          document_name: "WHO 2021",
          organization: "WHO",
          section_number: "3.4",
          section_title: "Drug classes to be used as first-line agents",
          page_numbers: [23, 24],
          recommendation_ids: ["3.4"],
        },
      },
      {
        section: "§ 3.5",
        titleEn: "Dual combination therapy (Single-Pill Combinations)",
        titleAr: "العلاج المزدوج المركب (حبة واحدة تجمع دوائين)",
        citation: {
          evidence_id: "who_2021_c002",
          document_name: "WHO 2021",
          organization: "WHO",
          section_number: "3.5",
          section_title: "Combination therapy",
          page_numbers: [26],
          recommendation_ids: ["3.5"],
        },
      },
    ],
  },
  {
    id: "esc_esh_2024",
    org: "ESC / ESH (أوروبا)",
    title: "ESC/ESH Hypertension Management Guidelines",
    year: "2024",
    isActive: false,
    summary: "European clinical consensus for cardiovascular risk and out-of-office blood pressure monitoring.",
    summaryAr: "إرشادات الجمعية الأوروبية لأمراض القلب لتقييم المخاطر القلبية والعلاج الحديث.",
    recommendations: [],
  },
  {
    id: "aha_acc_2023",
    org: "AHA / ACC (أمريكا)",
    title: "AHA/ACC High Blood Pressure Clinical Practice Guidelines",
    year: "2023",
    isActive: false,
    summary: "American guideline defining hypertension thresholds at 130/80 mmHg and ASCVD risk stratification.",
    summaryAr: "إرشادات جمعية القلب الأمريكية (معيار تشخيص الضغط عند 130/80 ملم زئبق).",
    recommendations: [],
  },
];

export const GuidelineExplorer: React.FC<GuidelineExplorerProps> = ({
  onSelectEvidence,
  isArabic,
}) => {
  const [filter, setFilter] = useState<string>("ALL");
  const [search, setSearch] = useState<string>("");

  const filtered = GUIDELINES.filter((item) => {
    if (filter === "ACTIVE" && !item.isActive) return false;
    if (filter === "PIPELINE" && item.isActive) return false;
    if (search.trim() !== "") {
      const q = search.toLowerCase();
      const matchTitle = item.title.toLowerCase().includes(q) || item.summary.toLowerCase().includes(q) || item.summaryAr.includes(q);
      const matchRec = item.recommendations.some(
        (r) => r.section.toLowerCase().includes(q) || r.titleEn.toLowerCase().includes(q) || r.titleAr.includes(q)
      );
      return matchTitle || matchRec;
    }
    return true;
  });

  return (
    <div className={`max-w-5xl mx-auto space-y-6 ${isArabic ? "arabic-font" : ""}`} dir={isArabic ? "rtl" : "ltr"}>
      {/* Clean Top Bar */}
      <div className="clinical-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-[var(--text-primary)] flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            <span>{isArabic ? "مكتبة الأدلة والإرشادات الطبية" : "Clinical Guideline Library"}</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            {isArabic
              ? "تصفح بنود الإرشادات السريرية المعتمدة واعرض نصوصها الأصلية بنقرة واحدة."
              : "Explore official hypertension guidelines and inspect verified evidence excerpts."}
          </p>
        </div>

        {/* Filter Pills */}
        <div className="flex items-center gap-1.5 p-1 bg-[var(--bg-subtle)] rounded-xl border border-[var(--border-subtle)] shrink-0">
          <button
            onClick={() => setFilter("ALL")}
            className={`px-3 py-1 rounded-lg text-xs font-semibold transition ${
              filter === "ALL"
                ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-xs border border-[var(--border-app)]"
                : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            {isArabic ? "الكل" : "All"}
          </button>
          <button
            onClick={() => setFilter("ACTIVE")}
            className={`px-3 py-1 rounded-lg text-xs font-semibold transition ${
              filter === "ACTIVE"
                ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-xs border border-[var(--border-app)]"
                : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            {isArabic ? "المعتمدة حالياً" : "Active"}
          </button>
          <button
            onClick={() => setFilter("PIPELINE")}
            className={`px-3 py-1 rounded-lg text-xs font-semibold transition ${
              filter === "PIPELINE"
                ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-xs border border-[var(--border-app)]"
                : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            {isArabic ? "قادمة قريباً" : "Upcoming"}
          </button>
        </div>
      </div>

      {/* Search Input */}
      <div className="relative">
        <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)] rtl:right-3.5 rtl:left-auto" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder={
            isArabic
              ? "ابحث برقم البند (مثال: 1.4.19) أو كلمة مثل (step 1, potassium, diabetes)..."
              : "Search by recommendation (§1.4.19), drug, or clinical topic..."
          }
          className="clinical-input w-full pl-10 pr-4 py-2.5 text-xs font-medium rtl:pr-10 rtl:pl-4 shadow-xs"
        />
      </div>

      {/* Guidelines Clean Cards Grid */}
      <div className="space-y-4">
        {filtered.map((item) => (
          <div
            key={item.id}
            className={`clinical-card p-5 space-y-3.5 transition-all ${
              item.isActive ? "border-[var(--border-app)] shadow-xs" : "border-dashed opacity-70"
            }`}
          >
            {/* Top Row: Org + Title + Status */}
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="px-2.5 py-0.5 rounded-md text-[11px] font-bold font-mono bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
                    {item.org}
                  </span>
                  <span className="text-xs text-[var(--text-muted)] font-medium">({item.year})</span>
                </div>
                <h3 className="text-sm font-bold text-[var(--text-primary)]">{item.title}</h3>
                <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                  {isArabic ? item.summaryAr : item.summary}
                </p>
              </div>

              <span
                className={`px-2.5 py-1 rounded-lg text-[10px] font-bold uppercase shrink-0 ${
                  item.isActive
                    ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20"
                    : "bg-slate-500/10 text-slate-500 border border-slate-500/20"
                }`}
              >
                {item.isActive ? (isArabic ? "مفعل وموثق" : "Active") : (isArabic ? "قريباً" : "Upcoming")}
              </span>
            </div>

            {/* Recommendations List (Only for Active Guidelines) */}
            {item.isActive && item.recommendations.length > 0 && (
              <div className="pt-2 border-t border-[var(--border-subtle)] space-y-1.5">
                <span className="text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)] block mb-1">
                  {isArabic ? "أهم التوصيات والبنود المفهرسة:" : "Indexed Recommendations:"}
                </span>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  {item.recommendations.map((rec, rIdx) => (
                    <button
                      key={rIdx}
                      onClick={() => onSelectEvidence(rec.citation)}
                      className="p-2.5 rounded-xl bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] transition text-left rtl:text-right flex items-center justify-between gap-2 text-xs group border border-transparent hover:border-blue-500/30"
                    >
                      <div className="min-w-0">
                        <span className="font-mono font-bold text-blue-600 dark:text-blue-400 text-[11px] block">
                          {rec.section}
                        </span>
                        <span className="font-medium text-[var(--text-primary)] truncate text-[11px] block">
                          {isArabic ? rec.titleAr : rec.titleEn}
                        </span>
                      </div>
                      <ChevronRight className="w-3.5 h-3.5 text-[var(--text-muted)] group-hover:text-blue-500 transition shrink-0 rtl:rotate-180" />
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
};
