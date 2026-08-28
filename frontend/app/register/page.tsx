"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  BookOpen,
  Building2,
  CheckCircle2,
  Eye,
  EyeOff,
  Globe,
  Loader2,
  Lock,
  Mail,
  Moon,
  ShieldCheck,
  Sun,
  User,
  UserPlus,
} from "lucide-react";
import { registerUser } from "../../lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [orgName, setOrgName] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [agreedTerms, setAgreedTerms] = useState(true);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isArabic, setIsArabic] = useState(true);
  const [isDarkMode, setIsDarkMode] = useState(true);
  const [mounted, setMounted] = useState(false);
  const [isExiting, setIsExiting] = useState(false);

  useEffect(() => {
    setMounted(true);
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
    } catch {}
  }, []);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDarkMode);
  }, [isDarkMode]);

  useEffect(() => {
    document.documentElement.setAttribute("dir", isArabic ? "rtl" : "ltr");
    document.documentElement.setAttribute("lang", isArabic ? "ar" : "en");
  }, [isArabic]);

  useEffect(() => {
    if (localStorage.getItem("med_auth_token")) router.push("/");
  }, [router]);

  const handleToggleLanguage = () => {
    setIsArabic((prev) => {
      const next = !prev;
      localStorage.setItem("med_lang", next ? "ar" : "en");
      return next;
    });
  };

  const handleNavigateHome = (e: React.MouseEvent) => {
    e.preventDefault();
    setIsExiting(true);
    setTimeout(() => {
      router.push("/");
    }, 200);
  };

  const handleToggleDarkMode = () => {
    setIsDarkMode((prev) => {
      const next = !prev;
      localStorage.setItem("med_theme", next ? "dark" : "light");
      return next;
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    if (!agreedTerms) {
      setErrorMsg(
        isArabic
          ? "يجب الموافقة على شروط الاستخدام الطبي وميثاق الامتثال السريري للمتابعة."
          : "You must agree to the terms of service to continue."
      );
      return;
    }

    setLoading(true);
    try {
      const res = await registerUser(
        email,
        password,
        fullName.trim() || (isArabic ? "طبيب سريري" : "Medical Practitioner"),
        orgName.trim() || (isArabic ? "المركز الطبي" : "Healthcare Center"),
        "clinician"
      );
      localStorage.setItem("med_auth_user", JSON.stringify(res.user));
      localStorage.setItem("med_auth_token", res.access_token);
      router.push("/");
    } catch (err: any) {
      setErrorMsg(
        err.message ||
          (isArabic
            ? "تعذر إنشاء الحساب، قد يكون البريد مستخدماً بالفعل."
            : "Registration failed. The email might already be in use.")
      );
    } finally {
      setLoading(false);
    }
  };

  const benefits = [
    {
      en: "Access verified NICE NG136 & WHO 2021 clinical protocols",
      ar: "الوصول المباشر لإرشادات وبروتوكولات NICE NG136 و WHO 2021",
    },
    {
      en: "Multi-turn clinical consultations with full citation tracing",
      ar: "استشارات سريرية ذكية مع إسناد وتتبع الفقرات المرجعية بدقة",
    },
    {
      en: "Patient case simulation with drug staging & safety checks",
      ar: "محاكاة الحالات السريرية مع تصنيف مراحل الضغط وفحوصات الأمان",
    },
    {
      en: "Generate stamped clinical audit reports (PDF & JSON)",
      ar: "إنشاء تقارير تدقيق سريرية معتمدة وقابلة للطباعة والتصدير",
    },
    {
      en: "Secure, encrypted workspace with patient MRN isolation",
      ar: "بيئة عمل سريرية مشفرة بالكامل وعزل بيانات المرضى بأمان",
    },
  ];

  return (
    <div
      dir={isArabic ? "rtl" : "ltr"}
      className={`min-h-screen bg-[var(--bg-app)] text-[var(--text-primary)] transition-all duration-300 ease-out animate-page-enter ${isExiting ? "opacity-0 scale-[0.985] blur-xs pointer-events-none" : "opacity-100 scale-100"} ${
        isArabic ? "arabic-font" : ""
      }`}
    >
            {/* Top Bar: Balanced distribution (Brand on start, Controls & Home button on end) */}
      <header className="fixed top-0 inset-x-0 z-50 px-4 sm:px-6 py-3 flex items-center justify-between bg-[var(--bg-app)]/80 backdrop-blur-xl border-b border-[var(--border-subtle)]">
        {/* Start: Brand Logo & Title */}
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="w-8 h-8 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-sm group-hover:shadow-blue-500/25 group-hover:scale-105 transition-all">
            <Activity className="w-4 h-4" />
          </div>
          <span className="font-bold text-sm tracking-tight text-[var(--text-primary)]">
            {isArabic ? "منصة الأدلة السريرية" : "Medical Evidence AI"}
          </span>
        </Link>

        {/* End: Navigation & Controls */}
        <div className="flex items-center gap-2">
          {/* Back to Home Button */}
          <button
            onClick={handleNavigateHome}
            type="button"
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] active:scale-95 text-[var(--text-secondary)] hover:text-[var(--text-primary)] text-xs font-semibold shadow-2xs transition-all group"
            title={isArabic ? "العودة إلى الصفحة الرئيسية" : "Back to Home"}
          >
            <ArrowRight className="w-3.5 h-3.5 rtl:rotate-0 rotate-180 group-hover:-translate-x-0.5 rtl:group-hover:translate-x-0.5 transition-transform" />
            <span>{isArabic ? "الرئيسية" : "Home"}</span>
          </button>

          <div className="w-px h-4 bg-[var(--border-app)] mx-0.5 hidden sm:block" />

          {/* Dark Mode Switcher */}
          <button
            onClick={handleToggleDarkMode}
            className="p-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] transition-all"
            title={isDarkMode ? "Light Mode" : "Dark Mode"}
          >
            {isDarkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
          </button>

          {/* Language Switcher */}
          <button
            onClick={handleToggleLanguage}
            className="px-2.5 py-1.5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] text-xs font-semibold flex items-center gap-1.5 transition-all"
            title="Toggle Language"
          >
            <Globe className="w-3.5 h-3.5" />
            <span>{isArabic ? "English" : "العربية"}</span>
          </button>
        </div>
      </header>

      {/* Split Layout */}
      <div className="flex min-h-screen pt-14">
        {/* Left Branded Panel */}
        <div className="hidden lg:flex lg:w-[48%] xl:w-[45%] bg-gradient-to-br from-indigo-600 via-blue-700 to-cyan-700 dark:from-indigo-800 dark:via-blue-900 dark:to-cyan-900 relative overflow-hidden">
          {/* Dot pattern */}
          <div className="absolute inset-0 opacity-[0.07]" style={{backgroundImage: "url(\"data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff'%3E%3Ccircle cx='30' cy='30' r='1.5'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E\")"}} />

          {/* Floating orbs */}
          <div className="absolute -top-32 -right-32 w-96 h-96 bg-cyan-400/20 rounded-full blur-3xl animate-pulse" />
          <div className="absolute -bottom-32 -left-32 w-96 h-96 bg-indigo-400/20 rounded-full blur-3xl animate-pulse" style={{animationDelay: "2s"}} />

          <div className="relative z-10 flex flex-col justify-center px-12 xl:px-16 py-16 text-white w-full">
            {/* Badge */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/10 backdrop-blur-sm border border-white/10 text-xs font-medium w-fit mb-8">
              <UserPlus className="w-3.5 h-3.5" />
              <span>{isArabic ? "انضم للمنظومة السريرية" : "Join the Clinical Platform"}</span>
            </div>

            <h1 className="text-3xl xl:text-4xl font-extrabold leading-tight mb-4 tracking-tight">
              {isArabic ? (
                <>ابدأ رحلتك السريرية<br />في بيئة عمل معتمدة</>
              ) : (
                <>Start Your Clinical<br />Journey Today</>
              )}
            </h1>

            <p className="text-sm text-blue-100/80 leading-relaxed mb-10 max-w-md">
              {isArabic
                ? "أنشئ حسابك المهني للوصول الكامل إلى أدوات دعم القرار السريري المبنية على الأدلة العلمية المعتمدة."
                : "Create your professional account to gain full access to evidence-based clinical decision support tools."}
            </p>

            {/* Benefits checklist */}
            <div className="space-y-3.5">
              {benefits.map((b, i) => (
                <div
                  key={i}
                  className="flex items-start gap-3"
                  style={{ opacity: mounted ? 1 : 0, transform: mounted ? "translateX(0)" : (isArabic ? "translateX(12px)" : "translateX(-12px)"), transition: `all 0.5s cubic-bezier(0.16, 1, 0.3, 1) ${0.1 * i}s` }}
                >
                  <CheckCircle2 className="w-4.5 h-4.5 text-emerald-300 shrink-0 mt-0.5" />
                  <span className="text-[13px] text-blue-50/90 leading-snug">
                    {isArabic ? b.ar : b.en}
                  </span>
                </div>
              ))}
            </div>

            {/* Bottom bar */}
            <div className="mt-auto pt-12 flex items-center gap-5 text-[11px] text-blue-200/60">
              <div className="flex items-center gap-1.5">
                <BookOpen className="w-3.5 h-3.5" />
                <span>NICE NG136</span>
              </div>
              <div className="w-px h-3 bg-blue-200/20" />
              <div className="flex items-center gap-1.5">
                <BookOpen className="w-3.5 h-3.5" />
                <span>WHO 2021</span>
              </div>
              <div className="w-px h-3 bg-blue-200/20" />
              <div className="flex items-center gap-1.5">
                <ShieldCheck className="w-3.5 h-3.5" />
                <span>{isArabic ? "بيانات مشفرة" : "Encrypted"}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="flex-1 flex items-center justify-center px-6 sm:px-12 lg:px-16 py-16">
          <div
            className="w-full max-w-[420px] space-y-7"
            style={{ opacity: mounted ? 1 : 0, transform: mounted ? "translateY(0)" : "translateY(16px)", transition: "all 0.6s cubic-bezier(0.16, 1, 0.3, 1) 0.1s" }}
          >
            {/* Heading */}
            <div className="space-y-2">
              <h2 className="text-2xl font-bold tracking-tight">
                {isArabic ? "إنشاء حساب سريري جديد" : "Create your account"}
              </h2>
              <p className="text-sm text-[var(--text-muted)]">
                {isArabic
                  ? "سجل بياناتك المهنية للبدء باستخدام منظومة دعم القرار السريري"
                  : "Fill in your professional details to get started"}
              </p>
            </div>

            {/* Error */}
            {errorMsg && (
              <div className="p-3.5 rounded-xl bg-[var(--color-error-bg)] border border-red-500/15 text-red-600 dark:text-red-400 text-[13px] flex items-start gap-2.5">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{errorMsg}</span>
              </div>
            )}

            {/* Form */}
            <form onSubmit={handleSubmit} className="space-y-4">
              {/* Full Name */}
              <div className="space-y-2">
                <label className="text-[13px] font-medium text-[var(--text-secondary)] block">
                  {isArabic ? "الاسم الكامل (مع اللقب الطبي)" : "Full name"}
                </label>
                <div className="relative">
                  <User className="absolute top-1/2 -translate-y-1/2 left-3.5 rtl:left-auto rtl:right-3.5 w-4 h-4 text-[var(--text-muted)]" />
                  <input
                    type="text"
                    required
                    autoComplete="name"
                    placeholder={isArabic ? "د. أحمد علي" : "Dr. Alexander Smith"}
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] text-[var(--text-primary)] rounded-xl pl-10 rtl:pl-3.5 pr-3.5 rtl:pr-10 py-3 text-sm placeholder:text-[var(--text-muted)] focus:outline-none focus:border-[var(--brand-primary)] focus:ring-2 focus:ring-[var(--brand-subtle)] transition-all"
                  />
                </div>
              </div>

              {/* Email */}
              <div className="space-y-2">
                <label className="text-[13px] font-medium text-[var(--text-secondary)] block">
                  {isArabic ? "البريد الإلكتروني المهني" : "Email address"}
                </label>
                <div className="relative">
                  <Mail className="absolute top-1/2 -translate-y-1/2 left-3.5 rtl:left-auto rtl:right-3.5 w-4 h-4 text-[var(--text-muted)]" />
                  <input
                    type="email"
                    required
                    autoComplete="email"
                    placeholder="doctor@hospital.org"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] text-[var(--text-primary)] rounded-xl pl-10 rtl:pl-3.5 pr-3.5 rtl:pr-10 py-3 text-sm placeholder:text-[var(--text-muted)] focus:outline-none focus:border-[var(--brand-primary)] focus:ring-2 focus:ring-[var(--brand-subtle)] transition-all"
                  />
                </div>
              </div>

              {/* Organization */}
              <div className="space-y-2">
                <label className="text-[13px] font-medium text-[var(--text-secondary)] block">
                  {isArabic ? "المستشفى / المركز الطبي التابع له" : "Hospital / Organization"}
                  <span className="text-[var(--text-muted)] font-normal ml-1 rtl:mr-1">{isArabic ? "(اختياري)" : "(optional)"}</span>
                </label>
                <div className="relative">
                  <Building2 className="absolute top-1/2 -translate-y-1/2 left-3.5 rtl:left-auto rtl:right-3.5 w-4 h-4 text-[var(--text-muted)]" />
                  <input
                    type="text"
                    autoComplete="organization"
                    placeholder={isArabic ? "مستشفى الملك فيصل التخصصي" : "General Hospital NHS Trust"}
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] text-[var(--text-primary)] rounded-xl pl-10 rtl:pl-3.5 pr-3.5 rtl:pr-10 py-3 text-sm placeholder:text-[var(--text-muted)] focus:outline-none focus:border-[var(--brand-primary)] focus:ring-2 focus:ring-[var(--brand-subtle)] transition-all"
                  />
                </div>
              </div>

              {/* Password */}
              <div className="space-y-2">
                <label className="text-[13px] font-medium text-[var(--text-secondary)] block">
                  {isArabic ? "كلمة المرور" : "Password"}
                </label>
                <div className="relative">
                  <Lock className="absolute top-1/2 -translate-y-1/2 left-3.5 rtl:left-auto rtl:right-3.5 w-4 h-4 text-[var(--text-muted)]" />
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    autoComplete="new-password"
                    placeholder="••••••••"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full bg-[var(--bg-input)] border border-[var(--border-app)] text-[var(--text-primary)] rounded-xl pl-10 rtl:pl-10 pr-10 rtl:pr-10 py-3 text-sm placeholder:text-[var(--text-muted)] focus:outline-none focus:border-[var(--brand-primary)] focus:ring-2 focus:ring-[var(--brand-subtle)] transition-all"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute top-1/2 -translate-y-1/2 right-3.5 rtl:right-auto rtl:left-3.5 text-[var(--text-muted)] hover:text-[var(--text-primary)] transition-colors"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {/* Terms */}
              <div className="flex items-start gap-2.5 pt-1">
                <input
                  type="checkbox"
                  id="terms"
                  checked={agreedTerms}
                  onChange={(e) => setAgreedTerms(e.target.checked)}
                  className="w-4 h-4 mt-0.5 rounded border-[var(--border-app)] text-blue-600 focus:ring-blue-500/20 cursor-pointer"
                />
                <label htmlFor="terms" className="text-[12px] text-[var(--text-muted)] leading-relaxed cursor-pointer select-none">
                  {isArabic
                    ? "أوافق على شروط الاستخدام وسياسة الخصوصية الطبية وميثاق الامتثال السريري."
                    : "I agree to the Terms of Service, Privacy Policy, and Clinical Compliance Charter."}
                </label>
              </div>

              {/* Submit */}
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold rounded-xl py-3 text-sm shadow-sm hover:shadow-lg hover:shadow-blue-600/20 active:scale-[0.98] transition-all flex items-center justify-center gap-2 mt-1"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>{isArabic ? "جاري إنشاء الحساب السريري..." : "Creating account..."}</span>
                  </>
                ) : (
                  <span>{isArabic ? "إنشاء الحساب السريري" : "Create Account"}</span>
                )}
              </button>
            </form>

            {/* Divider */}
            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full border-t border-[var(--border-subtle)]" />
              </div>
            </div>

            {/* Footer */}
            <p className="text-center text-sm text-[var(--text-muted)]">
              {isArabic ? "لديك حساب مسجل بالفعل؟" : "Already have an account?"}{" "}
              <Link
                href="/login"
                className="font-semibold text-[var(--brand-text)] hover:underline inline-flex items-center gap-1"
              >
                {isArabic ? "تسجيل الدخول" : "Sign in"}
                <ArrowRight className="w-3.5 h-3.5 rtl:rotate-180" />
              </Link>
            </p>

            {/* Trust badges */}
            <div className="flex items-center justify-center gap-4 pt-1">
              <div className="flex items-center gap-1.5 text-[11px] text-[var(--text-muted)]">
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
                <span>HIPAA Compliant</span>
              </div>
              <div className="w-px h-3 bg-[var(--border-subtle)]" />
              <div className="flex items-center gap-1.5 text-[11px] text-[var(--text-muted)]">
                <Lock className="w-3.5 h-3.5 text-emerald-500" />
                <span>{isArabic ? "تشفير بيانات كامل" : "End-to-End Encrypted"}</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
