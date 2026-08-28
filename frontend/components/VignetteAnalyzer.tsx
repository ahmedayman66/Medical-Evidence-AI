"use client";

import React, { useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  ChevronRight,
  Pill,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Stethoscope,
  Target,
  User,
} from "lucide-react";
import { Citation, PatientVignetteInput, PatientVignetteResponse } from "../types";
import { analyzePatientVignetteApi } from "../lib/api";

interface VignetteAnalyzerProps {
  onSelectEvidence: (citation: Citation) => void;
  apiKey: string;
  isArabic: boolean;
}

export const VignetteAnalyzer: React.FC<VignetteAnalyzerProps> = ({
  onSelectEvidence,
  apiKey,
  isArabic,
}) => {
  const [age, setAge] = useState<number>(54);
  const [systolic, setSystolic] = useState<number>(156);
  const [diastolic, setDiastolic] = useState<number>(96);
  const [isAbpm, setIsAbpm] = useState<boolean>(false);
  const [hasDiabetes, setHasDiabetes] = useState<boolean>(false);
  const [isBlackOrigin, setIsBlackOrigin] = useState<boolean>(false);
  const [hasTod, setHasTod] = useState<boolean>(false);
  const [hasCvd, setHasCvd] = useState<boolean>(false);
  const [hasCkd, setHasCkd] = useState<boolean>(false);
  const [cvdRisk, setCvdRisk] = useState<number>(12);
  const [currentStep, setCurrentStep] = useState<number>(0);
  const [potassium, setPotassium] = useState<number>(4.3);
  const [isPregnant, setIsPregnant] = useState<boolean>(false);

  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<PatientVignetteResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleAnalyze = async () => {
    setLoading(true);
    setError(null);
    try {
      const input: PatientVignetteInput = {
        age,
        systolic_bp: systolic,
        diastolic_bp: diastolic,
        is_abpm_or_hbpm: isAbpm,
        has_type2_diabetes: hasDiabetes,
        is_black_african_or_caribbean: isBlackOrigin,
        has_target_organ_damage: hasTod,
        has_established_cvd: hasCvd,
        has_renal_disease_or_ckd: hasCkd,
        cvd_risk_10yr_percent: cvdRisk,
        potassium_mmol_l: currentStep >= 3 ? potassium : null,
        current_treatment_step: currentStep,
        is_pregnant: isPregnant,
      };
      const res = await analyzePatientVignetteApi(input, apiKey);
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Failed to analyze patient case.");
    } finally {
      setLoading(false);
    }
  };

  const loadPreset = (presetName: string) => {
    if (presetName === "step1_young") {
      setAge(48);
      setSystolic(154);
      setDiastolic(94);
      setHasDiabetes(false);
      setIsBlackOrigin(false);
      setHasTod(true);
      setCurrentStep(0);
      setIsPregnant(false);
    } else if (presetName === "step1_elderly_black") {
      setAge(64);
      setSystolic(168);
      setDiastolic(102);
      setHasDiabetes(false);
      setIsBlackOrigin(true);
      setHasTod(false);
      setCurrentStep(0);
      setIsPregnant(false);
    } else if (presetName === "step1_diabetes") {
      setAge(58);
      setSystolic(152);
      setDiastolic(92);
      setHasDiabetes(true);
      setIsBlackOrigin(true);
      setCurrentStep(0);
      setIsPregnant(false);
    } else if (presetName === "step4_resistant") {
      setAge(59);
      setSystolic(148);
      setDiastolic(94);
      setCurrentStep(3);
      setPotassium(4.2);
      setIsPregnant(false);
    } else if (presetName === "pregnancy_alert") {
      setAge(31);
      setSystolic(152);
      setDiastolic(98);
      setIsPregnant(true);
      setCurrentStep(0);
    }
    setResult(null);
  };

  // Arabic Clinical Output Translators
  const translateStage = (stage: string) => {
    if (!isArabic) return stage;
    if (stage.includes("Stage 1")) return "ارتفاع ضغط الدم - المرحلة الأولى (Stage 1)";
    if (stage.includes("Stage 2")) return "ارتفاع ضغط الدم - المرحلة الثانية (Stage 2)";
    if (stage.includes("Stage 3") || stage.includes("Severe")) return "ارتفاع ضغط الدم - المرحلة الثالثة الحادة (Severe)";
    if (stage.includes("Normotensive")) return "ضغط دم طبيعي / ما قبل الارتفاع";
    return stage;
  };

  const translateStageDesc = (desc: string) => {
    if (!isArabic) return desc;
    return desc
      .replace(/meets Stage 1 Hypertension criteria/g, "يطابق معايير المرحلة الأولى لضغط الدم")
      .replace(/meets Stage 2 Hypertension criteria/g, "يطابق معايير المرحلة الثانية لضغط الدم")
      .replace(/meets Severe \/ Stage 3 criteria/g, "يطابق معايير المرحلة الثالثة الحادة")
      .replace(/Clinic BP >=/g, "ضغط العيادة ≥")
      .replace(/Clinic BP </g, "ضغط العيادة <")
      .replace(/ABPM\/HBPM >=/g, "القياس المتنقل/المنزلي ≥")
      .replace(/ABPM\/HBPM </g, "القياس المتنقل/المنزلي <")
      .replace(/BP/g, "ضغط الدم")
      .replace(/mmHg/g, "مم زئبق");
  };

  const translateWarning = (warn: string) => {
    if (!isArabic) return warn;
    if (warn.includes("pregnant") || warn.includes("Pregnancy")) {
      return "تحذير حرج: المريضة حامل. لا تنطبق إرشادات ارتفاع ضغط الدم للبالغين (NG136). يجب التحويل الفوري لإرشادات NICE NG133 (ارتفاع ضغط الدم أثناء الحمل). يُمنع منعاً باتاً استخدام مثبطات ACEi و ARBs والسبيرونولاكتون.";
    }
    if (warn.includes("Severe") || warn.includes("180/120")) {
      return "تحذير طوارئ: ضغط الدم شديد الارتفاع (≥ 180/120 مم زئبق). يجب فحص علامات تلف الأعضاء الحاد فوراً والتحويل في نفس اليوم إذا وُجدت أعراض.";
    }
    return warn;
  };

  const translateMedication = (med: string) => {
    if (!isArabic) return med;
    return med
      .replace(/ACE inhibitor \(e\.g\. Ramipril\) OR ARB \(e\.g\. Candesartan \/ Losartan\)/g, "مثبط الإنزيم المحول للأنجيوتنسين (ACEi مثل Ramipril) أو حاصرات المستقبلات (ARB مثل Losartan)")
      .replace(/Calcium Channel Blocker \(CCB, e\.g\. Amlodipine\)/g, "حاصرات قنوات الكالسيوم (CCB مثل Amlodipine)")
      .replace(/Dual Therapy: \(ACEi or ARB\) \+ CCB/g, "علاج مزدوج: (ACEi أو ARB) + حاصرات قنوات الكالسيوم (CCB)")
      .replace(/Dual Therapy: \(ACEi or ARB\) \+ Thiazide-like Diuretic/g, "علاج مزدوج: (ACEi أو ARB) + مدر بول شبيه بالثيازيد (Indapamide)")
      .replace(/Triple Therapy: \(ACEi or ARB\) \+ CCB \+ Thiazide-like Diuretic \(e\.g\. Indapamide\)/g, "علاج ثلاثي: (ACEi أو ARB) + CCB + مدر بول شبيه بالثيازيد (Indapamide)")
      .replace(/Add low-dose Spironolactone 25mg OD \(confirm K\+ <= 4\.5 and eGFR >= 45\)/g, "الخطوة 4: إضافة سبيرونولاكتون 25 مجم يومياً (مع تأكيد K+ ≤ 4.5 و eGFR ≥ 45)")
      .replace(/Add Alpha-blocker \(e\.g\. Doxazosin\) or Beta-blocker \(K\+ > 4\.5\)/g, "الخطوة 4: إضافة حاصرات ألفا (Doxazosin) أو حاصرات بيتا (لأن البوتاسيوم > 4.5)")
      .replace(/Refer immediately to Hypertension in Pregnancy guidance \(NICE NG133\)/g, "التحويل الفوري لإرشادات الحمل (NICE NG133: Labetalol / Nifedipine)");
  };

  const translateMedRationale = (rat: string) => {
    if (!isArabic) return rat;
    if (rat.includes("under 55 without Type 2 Diabetes and not of Black African")) {
      return "توصيات NICE NG136 (البند 1.4.14): تقديم ACEi أو ARB كخطوة أولى للبالغين أقل من 55 عاماً بدون سكري وليسوا من أصول أفريقية.";
    }
    if (rat.includes("aged 55 and over, or Black African")) {
      return "توصيات NICE NG136 (البند 1.4.15): تقديم حاصرات قنوات الكالسيوم (CCB) للبالغين بعمر 55 عاماً فما فوق أو من أصول أفريقية/كاريبية.";
    }
    if (rat.includes("Type 2 Diabetes")) {
      return "توصيات NICE NG136 (البند 1.4.16): مرضى السكري من النوع الثاني يحصلون على ACEi أو ARB كعلاج أولي لحماية الكلى والأوعية الدموية.";
    }
    if (rat.includes("Step 2")) {
      return "توصيات NICE NG136 (البند 1.4.20): الجمع بين (ACEi/ARB) و (CCB) كعلاج ثنائي في الخطوة الثانية.";
    }
    if (rat.includes("Step 3")) {
      return "توصيات NICE NG136 (البند 1.4.22): العلاج الثلاثي بالجمع بين (ACEi/ARB) + (CCB) + (مدر بول شبيه بالثيازيد).";
    }
    if (rat.includes("Step 4")) {
      return "توصيات NICE NG136 (البند 1.4.26): علاج الضغط المقاوم بإضافة سبيرونولاكتون (إذا كان K+ ≤ 4.5) أو حاصرات ألفا/بيتا (إذا كان K+ > 4.5).";
    }
    return rat;
  };

  const translateTargetBp = (target: string) => {
    if (!isArabic) return target;
    return target
      .replace(/< 140\/90 mmHg \(Clinic\) \| < 135\/85 mmHg \(ABPM\/HBPM\)/g, "أقل من 140/90 مم زئبق (العيادة) | أقل من 135/85 مم زئبق (المنزلي/المتنقل)")
      .replace(/< 150\/90 mmHg \(Clinic\) \| < 145\/85 mmHg \(ABPM\/HBPM\)/g, "أقل من 150/90 مم زئبق (العيادة) | أقل من 145/85 مم زئبق (المنزلي/المتنقل)")
      .replace(/mmHg \(Clinic\)/g, "مم زئبق (عيادة)")
      .replace(/mmHg \(ABPM\/HBPM\)/g, "مم زئبق (منزلي/متنقل)");
  };

  const translateTargetRationale = (rat: string) => {
    if (!isArabic) return rat;
    if (rat.includes("under 80")) {
      return "إرشادات NICE NG136 (البند 1.5.1) و WHO (التوصية 5): للبالغين أقل من 80 عاماً، استهداف ضغط العيادة أقل من 140/90 مم زئبق والقياس النهاري ABPM / المنزلي HBPM أقل من 135/85 مم زئبق.";
    }
    if (rat.includes("80 and over") || rat.includes("aged 80")) {
      return "إرشادات NICE NG136 (البند 1.5.2) و WHO: للبالغين بعمر 80 عاماً فما فوق، استهداف ضغط العيادة أقل من 150/90 مم زئبق والمنزلي أقل من 145/85 مم زئبق.";
    }
    return rat;
  };

  return (
    <div className={`max-w-6xl mx-auto space-y-6 ${isArabic ? "arabic-font" : ""}`} dir={isArabic ? "rtl" : "ltr"}>
      {/* Simple Header with Presets */}
      <div className="clinical-card p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-[var(--text-primary)] flex items-center gap-2">
            <Stethoscope className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            <span>{isArabic ? "محاكي السيناريوهات السريرية للمرضى" : "Patient Case Simulator & Decision Support"}</span>
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            {isArabic
              ? "أدخل معطيات المريض لتحديد مرحلة الضغط وخطة العلاج الدوائية خطوة بخطوة وفق NICE NG136 و WHO."
              : "Stratify patient case parameters against NICE NG136 & WHO algorithms for stepped drug choices and target BP."}
          </p>
        </div>

        {/* Quick Presets */}
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-[11px] font-bold text-[var(--text-muted)] uppercase mr-1 rtl:ml-1 rtl:mr-0">
            {isArabic ? "حالات جاهزة:" : "Presets:"}
          </span>
          <button
            onClick={() => loadPreset("step1_young")}
            className="px-2.5 py-1 rounded-lg text-xs font-medium bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-[var(--text-secondary)] transition"
          >
            {isArabic ? "أقل من 55" : "<55 Non-Black"}
          </button>
          <button
            onClick={() => loadPreset("step1_elderly_black")}
            className="px-2.5 py-1 rounded-lg text-xs font-medium bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-[var(--text-secondary)] transition"
          >
            {isArabic ? "≥55 / أصل أفريقي" : "≥55 / Black Origin"}
          </button>
          <button
            onClick={() => loadPreset("step1_diabetes")}
            className="px-2.5 py-1 rounded-lg text-xs font-medium bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-[var(--text-secondary)] transition"
          >
            {isArabic ? "مريض سكري" : "Type 2 Diabetes"}
          </button>
          <button
            onClick={() => loadPreset("step4_resistant")}
            className="px-2.5 py-1 rounded-lg text-xs font-medium bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20 transition"
          >
            {isArabic ? "ضغط مقاوم" : "Step 4 Resistant"}
          </button>
          <button
            onClick={() => loadPreset("pregnancy_alert")}
            className="px-2.5 py-1 rounded-lg text-xs font-medium bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 transition"
          >
            {isArabic ? "حالة حمل" : "Pregnancy Alert"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Input Form Card */}
        <div className="lg:col-span-5 clinical-card p-6 space-y-5">
          <h3 className="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2 pb-3 border-b border-[var(--border-subtle)]">
            <User className="w-4 h-4 text-blue-500" />
            <span>{isArabic ? "معطيات المريض السريرية" : "Patient Case Parameters"}</span>
          </h3>

          {/* Age, SBP, DBP */}
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="text-xs font-semibold text-[var(--text-secondary)] block mb-1">
                {isArabic ? "العمر" : "Age"}
              </label>
              <input
                type="number"
                value={age}
                onChange={(e) => setAge(Number(e.target.value))}
                min={18}
                max={110}
                className="clinical-input w-full px-3 py-2 text-sm font-semibold"
              />
            </div>

            <div>
              <label className="text-xs font-semibold text-[var(--text-secondary)] block mb-1">
                {isArabic ? "الانقباضي (SBP)" : "Systolic BP"}
              </label>
              <input
                type="number"
                value={systolic}
                onChange={(e) => setSystolic(Number(e.target.value))}
                min={80}
                max={260}
                className="clinical-input w-full px-3 py-2 text-sm font-semibold text-blue-600 dark:text-blue-400"
              />
            </div>

            <div>
              <label className="text-xs font-semibold text-[var(--text-secondary)] block mb-1">
                {isArabic ? "الانبساطي (DBP)" : "Diastolic BP"}
              </label>
              <input
                type="number"
                value={diastolic}
                onChange={(e) => setDiastolic(Number(e.target.value))}
                min={40}
                max={160}
                className="clinical-input w-full px-3 py-2 text-sm font-semibold text-blue-600 dark:text-blue-400"
              />
            </div>
          </div>

          {/* Measurement Method: Clinic vs ABPM/HBPM */}
          <div className="flex items-center justify-between p-2.5 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)]">
            <span className="text-xs font-semibold text-[var(--text-secondary)]">
              {isArabic ? "نوع القياس:" : "Measurement Type:"}
            </span>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setIsAbpm(false)}
                className={`px-2.5 py-1 text-xs font-semibold rounded-md transition ${
                  !isAbpm
                    ? "bg-blue-600 text-white shadow-2xs"
                    : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                }`}
              >
                {isArabic ? "عيادة (Clinic BP)" : "Clinic BP"}
              </button>
              <button
                type="button"
                onClick={() => setIsAbpm(true)}
                className={`px-2.5 py-1 text-xs font-semibold rounded-md transition ${
                  isAbpm
                    ? "bg-blue-600 text-white shadow-2xs"
                    : "text-[var(--text-muted)] hover:text-[var(--text-primary)]"
                }`}
              >
                {isArabic ? "منزلي/متنقل (ABPM/HBPM)" : "ABPM / HBPM"}
              </button>
            </div>
          </div>

          {/* Current Treatment Step */}
          <div>
            <label className="text-xs font-semibold text-[var(--text-secondary)] block mb-1.5">
              {isArabic ? "المرحلة العلاجية الحالية:" : "Current Treatment Status:"}
            </label>
            <div className="grid grid-cols-4 gap-2">
              {[
                { step: 0, label: isArabic ? "بدون دواء" : "Naive" },
                { step: 1, label: isArabic ? "الخطوة 1" : "Step 1" },
                { step: 2, label: isArabic ? "الخطوة 2" : "Step 2" },
                { step: 3, label: isArabic ? "الخطوة 3" : "Step 3" },
              ].map(({ step, label }) => (
                <button
                  key={step}
                  type="button"
                  onClick={() => setCurrentStep(step)}
                  className={`py-2 text-xs font-semibold rounded-lg border transition ${
                    currentStep === step
                      ? "bg-blue-600 text-white border-blue-600 shadow-sm"
                      : "bg-[var(--bg-subtle)] text-[var(--text-secondary)] border-[var(--border-app)] hover:border-blue-500"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {/* Step 4 Potassium Input if step >= 3 */}
          {currentStep >= 3 && (
            <div className="p-3 rounded-xl bg-purple-500/10 border border-purple-500/30 text-xs">
              <label className="font-semibold text-purple-700 dark:text-purple-300 block mb-1">
                {isArabic ? "مستوى البوتاسيوم في الدم (K+ mmol/L):" : "Serum Potassium Level (K+ mmol/L):"}
              </label>
              <input
                type="number"
                step="0.1"
                value={potassium}
                onChange={(e) => setPotassium(Number(e.target.value))}
                className="clinical-input w-full px-3 py-1.5 text-sm font-semibold"
              />
              <span className="text-[11px] text-purple-600 dark:text-purple-400 mt-1 block">
                {potassium <= 4.5
                  ? (isArabic ? "البوتاسيوم ≤ 4.5 ⟵ يوجه لإضافة سبيرونولاكتون 25 مجم" : "K+ <= 4.5 -> Indicates low-dose Spironolactone 25mg")
                  : (isArabic ? "البوتاسيوم > 4.5 ⟵ يوجه لحاصرات ألفا أو بيتا" : "K+ > 4.5 -> Indicates Alpha- or Beta-blocker")}
              </span>
            </div>
          )}

          {/* Comorbidities Checkboxes */}
          <div className="space-y-2 pt-2 border-t border-[var(--border-subtle)]">
            <span className="text-xs font-bold uppercase tracking-wider text-[var(--text-muted)] block mb-1">
              {isArabic ? "عوامل الخطر والأمراض المصاحبة:" : "Comorbidities & Risk Stratification:"}
            </span>

            {[
              {
                id: "diabetes",
                checked: hasDiabetes,
                onChange: setHasDiabetes,
                label: isArabic ? "مصاب بالسكري (Type 2 Diabetes)" : "Diagnosed Type 2 Diabetes",
              },
              {
                id: "cvd",
                checked: hasCvd,
                onChange: setHasCvd,
                label: isArabic ? "أمراض قلب وأوعية دموية قائمة (Established CVD / Stroke)" : "Established CVD (CAD, Stroke, TIA, PAD)",
              },
              {
                id: "blackOrigin",
                checked: isBlackOrigin,
                onChange: setIsBlackOrigin,
                label: isArabic ? "أصل أفريقي أو كاريبي (Black African/Caribbean)" : "Black African or African-Caribbean Ancestry",
              },
              {
                id: "tod",
                checked: hasTod,
                onChange: setHasTod,
                label: isArabic ? "تلف الأعضاء المستهدفة (LVH, Microalbuminuria)" : "Target Organ Damage (TOD)",
              },
              {
                id: "ckd",
                checked: hasCkd,
                onChange: setHasCkd,
                label: isArabic ? "أمراض الكلى المزمنة (CKD / eGFR < 60)" : "Chronic Kidney Disease (CKD)",
              },
              {
                id: "pregnant",
                checked: isPregnant,
                onChange: setIsPregnant,
                label: isArabic ? "حالة حمل (Pregnancy Alert)" : "Patient is Pregnant (Safety Alert)",
                className: isPregnant ? "text-rose-600 dark:text-rose-400 font-bold" : "",
              },
            ].map(({ id, checked, onChange, label, className }) => (
              <label
                key={id}
                className="flex items-center gap-2.5 p-2.5 rounded-lg bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] cursor-pointer transition text-xs"
              >
                <input
                  type="checkbox"
                  checked={checked}
                  onChange={(e) => onChange(e.target.checked)}
                  className="w-4 h-4 rounded text-blue-600 bg-[var(--bg-input)] border-[var(--border-app)] focus:ring-blue-500"
                />
                <span className={`text-[var(--text-primary)] font-medium ${className || ""}`}>{label}</span>
              </label>
            ))}
          </div>

          {/* 10-Year CVD Risk (QRISK) Slider */}
          <div className="space-y-1.5 p-3 rounded-lg bg-[var(--bg-subtle)] border border-[var(--border-subtle)] text-xs">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-[var(--text-secondary)]">
                {isArabic ? "معدل خطورة القلب (10-Yr CVD Risk %):" : "10-Year CVD Risk (QRISK score):"}
              </span>
              <span className={`font-bold text-xs ${cvdRisk >= 10 ? "text-amber-600 dark:text-amber-400" : "text-[var(--text-primary)]"}`}>
                {cvdRisk}% {cvdRisk >= 10 ? (isArabic ? "(مرتفع ≥10%)" : "(High ≥10%)") : ""}
              </span>
            </div>
            <input
              type="range"
              min={1}
              max={50}
              value={cvdRisk}
              onChange={(e) => setCvdRisk(Number(e.target.value))}
              className="w-full h-1.5 bg-[var(--border-app)] rounded-lg appearance-none cursor-pointer accent-blue-600"
            />
          </div>

          <button
            onClick={handleAnalyze}
            disabled={loading}
            className="clinical-btn-primary w-full py-3 text-xs font-semibold shadow-sm"
          >
            {loading ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>{isArabic ? "جاري المطابقة السريرية..." : "Computing Guideline Decision..."}</span>
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                <span>{isArabic ? "تحليل الحالة واستخراج التوصية" : "Analyze Patient Case"}</span>
              </>
            )}
          </button>
        </div>

        {/* Right: Decision Output Card */}
        <div className="lg:col-span-7 space-y-4">
          {error && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-700 dark:text-rose-300 text-xs flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {!result && !loading && !error && (
            <div className="clinical-card p-12 text-center flex flex-col items-center justify-center min-h-[380px] space-y-3">
              <div className="w-12 h-12 rounded-xl bg-blue-500/10 text-blue-600 dark:text-blue-400 flex items-center justify-center">
                <Stethoscope className="w-6 h-6" />
              </div>
              <h3 className="text-base font-bold text-[var(--text-primary)]">
                {isArabic ? "في انتظار إدخال معطيات المريض" : "Ready for Clinical Decision Support"}
              </h3>
              <p className="text-xs text-[var(--text-muted)] max-w-sm">
                {isArabic
                  ? "اختر إحدى الحالات الجاهزة أعلاه أو أدخل قيم الضغط وعوامل الخطر واضغط على 'تحليل الحالة'."
                  : "Select a preset above or adjust patient parameters on the left, then click 'Analyze Patient Case'."}
              </p>
            </div>
          )}

          {result && (
            <div className="space-y-4">
              {/* Pregnancy / Severe Warning if any */}
              {result.warning_flags && result.warning_flags.length > 0 && (
                <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-800 dark:text-rose-300 text-xs space-y-2">
                  {result.warning_flags.map((flag, idx) => (
                    <div key={idx} className="flex items-start gap-2 font-semibold leading-relaxed">
                      <ShieldAlert className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />
                      <span>{translateWarning(flag)}</span>
                    </div>
                  ))}
                </div>
              )}

              {/* BP Staging Header */}
              <div className="clinical-card p-5 flex items-center justify-between gap-4">
                <div>
                  <span className="text-[11px] font-bold uppercase text-[var(--text-muted)]">
                    {isArabic ? "التصنيف السريري:" : "Clinical Staging:"}
                  </span>
                  <h4 className="text-lg font-bold text-[var(--text-primary)] mt-0.5">{translateStage(result.bp_stage)}</h4>
                  <p className="text-xs text-[var(--text-secondary)] mt-0.5">{translateStageDesc(result.bp_stage_description)}</p>
                </div>

                <span
                  className={`px-3 py-1.5 rounded-lg text-xs font-bold uppercase ${
                    result.treatment_indicated
                      ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20"
                      : "bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20"
                  }`}
                >
                  {result.treatment_indicated ? (isArabic ? "علاج دوائي فوري" : "Drug Indicated") : (isArabic ? "تعديل نمط الحياة" : "Lifestyle Only")}
                </span>
              </div>

              {/* Recommendation Step Card */}
              <div className="clinical-card p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-bold text-[var(--text-primary)] flex items-center gap-2">
                    <Pill className="w-4 h-4 text-blue-500" />
                    <span>{isArabic ? `المسار الدوائي المقترح: الخطوة ${result.recommended_step}` : `Recommended Pathway: Step ${result.recommended_step}`}</span>
                  </h4>
                  <span className="text-xs font-mono text-[var(--text-muted)]">{result.latency_ms} ms</span>
                </div>

                <div className="space-y-2">
                  {result.recommended_medications.map((med, idx) => (
                    <div
                      key={idx}
                      className="p-3 rounded-lg bg-blue-500/5 border border-blue-500/20 text-xs font-semibold text-blue-800 dark:text-blue-300 flex items-start gap-2 leading-relaxed"
                    >
                      <CheckCircle2 className="w-4 h-4 text-blue-500 shrink-0 mt-0.5" />
                      <span>{translateMedication(med)}</span>
                    </div>
                  ))}
                </div>

                <p className="text-xs text-[var(--text-secondary)] leading-relaxed pt-1">
                  <strong className="text-[var(--text-primary)]">{isArabic ? "التعليل السريري: " : "Guideline Rationale: "}</strong>
                  {translateMedRationale(result.medication_rationale)}
                </p>
              </div>

              {/* Target BP */}
              <div className="clinical-card p-5 space-y-1">
                <div className="flex items-center gap-1.5 text-xs font-bold text-emerald-600 dark:text-emerald-400 uppercase">
                  <Target className="w-4 h-4" />
                  <span>{isArabic ? "ضغط الدم المستهدف:" : "Target Blood Pressure:"}</span>
                </div>
                <div className="text-base font-bold text-[var(--text-primary)]" dir="ltr">
                  {isArabic ? translateTargetBp(result.target_bp) : result.target_bp}
                </div>
                <p className="text-xs text-[var(--text-muted)] leading-relaxed">{translateTargetRationale(result.target_rationale)}</p>
              </div>

              {/* Traceable Citations */}
              {result.nice_citations && result.nice_citations.length > 0 && (
                <div className="clinical-card p-5 space-y-2.5">
                  <span className="text-xs font-bold uppercase tracking-wider text-[var(--text-muted)] block">
                    {isArabic ? "الأدلة السريرية المستشهد بها:" : "Traceable Guideline Citations:"}
                  </span>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {result.nice_citations.map((cit, idx) => (
                      <button
                        key={idx}
                        onClick={() => onSelectEvidence(cit)}
                        className="p-2.5 rounded-lg bg-[var(--bg-subtle)] hover:bg-[var(--border-app)] text-left rtl:text-right transition flex items-center justify-between text-xs group"
                      >
                        <div>
                          <span className="font-semibold text-[var(--text-primary)] block line-clamp-1">
                            §{cit.section_number} - {cit.section_title}
                          </span>
                          <span className="text-[11px] text-[var(--text-muted)]">{cit.organization} | p.{cit.page_numbers.join(", ")}</span>
                        </div>
                        <ChevronRight className="w-4 h-4 text-[var(--text-muted)] group-hover:text-blue-500 transition rtl:rotate-180" />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
