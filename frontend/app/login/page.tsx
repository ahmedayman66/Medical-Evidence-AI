"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Activity,
  AlertCircle,
  ArrowRight,
  BookOpen,
  Eye,
  EyeOff,
  FileCheck,
  Globe,
  Loader2,
  Lock,
  Mail,
  Moon,
  Search,
  ShieldCheck,
  Stethoscope,
  Sun,
} from "lucide-react";
import { loginUser } from "../../lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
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
    setLoading(true);
    try {
      const res = await loginUser(email, password);
      localStorage.setItem("med_auth_user", JSON.stringify(res.user));
      localStorage.setItem("med_auth_token", res.access_token);
      router.push("/");
    } catch (err: any) {
      const rawMsg = err?.message || "";
      if (isArabic) {
        if (rawMsg.includes("Invalid login credentials") || rawMsg.includes("AUTH_FAILED")) {
          setErrorMsg("بيانات الدخول غير صحيحة أو الحساب غير موجود. يرجى التحقق من البيانات أو إنشاء حساب جديد.");
        } else {
          setErrorMsg(rawMsg || "حدث خطأ أثناء تسجيل الدخول، يرجى المحاولة لاحقاً.");
        }
      } else {
        setErrorMsg(rawMsg || "Invalid email or password. Please try again.");
      }
    } finally {
      setLoading(false);
    }
  };

  const features = [
    {
      icon: Search,
      en: "Evidence-based guideline retrieval with traceable citations",
      ar: "استرجاع إرشادات سريرية موثقة مع تتبع الاستشهادات بدقة",
    },
    {
      icon: Stethoscope,
      en: "Interactive patient case simulation & staging",
      ar: "محاكاة وتصنيف الحالات السريرية وتحديد المراحل العلاجية",
    },
    {
      icon: ShieldCheck,
      en: "Automated drug safety & contraindication alerts",
      ar: "تنبيهات أمان الأدوية وموانع الاستعمال الدوائية فورياً",
    },
    {
      icon: FileCheck,
      en: "Printable clinical audit reports with full provenance",
      ar: "تقارير تدقيق سريرية قابلة للطباعة مع التوثيق الكامل",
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
        <div className="hidden lg:flex lg:w-[48%] xl:w-[45%] bg-gradient-to-br from-blue-600 via-blue-700 to-indigo-800 dark:from-blue-700 dark:via-blue-900 dark:to-indigo-950 relative overflow-hidden">
          {/* Dot pattern */}
          <div className="absolute inset-0 opacity-[0.07]" style={{backgroundImage: "url(\"data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23ffffff'%3E%3Ccircle cx='30' cy='30' r='1.5'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E\")"}} />

          {/* Floating orbs */}
          <div className="absolute -top-32 -left-32 w-96 h-96 bg-blue-400/20 rounded-full blur-3xl animate-pulse" />
          <div className="absolute -bottom-32 -right-32 w-96 h-96 bg-indigo-400/20 rounded-full blur-3xl animate-pulse" style={{animationDelay: "2s"}} />

          <div className="relative z-10 flex flex-col justify-center px-12 xl:px-16 py-16 text-white w-full">
            {/* Status badge */}
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/10 backdrop-blur-sm border border-white/10 text-xs font-medium w-fit mb-8">
              <div className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              <span>{isArabic ? "منظومة دعم القرار السريري" : "Clinical Decision Support System"}</span>
            </div>

            <h1 className="text-3xl xl:text-4xl font-extrabold leading-tight mb-4 tracking-tight">
              {isArabic ? (
                <>بروتوكولات علاجية موثقة<br />ومدعومة بالأدلة السريرية</>
              ) : (
                <>Evidence-Based<br />Clinical Protocols</>
              )}
            </h1>

            <p className="text-sm text-blue-100/80 leading-relaxed mb-10 max-w-md">
              {isArabic
                ? "نظام ذكي معتمد على إرشادات NICE NG136 ومنظمة الصحة العالمية WHO 2021 لدعم القرار السريري في إدارة ارتفاع ضغط الدم."
                : "Powered by NICE NG136 and WHO 2021 guidelines for intelligent hypertension management and clinical decision support."}
            </p>

            {/* Feature list */}
            <div className="space-y-4">
              {features.map((f, i) => {
                const Icon = f.icon;
                return (
                  <div
                    key={i}
                    className="flex items-center gap-3.5 group"
                    style={{ opacity: mounted ? 1 : 0, transform: mounted ? "translateX(0)" : (isArabic ? "translateX(12px)" : "translateX(-12px)"), transition: `all 0.5s cubic-bezier(0.16, 1, 0.3, 1) ${0.15 * i}s` }}
                  >
                    <div className="w-9 h-9 rounded-xl bg-white/10 backdrop-blur-sm border border-white/10 flex items-center justify-center shrink-0 group-hover:bg-white/15 transition-colors">
                      <Icon className="w-4 h-4 text-blue-200" />
                    </div>
                    <span className="text-[13px] text-blue-50/90 leading-snug">
                      {isArabic ? f.ar : f.en}
                    </span>
                  </div>
                );
              })}
            </div>

            {/* Bottom trust bar */}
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
                <span>{isArabic ? "حماية مشفرة" : "Encrypted"}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Form Panel */}
        <div className="flex-1 flex items-center justify-center px-6 sm:px-12 lg:px-16 py-16">
          <div
            className="w-full max-w-[420px] space-y-8"
            style={{ opacity: mounted ? 1 : 0, transform: mounted ? "translateY(0)" : "translateY(16px)", transition: "all 0.6s cubic-bezier(0.16, 1, 0.3, 1) 0.1s" }}
          >
            {/* Heading */}
            <div className="space-y-2">
              <h2 className="text-2xl font-bold tracking-tight">
                {isArabic ? "تسجيل الدخول للمنظومة" : "Welcome back"}
              </h2>
              <p className="text-sm text-[var(--text-muted)]">
                {isArabic
                  ? "أدخل بياناتك المهنية للوصول إلى مساحة العمل السريرية"
                  : "Enter your credentials to access the clinical workspace"}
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
            <form onSubmit={handleSubmit} className="space-y-5">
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

              {/* Password */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <label className="text-[13px] font-medium text-[var(--text-secondary)] block">
                    {isArabic ? "كلمة المرور" : "Password"}
                  </label>
                  <button
                    type="button"
                    onClick={() =>
                      alert(
                        isArabic
                          ? "يرجى التواصل مع مسؤول النظام لإعادة تعيين كلمة المرور."
                          : "Please contact your system administrator to reset your password."
                      )
                    }
                    className="text-xs text-[var(--brand-text)] hover:underline font-medium"
                  >
                    {isArabic ? "نسيت كلمة المرور؟" : "Forgot password?"}
                  </button>
                </div>
                <div className="relative">
                  <Lock className="absolute top-1/2 -translate-y-1/2 left-3.5 rtl:left-auto rtl:right-3.5 w-4 h-4 text-[var(--text-muted)]" />
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    autoComplete="current-password"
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

              {/* Remember */}
              <div className="flex items-center gap-2.5">
                <input
                  type="checkbox"
                  id="remember"
                  checked={rememberMe}
                  onChange={(e) => setRememberMe(e.target.checked)}
                  className="w-4 h-4 rounded border-[var(--border-app)] text-blue-600 focus:ring-blue-500/20 cursor-pointer"
                />
                <label htmlFor="remember" className="text-[13px] text-[var(--text-muted)] cursor-pointer select-none">
                  {isArabic ? "تذكر جلسة العمل السريرية" : "Keep me signed in"}
                </label>
              </div>

              {/* Submit */}
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white font-semibold rounded-xl py-3 text-sm shadow-sm hover:shadow-lg hover:shadow-blue-600/20 active:scale-[0.98] transition-all flex items-center justify-center gap-2"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>{isArabic ? "جاري تسجيل الدخول..." : "Signing in..."}</span>
                  </>
                ) : (
                  <span>{isArabic ? "تسجيل الدخول" : "Sign In"}</span>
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
              {isArabic ? "ليس لديك حساب سريري؟" : "Don't have an account?"}{" "}
              <Link
                href="/register"
                className="font-semibold text-[var(--brand-text)] hover:underline inline-flex items-center gap-1"
              >
                {isArabic ? "إنشاء حساب جديد" : "Create account"}
                <ArrowRight className="w-3.5 h-3.5 rtl:rotate-180" />
              </Link>
            </p>

            {/* Trust badges */}
            <div className="flex items-center justify-center gap-4 pt-2">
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
