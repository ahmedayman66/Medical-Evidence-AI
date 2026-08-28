"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  BookOpen,
  Brain,
  CheckCircle2,
  ChevronDown,
  FileCheck,
  Heart,
  Hospital,
  Lock,
  Pill,
  Search,
  Shield,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  UserPlus,
  Zap,
} from "lucide-react";

/* ────────────────────────────────────────────────────────
   Animated Counter Hook
   ──────────────────────────────────────────────────────── */
function useAnimatedCounter(end: number, duration: number = 2000, start: number = 0) {
  const [value, setValue] = useState(start);
  const ref = useRef<HTMLDivElement>(null);
  const hasAnimated = useRef(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting && !hasAnimated.current) {
          hasAnimated.current = true;
          const startTime = performance.now();
          const animate = (now: number) => {
            const elapsed = now - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            setValue(Math.floor(start + (end - start) * eased));
            if (progress < 1) requestAnimationFrame(animate);
          };
          requestAnimationFrame(animate);
        }
      },
      { threshold: 0.3 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, [end, duration, start]);

  return { value, ref };
}

/* ────────────────────────────────────────────────────────
   Fade-in on scroll hook
   ──────────────────────────────────────────────────────── */
function useFadeInOnScroll() {
  const ref = useRef<HTMLDivElement>(null);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) setIsVisible(true);
      },
      { threshold: 0.15 }
    );
    if (ref.current) observer.observe(ref.current);
    return () => observer.disconnect();
  }, []);

  return { ref, isVisible };
}

/* ────────────────────────────────────────────────────────
   MAIN COMPONENT
   ──────────────────────────────────────────────────────── */
interface LandingHeroProps {
  isArabic: boolean;
}

export const LandingHero: React.FC<LandingHeroProps> = ({ isArabic }) => {
  const [mounted, setMounted] = useState(false);
  useEffect(() => { setMounted(true); }, []);

  /* --- animated stats --- */
  const stat1 = useAnimatedCounter(2847, 2200);
  const stat2 = useAnimatedCounter(98, 2400);
  const stat3 = useAnimatedCounter(150, 2000);
  const stat4 = useAnimatedCounter(3, 1800);

  /* --- scroll reveal sections --- */
  const pillarsSection = useFadeInOnScroll();
  const guidelinesSection = useFadeInOnScroll();
  const statsSection = useFadeInOnScroll();
  const ctaSection = useFadeInOnScroll();

  /* ── data ── */
  const clinicalPillars = [
    {
      icon: Search,
      gradient: "from-blue-500 to-cyan-400",
      glowColor: "blue",
      titleEn: "Verified Guideline Retrieval",
      titleAr: "استرجاع الأدلة والبروتوكولات المعتمدة",
      descEn:
        "Instant search across official NICE NG136 and WHO 2021 protocols with traceable paragraph-level citations.",
      descAr:
        "بحث سريري مباشر في نصوص وتوصيات NG136 ومنظمة الصحة العالمية مع إسناد حتمي للفقرات الرسمية.",
      badgeEn: "Evidence Search",
      badgeAr: "بحث الأدلة",
    },
    {
      icon: Stethoscope,
      gradient: "from-violet-500 to-purple-400",
      glowColor: "violet",
      titleEn: "Patient Vignette & Staging Simulator",
      titleAr: "محاكي الحالات السريرية وتحديد الخطوات",
      descEn:
        "Step-by-step guideline stratification (Steps 1–4), first-line drug selection, and target BP thresholds based on age.",
      descAr:
        "تصنيف مراحل الضغط وتحديد أدوية الخطوة الأولى وضغط الدم المستهدف بحسب العمر والسكري.",
      badgeEn: "Case Simulation",
      badgeAr: "محاكاة الحالات",
    },
    {
      icon: ShieldCheck,
      gradient: "from-emerald-500 to-teal-400",
      glowColor: "emerald",
      titleEn: "Deterministic Safety Guardrails",
      titleAr: "جدران الأمان وحظر موانع الاستعمال",
      descEn:
        "Automated interception of pregnancy contraindications (ACEi/ARBs) and immediate routing to NICE NG133.",
      descAr:
        "كشف وحظر تلقائي لأدوية ضغط الدم المحظورة في الحمل والتحويل التلقائي لبروتوكول NG133.",
      badgeEn: "Clinical Safety",
      badgeAr: "الأمان السريري",
    },
    {
      icon: FileCheck,
      gradient: "from-amber-500 to-orange-400",
      glowColor: "amber",
      titleEn: "Clinical Audit Trail & Export",
      titleAr: "سجل التدقيق الطبي وتصدير التقارير",
      descEn:
        "Generate stamped, printable A4 clinical audit reports with verified claim mapping and bilingual narration.",
      descAr:
        "تصدير تقارير تدقيق سريرية رسمية بصيغة PDF و JSON مع باركود الاعتماد والقراءة الصوتية.",
      badgeEn: "Audit & Export",
      badgeAr: "التدقيق والتصدير",
    },
  ];

  const officialGuidelines = [
    {
      code: "NICE NG136",
      titleEn: "Hypertension in Adults: Diagnosis & Management",
      titleAr: "تشخيص وعلاج ارتفاع ضغط الدم لدى البالغين",
      orgEn: "National Institute for Health and Care Excellence (UK)",
      orgAr: "المعهد الوطني للصحة وجودة الرعاية",
      statusEn: "Primary Guideline Corpus",
      statusAr: "المرجع الأساسي المعتمد",
      accent: "blue",
    },
    {
      code: "WHO 2021",
      titleEn: "Pharmacological Treatment of Hypertension in Adults",
      titleAr: "العلاج الدوائي لارتفاع ضغط الدم لدى البالغين",
      orgEn: "World Health Organization",
      orgAr: "منظمة الصحة العالمية",
      statusEn: "Global Practice Standard",
      statusAr: "المعيار العالمي المعتمد",
      accent: "teal",
    },
    {
      code: "NICE NG133",
      titleEn: "Hypertension in Pregnancy: Diagnosis & Management",
      titleAr: "ارتفاع ضغط الدم أثناء الحمل والولادة",
      orgEn: "NICE Obstetric Safety Protocol",
      orgAr: "بروتوكول سلامة الحوامل - NICE",
      statusEn: "Safety Router Integration",
      statusAr: "بروتوكول موانع الاستعمال",
      accent: "rose",
    },
  ];

  return (
    <div
      dir={isArabic ? "rtl" : "ltr"}
      className={`relative overflow-hidden ${isArabic ? "arabic-font" : ""}`}
    >
      {/* ═══════════ ANIMATED BACKGROUND ═══════════ */}
      <div className="absolute inset-0 pointer-events-none overflow-hidden">
        {/* Gradient orbs */}
        <div
          className="absolute w-[700px] h-[700px] rounded-full opacity-[0.07] dark:opacity-[0.12] blur-[120px]"
          style={{
            background: "radial-gradient(circle, #3b82f6, transparent 70%)",
            top: "-15%",
            left: "10%",
            animation: "orbFloat1 18s ease-in-out infinite",
          }}
        />
        <div
          className="absolute w-[500px] h-[500px] rounded-full opacity-[0.06] dark:opacity-[0.10] blur-[100px]"
          style={{
            background: "radial-gradient(circle, #8b5cf6, transparent 70%)",
            bottom: "10%",
            right: "5%",
            animation: "orbFloat2 22s ease-in-out infinite",
          }}
        />
        <div
          className="absolute w-[400px] h-[400px] rounded-full opacity-[0.05] dark:opacity-[0.08] blur-[90px]"
          style={{
            background: "radial-gradient(circle, #10b981, transparent 70%)",
            top: "50%",
            left: "50%",
            animation: "orbFloat3 15s ease-in-out infinite",
          }}
        />
        {/* Grid pattern */}
        <div
          className="absolute inset-0 opacity-[0.015] dark:opacity-[0.03]"
          style={{
            backgroundImage: `linear-gradient(var(--text-muted) 1px, transparent 1px),
                              linear-gradient(90deg, var(--text-muted) 1px, transparent 1px)`,
            backgroundSize: "80px 80px",
          }}
        />
      </div>

      {/* ═══════════ HERO SECTION ═══════════ */}
      <section className="relative z-10 pt-16 sm:pt-24 pb-16 px-4 sm:px-6 lg:px-8 max-w-6xl mx-auto">
        <div
          className={`text-center space-y-7 transition-all duration-1000 ${
            mounted ? "opacity-100 translate-y-0" : "opacity-0 translate-y-8"
          }`}
        >
          {/* Floating badge */}
          <div className="inline-flex items-center gap-2.5 px-4 py-2 rounded-full bg-[var(--bg-surface)] border border-[var(--border-app)] text-[var(--text-secondary)] text-xs font-semibold shadow-lg backdrop-blur-sm">
            <div className="relative flex items-center justify-center">
              <span className="absolute w-2 h-2 rounded-full bg-emerald-500 animate-ping opacity-75" />
              <span className="relative w-2 h-2 rounded-full bg-emerald-500" />
            </div>
            <span>
              {isArabic
                ? "نظام ذكاء اصطناعي سريري — يعمل الآن"
                : "AI-Powered Clinical Decision Support — Live"}
            </span>
            <Sparkles className="w-3.5 h-3.5 text-amber-500" />
          </div>

          {/* Main headline */}
          <h1 className="text-4xl sm:text-5xl lg:text-6xl xl:text-7xl font-extrabold tracking-tight leading-[1.1]">
            {isArabic ? (
              <>
                <span className="text-[var(--text-primary)]">
                  أدلة سريرية موثوقة
                </span>
                <br />
                <span className="bg-gradient-to-r from-blue-600 via-indigo-500 to-violet-500 bg-clip-text text-transparent">
                  بقوة الذكاء الاصطناعي
                </span>
              </>
            ) : (
              <>
                <span className="text-[var(--text-primary)]">
                  Evidence-Based Medicine
                </span>
                <br />
                <span className="bg-gradient-to-r from-blue-600 via-indigo-500 to-violet-500 bg-clip-text text-transparent">
                  Powered by AI
                </span>
              </>
            )}
          </h1>

          {/* Subtitle */}
          <p className="text-base sm:text-lg text-[var(--text-secondary)] leading-relaxed max-w-2xl mx-auto">
            {isArabic
              ? "منصة ذكاء اصطناعي متخصصة في إرشادات ارتفاع ضغط الدم من NICE و WHO. استعلم، حاكِ حالات سريرية، ودقق سلامة العلاج — كل شيء مُسنَد بالأدلة."
              : "A specialized AI platform for adult hypertension guidelines from NICE & WHO. Query evidence, simulate patient cases, and verify drug safety — all fully grounded in official protocols."}
          </p>

          {/* CTA buttons */}
          <div className="pt-4 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/login"
              className="group relative inline-flex items-center gap-2.5 px-7 py-3.5 rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 text-white text-sm font-bold shadow-xl shadow-blue-500/25 hover:shadow-blue-500/40 hover:scale-[1.02] active:scale-[0.98] transition-all duration-200"
            >
              <Lock className="w-4 h-4" />
              <span>
                {isArabic
                  ? "ابدأ الاستشارة السريرية"
                  : "Start Clinical Consultation"}
              </span>
              <ArrowRight className="w-4 h-4 rtl:rotate-180 group-hover:translate-x-0.5 rtl:group-hover:-translate-x-0.5 transition-transform" />
              {/* Glow effect */}
              <div className="absolute inset-0 rounded-2xl bg-gradient-to-r from-blue-600 to-indigo-600 blur-xl opacity-0 group-hover:opacity-30 transition-opacity -z-10" />
            </Link>

            <Link
              href="/register"
              className="group inline-flex items-center gap-2.5 px-7 py-3.5 rounded-2xl bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] text-[var(--text-primary)] text-sm font-bold border border-[var(--border-app)] hover:border-blue-500/30 shadow-lg hover:shadow-xl transition-all duration-200"
            >
              <UserPlus className="w-4 h-4 text-blue-600 dark:text-blue-400" />
              <span>
                {isArabic
                  ? "إنشاء حساب طبيب"
                  : "Create Clinician Account"}
              </span>
            </Link>
          </div>

          {/* Trust signals */}
          <div className="pt-4 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs text-[var(--text-muted)]">
            <span className="inline-flex items-center gap-1.5">
              <Shield className="w-3.5 h-3.5 text-emerald-500" />
              {isArabic ? "HIPAA متوافق" : "HIPAA Compliant"}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Zap className="w-3.5 h-3.5 text-amber-500" />
              {isArabic ? "استجابة أقل من ثانية" : "Sub-second Response"}
            </span>
            <span className="inline-flex items-center gap-1.5">
              <Brain className="w-3.5 h-3.5 text-violet-500" />
              {isArabic ? "مدعوم بـ Gemini AI" : "Powered by Gemini AI"}
            </span>
          </div>
        </div>

        {/* Scroll indicator */}
        <div className="flex justify-center pt-12">
          <div className="animate-bounce text-[var(--text-muted)]">
            <ChevronDown className="w-5 h-5" />
          </div>
        </div>
      </section>

      {/* ═══════════ LIVE STATS BAR ═══════════ */}
      <section
        ref={statsSection.ref}
        className={`relative z-10 py-12 px-4 sm:px-6 transition-all duration-700 ${
          statsSection.isVisible
            ? "opacity-100 translate-y-0"
            : "opacity-0 translate-y-10"
        }`}
      >
        <div className="max-w-5xl mx-auto">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {/* Stat 1 - Evidence Chunks */}
            <div
              ref={stat1.ref}
              className="relative group p-5 rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-app)] hover:border-blue-500/30 transition-all duration-300 hover:shadow-lg text-center"
            >
              <div className="inline-flex p-2.5 rounded-xl bg-blue-500/10 mb-3">
                <BookOpen className="w-5 h-5 text-blue-500" />
              </div>
              <div className="text-3xl sm:text-4xl font-extrabold text-[var(--text-primary)] tracking-tight">
                {stat1.value.toLocaleString()}+
              </div>
              <div className="text-xs text-[var(--text-muted)] mt-1 font-medium">
                {isArabic ? "فقرة أدلة مفهرسة" : "Evidence Chunks Indexed"}
              </div>
            </div>

            {/* Stat 2 - Citation Accuracy */}
            <div ref={stat2.ref} className="relative group p-5 rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-app)] hover:border-emerald-500/30 transition-all duration-300 hover:shadow-lg text-center">
              <div className="inline-flex p-2.5 rounded-xl bg-emerald-500/10 mb-3">
                <CheckCircle2 className="w-5 h-5 text-emerald-500" />
              </div>
              <div className="text-3xl sm:text-4xl font-extrabold text-[var(--text-primary)] tracking-tight">
                {stat2.value}%
              </div>
              <div className="text-xs text-[var(--text-muted)] mt-1 font-medium">
                {isArabic ? "دقة الاستشهاد" : "Citation Accuracy"}
              </div>
            </div>

            {/* Stat 3 - Clinical Topics */}
            <div ref={stat3.ref} className="relative group p-5 rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-app)] hover:border-violet-500/30 transition-all duration-300 hover:shadow-lg text-center">
              <div className="inline-flex p-2.5 rounded-xl bg-violet-500/10 mb-3">
                <Stethoscope className="w-5 h-5 text-violet-500" />
              </div>
              <div className="text-3xl sm:text-4xl font-extrabold text-[var(--text-primary)] tracking-tight">
                {stat3.value}+
              </div>
              <div className="text-xs text-[var(--text-muted)] mt-1 font-medium">
                {isArabic ? "موضوع سريري مغطى" : "Clinical Topics Covered"}
              </div>
            </div>

            {/* Stat 4 - Official Guidelines */}
            <div ref={stat4.ref} className="relative group p-5 rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-app)] hover:border-amber-500/30 transition-all duration-300 hover:shadow-lg text-center">
              <div className="inline-flex p-2.5 rounded-xl bg-amber-500/10 mb-3">
                <FileCheck className="w-5 h-5 text-amber-500" />
              </div>
              <div className="text-3xl sm:text-4xl font-extrabold text-[var(--text-primary)] tracking-tight">
                {stat4.value}
              </div>
              <div className="text-xs text-[var(--text-muted)] mt-1 font-medium">
                {isArabic ? "إرشادات رسمية معتمدة" : "Official Guidelines"}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ═══════════ CLINICAL WORKFLOW MODULES ═══════════ */}
      <section
        ref={pillarsSection.ref}
        className={`relative z-10 py-16 px-4 sm:px-6 lg:px-8 transition-all duration-700 ${
          pillarsSection.isVisible
            ? "opacity-100 translate-y-0"
            : "opacity-0 translate-y-10"
        }`}
      >
        <div className="max-w-6xl mx-auto space-y-8">
          {/* Section header */}
          <div className="text-center space-y-3">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-blue-500/10 text-blue-600 dark:text-blue-400 text-xs font-bold">
              <Activity className="w-3.5 h-3.5" />
              {isArabic ? "القدرات السريرية" : "Clinical Capabilities"}
            </div>
            <h2 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold text-[var(--text-primary)] tracking-tight">
              {isArabic
                ? "ركائز المنظومة السريرية"
                : "Core Clinical Workflow Modules"}
            </h2>
            <p className="text-sm text-[var(--text-secondary)] max-w-xl mx-auto">
              {isArabic
                ? "أدوات متكاملة مصممة لدعم القرار السريري بدقة وسرعة"
                : "Integrated tools designed to support clinical decisions with precision and speed"}
            </p>
          </div>

          {/* Pillar cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {clinicalPillars.map((p, idx) => {
              const Icon = p.icon;
              return (
                <Link
                  key={idx}
                  href="/login"
                  className="group relative p-6 rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-app)] hover:border-blue-500/30 transition-all duration-300 hover:shadow-xl hover:-translate-y-1 block overflow-hidden"
                >
                  {/* Subtle gradient glow on hover */}
                  <div
                    className={`absolute -top-20 -right-20 rtl:-left-20 rtl:right-auto w-40 h-40 rounded-full bg-gradient-to-br ${p.gradient} opacity-0 group-hover:opacity-[0.07] blur-3xl transition-opacity duration-500`}
                  />

                  <div className="relative space-y-4">
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-3">
                        <div
                          className={`p-3 rounded-xl bg-gradient-to-br ${p.gradient} shadow-lg`}
                        >
                          <Icon className="w-5 h-5 text-white" />
                        </div>
                        <div>
                          <h3 className="text-sm font-bold text-[var(--text-primary)]">
                            {isArabic ? p.titleAr : p.titleEn}
                          </h3>
                        </div>
                      </div>
                      <span className="px-2.5 py-1 rounded-lg text-[10px] font-bold bg-[var(--bg-subtle)] border border-[var(--border-app)] text-[var(--text-muted)] shrink-0">
                        {isArabic ? p.badgeAr : p.badgeEn}
                      </span>
                    </div>
                    <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
                      {isArabic ? p.descAr : p.descEn}
                    </p>
                    <div className="flex items-center gap-1.5 text-xs font-semibold text-blue-600 dark:text-blue-400 group-hover:gap-2.5 transition-all">
                      <span>{isArabic ? "ابدأ الآن" : "Get started"}</span>
                      <ArrowRight className="w-3.5 h-3.5 rtl:rotate-180" />
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      {/* ═══════════ OFFICIAL GUIDELINES ═══════════ */}
      <section
        ref={guidelinesSection.ref}
        className={`relative z-10 py-16 px-4 sm:px-6 lg:px-8 transition-all duration-700 ${
          guidelinesSection.isVisible
            ? "opacity-100 translate-y-0"
            : "opacity-0 translate-y-10"
        }`}
      >
        <div className="max-w-6xl mx-auto space-y-8">
          {/* Section header */}
          <div className="text-center space-y-3">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 text-xs font-bold">
              <Hospital className="w-3.5 h-3.5" />
              {isArabic ? "المراجع المعتمدة" : "Verified Sources"}
            </div>
            <h2 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold text-[var(--text-primary)] tracking-tight">
              {isArabic
                ? "الإرشادات السريرية المعتمدة"
                : "Official Clinical Guidelines"}
            </h2>
            <p className="text-sm text-[var(--text-secondary)] max-w-xl mx-auto">
              {isArabic
                ? "كل استجابة مُسندة مباشرة إلى نصوص المراجع التالية"
                : "Every response is grounded directly in the following official protocols"}
            </p>
          </div>

          {/* Guidelines cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
            {officialGuidelines.map((g, idx) => {
              const accentMap: Record<string, string> = {
                blue: "from-blue-500 to-indigo-500",
                teal: "from-teal-500 to-emerald-500",
                rose: "from-rose-500 to-pink-500",
              };
              const borderMap: Record<string, string> = {
                blue: "hover:border-blue-500/30",
                teal: "hover:border-teal-500/30",
                rose: "hover:border-rose-500/30",
              };
              return (
                <div
                  key={idx}
                  className={`group relative p-6 rounded-2xl bg-[var(--bg-surface)] border border-[var(--border-app)] ${borderMap[g.accent]} transition-all duration-300 hover:shadow-xl hover:-translate-y-1 flex flex-col justify-between overflow-hidden`}
                >
                  {/* Top accent line */}
                  <div
                    className={`absolute top-0 left-0 right-0 h-1 bg-gradient-to-r ${accentMap[g.accent]} opacity-60 rounded-t-2xl`}
                  />

                  <div className="space-y-3 pt-2">
                    <span
                      className={`inline-flex px-3 py-1 rounded-lg text-[11px] font-bold bg-gradient-to-r ${accentMap[g.accent]} text-white shadow-sm`}
                    >
                      {g.code}
                    </span>
                    <h4 className="font-bold text-sm text-[var(--text-primary)] leading-snug">
                      {isArabic ? g.titleAr : g.titleEn}
                    </h4>
                    <p className="text-[11px] text-[var(--text-muted)] leading-relaxed">
                      {isArabic ? g.orgAr : g.orgEn}
                    </p>
                  </div>

                  <div className="pt-4 mt-4 border-t border-[var(--border-subtle)] flex items-center gap-2 text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>{isArabic ? g.statusAr : g.statusEn}</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* ═══════════ BOTTOM CTA ═══════════ */}
      <section
        ref={ctaSection.ref}
        className={`relative z-10 py-20 px-4 sm:px-6 transition-all duration-700 ${
          ctaSection.isVisible
            ? "opacity-100 translate-y-0"
            : "opacity-0 translate-y-10"
        }`}
      >
        <div className="max-w-3xl mx-auto text-center">
          <div className="relative p-10 sm:p-14 rounded-3xl bg-gradient-to-br from-blue-600 via-indigo-600 to-violet-600 overflow-hidden shadow-2xl">
            {/* Background decorations */}
            <div className="absolute inset-0 opacity-10">
              <div className="absolute top-4 left-8 rtl:right-8 rtl:left-auto">
                <Heart className="w-8 h-8 text-white" />
              </div>
              <div className="absolute bottom-6 right-10 rtl:left-10 rtl:right-auto">
                <Pill className="w-10 h-10 text-white" />
              </div>
              <div className="absolute top-1/2 left-1/4 rtl:right-1/4 rtl:left-auto">
                <Activity className="w-6 h-6 text-white" />
              </div>
            </div>

            <div className="relative space-y-5">
              <h2 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
                {isArabic
                  ? "ابدأ اتخاذ قرارات سريرية مبنية على الأدلة"
                  : "Start Making Evidence-Based Clinical Decisions"}
              </h2>
              <p className="text-sm sm:text-base text-blue-100 max-w-lg mx-auto leading-relaxed">
                {isArabic
                  ? "انضم إلى مجتمع الأطباء الذين يعتمدون على أحدث البروتوكولات السريرية في ممارستهم اليومية."
                  : "Join the community of clinicians who rely on the latest clinical protocols in their daily practice."}
              </p>
              <div className="flex flex-wrap justify-center gap-4 pt-3">
                <Link
                  href="/register"
                  className="group inline-flex items-center gap-2.5 px-8 py-3.5 rounded-2xl bg-white text-indigo-700 text-sm font-bold shadow-xl hover:shadow-2xl hover:scale-[1.02] active:scale-[0.98] transition-all duration-200"
                >
                  <UserPlus className="w-4 h-4" />
                  <span>
                    {isArabic ? "إنشاء حساب مجاني" : "Create Free Account"}
                  </span>
                  <ArrowRight className="w-4 h-4 rtl:rotate-180 group-hover:translate-x-0.5 rtl:group-hover:-translate-x-0.5 transition-transform" />
                </Link>
                <Link
                  href="/login"
                  className="inline-flex items-center gap-2.5 px-8 py-3.5 rounded-2xl bg-white/10 backdrop-blur-sm text-white text-sm font-bold border border-white/20 hover:bg-white/20 transition-all duration-200"
                >
                  <Lock className="w-4 h-4" />
                  <span>
                    {isArabic ? "تسجيل الدخول" : "Sign In"}
                  </span>
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ═══════════ FOOTER ═══════════ */}
      <footer className="relative z-10 py-8 px-4 border-t border-[var(--border-subtle)]">
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[var(--text-muted)]">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-lg bg-blue-600 flex items-center justify-center">
              <Activity className="w-3 h-3 text-white" />
            </div>
            <span className="font-semibold text-[var(--text-secondary)]">
              Medical Evidence AI
            </span>
          </div>
          <p>
            {isArabic
              ? "الأدلة مستخرجة من إرشادات NICE NG136 و WHO 2021. لا تُعد بديلاً عن التقدير السريري للطبيب."
              : "Evidence sourced from NICE NG136 & WHO 2021 guidelines. Not a substitute for clinical judgement."}
          </p>
        </div>
      </footer>

      {/* ═══════════ CSS ANIMATIONS ═══════════ */}
      <style jsx>{`
        @keyframes orbFloat1 {
          0%, 100% { transform: translate(0, 0) scale(1); }
          33% { transform: translate(60px, -40px) scale(1.1); }
          66% { transform: translate(-30px, 30px) scale(0.9); }
        }
        @keyframes orbFloat2 {
          0%, 100% { transform: translate(0, 0) scale(1); }
          33% { transform: translate(-50px, 30px) scale(1.05); }
          66% { transform: translate(40px, -20px) scale(0.95); }
        }
        @keyframes orbFloat3 {
          0%, 100% { transform: translate(-50%, -50%) scale(1); }
          50% { transform: translate(-40%, -60%) scale(1.15); }
        }
      `}</style>
    </div>
  );
};
