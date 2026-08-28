"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Activity,
  BookOpen,
  Building2,
  CheckCircle2,
  ChevronDown,
  Globe,
  Hospital,
  LogOut,
  Mail,
  Moon,
  PanelLeft,
  Search,
  ShieldCheck,
  Stethoscope,
  Sun,
  Terminal,
  User,
} from "lucide-react";

export type NavTab = "query" | "vignette" | "compare" | "admin";

interface HeaderProps {
  activeTab: NavTab;
  onTabChange: (tab: NavTab) => void;
  isArabic: boolean;
  onToggleLanguage: () => void;
  isDarkMode: boolean;
  onToggleDarkMode: () => void;
  onToggleSidebar?: () => void;
  isSidebarOpen?: boolean;
  currentUser?: any | null;
  onLogout?: () => void;
  onOpenApiModal?: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  activeTab,
  onTabChange,
  isArabic,
  onToggleLanguage,
  isDarkMode,
  onToggleDarkMode,
  onToggleSidebar,
  isSidebarOpen = false,
  currentUser,
  onLogout,
  onOpenApiModal,
}) => {
  const [isProfileOpen, setIsProfileOpen] = useState<boolean>(false);
  const profileRef = useRef<HTMLDivElement>(null);

  // Close dropdown on click outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (profileRef.current && !profileRef.current.contains(event.target as Node)) {
        setIsProfileOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const getInitials = (name?: string) => {
    if (!name) return "Dr";
    const parts = name.trim().split(" ");
    if (parts.length >= 2) {
      return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
    }
    return name.slice(0, 2).toUpperCase();
  };

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--border-app)] bg-[var(--bg-surface)] backdrop-blur-md">
      <div className="w-full px-3 sm:px-6 h-16 flex items-center justify-between gap-2 sm:gap-4">
        {/* Left Section: Sidebar Toggle (if logged in & on query tab) + Brand Logo */}
        <div className="flex items-center gap-2.5 shrink-0">
          {currentUser && onToggleSidebar && activeTab === "query" && (
            <button
              onClick={onToggleSidebar}
              className="p-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-subtle)] transition shrink-0"
              title="Toggle Conversations Sidebar"
            >
              <PanelLeft className="w-4 h-4" />
            </button>
          )}

          <div
            onClick={() => {
              if (currentUser) onTabChange("query");
            }}
            className={`flex items-center gap-2.5 text-left rtl:text-right group shrink-0 ${
              currentUser ? "cursor-pointer" : "cursor-default"
            }`}
          >
            <div className="w-8 h-8 rounded-xl bg-blue-600 flex items-center justify-center text-white shadow-sm group-hover:scale-105 transition-transform shrink-0">
              <Activity className="w-4 h-4" />
            </div>
            <span className="font-bold text-sm sm:text-base tracking-tight text-[var(--text-primary)] truncate hidden lg:inline">
              {isArabic ? "منصة الأدلة السريرية" : "Medical Evidence AI"}
            </span>
          </div>
        </div>

        {/* Center Section: Navigation Tabs (Centered & Flexible) */}
        <div className="flex-1 flex items-center justify-center min-w-0 px-1 sm:px-2">
          {currentUser ? (
            <nav className="flex items-center p-1 bg-[var(--bg-subtle)] rounded-xl border border-[var(--border-subtle)] max-w-full overflow-x-auto no-scrollbar">
              {/* TAB 1: Evidence Chat */}
              <button
                onClick={() => onTabChange("query")}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap shrink-0 ${
                  activeTab === "query"
                    ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-sm border border-[var(--border-app)]"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                <Search className="w-3.5 h-3.5" />
                <span>{isArabic ? "محادثة الأدلة" : "Evidence Chat"}</span>
              </button>

              {/* TAB 2: Case Simulator */}
              <button
                onClick={() => onTabChange("vignette")}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap shrink-0 ${
                  activeTab === "vignette"
                    ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-sm border border-[var(--border-app)]"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                <Stethoscope className="w-3.5 h-3.5" />
                <span>{isArabic ? "محاكي الحالات" : "Case Simulator"}</span>
              </button>

              {/* TAB 3: Guideline Explorer */}
              <button
                onClick={() => onTabChange("compare")}
                className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap shrink-0 ${
                  activeTab === "compare"
                    ? "bg-[var(--bg-surface)] text-blue-600 dark:text-blue-400 shadow-sm border border-[var(--border-app)]"
                    : "text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
                }`}
              >
                <BookOpen className="w-3.5 h-3.5" />
                <span>{isArabic ? "مكتبة الأدلة" : "Guideline Explorer"}</span>
              </button>

              {/* TAB 4: Admin (If Admin Role) */}
              {currentUser.role === "admin" && (
                <button
                  onClick={() => onTabChange("admin")}
                  className={`flex items-center gap-1.5 px-2.5 sm:px-3 py-1.5 rounded-lg text-xs font-semibold transition-all whitespace-nowrap shrink-0 ${
                    activeTab === "admin"
                      ? "bg-purple-600 text-white shadow-sm"
                      : "text-purple-600 dark:text-purple-400 hover:bg-purple-500/10"
                  }`}
                >
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>{isArabic ? "لوحة الإدارة" : "Admin"}</span>
                </button>
              )}
            </nav>
          ) : (
            <div className="hidden md:flex items-center gap-2 text-xs text-[var(--text-muted)]">
              <span>{isArabic ? "بوابة الأطباء المعتمدة لبروتوكولات NICE & WHO" : "Clinical Decision Support Portal"}</span>
            </div>
          )}
        </div>

        {/* Right Section: Theme + Lang + Auth/Profile */}
        <div className="flex items-center gap-2 justify-end min-w-0">
          {/* Dark / Light Mode Toggle */}
          <button
            onClick={onToggleDarkMode}
            className="p-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition"
            title={isDarkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
            aria-label="Toggle theme"
          >
            {isDarkMode ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-slate-600" />}
          </button>

          {/* Language Switcher */}
          <button
            onClick={onToggleLanguage}
            className="px-2.5 py-1.5 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] text-xs font-semibold flex items-center gap-1.5 transition"
            title="Toggle Language"
          >
            <Globe className="w-3.5 h-3.5" />
            <span>{isArabic ? "English" : "العربية"}</span>
          </button>

          {/* Modern Ultra-Compact User Profile Pill */}
          {currentUser ? (
            <div className="relative" ref={profileRef}>
              {/* Profile Trigger Button */}
              <button
                onClick={() => setIsProfileOpen(!isProfileOpen)}
                className="flex items-center gap-1.5 p-1 pr-2 rtl:pr-1 rtl:pl-2 rounded-xl border border-[var(--border-app)] bg-[var(--bg-surface)] hover:bg-[var(--bg-subtle)] hover:border-blue-500/30 transition shadow-2xs group"
                title={currentUser.full_name}
              >
                {/* Avatar Badge with Status Dot */}
                <div className="relative shrink-0">
                  <div
                    className={`w-7 h-7 rounded-lg text-white font-bold text-xs flex items-center justify-center shadow-xs group-hover:scale-105 transition-transform ${
                      currentUser.role === "admin"
                        ? "bg-gradient-to-tr from-purple-600 to-indigo-600"
                        : "bg-gradient-to-tr from-blue-600 to-indigo-600"
                    }`}
                  >
                    {getInitials(currentUser.full_name)}
                  </div>
                  <span className="absolute -bottom-0.5 -right-0.5 rtl:-left-0.5 rtl:right-auto w-2 h-2 rounded-full bg-emerald-500 ring-2 ring-[var(--bg-surface)]" />
                </div>

                {/* Short Role / Name Label */}
                <span className="text-xs font-bold text-[var(--text-primary)] max-w-[85px] truncate hidden md:inline">
                  {currentUser.role === "admin"
                    ? (isArabic ? "مسؤول" : "Admin")
                    : (currentUser.full_name ? currentUser.full_name.split(" ")[0] : (isArabic ? "طبيب" : "Clinician"))}
                </span>

                <ChevronDown
                  className={`w-3.5 h-3.5 text-[var(--text-muted)] group-hover:text-[var(--text-primary)] transition-transform duration-200 ${
                    isProfileOpen ? "rotate-180" : ""
                  }`}
                />
              </button>

              {/* Sleek Profile Dropdown */}
              {isProfileOpen && (
                <div
                  dir={isArabic ? "rtl" : "ltr"}
                  className="absolute right-0 rtl:right-auto rtl:left-0 mt-2 w-64 bg-[var(--bg-surface)] border border-[var(--border-app)] rounded-2xl shadow-xl p-3 space-y-3 z-50 animate-fadeIn"
                >
                  {/* Doctor Info Card */}
                  <div className="flex items-center gap-3 p-2 rounded-xl bg-[var(--bg-subtle)]">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-600 text-white font-bold text-sm flex items-center justify-center shrink-0 shadow-sm">
                      {getInitials(currentUser.full_name)}
                    </div>
                    <div className="space-y-0.5 min-w-0 flex-1">
                      <div className="font-bold text-xs text-[var(--text-primary)] truncate">
                        {currentUser.full_name}
                      </div>
                      <div className="text-[11px] text-[var(--text-muted)] truncate flex items-center gap-1">
                        <Mail className="w-2.5 h-2.5 shrink-0" />
                        <span className="truncate">{currentUser.email}</span>
                      </div>
                    </div>
                  </div>

                  {/* Role & Affiliation */}
                  <div className="space-y-1.5 px-1 text-xs">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="text-[var(--text-muted)]">
                        {isArabic ? "الصلاحية السريرية:" : "Clinical Role:"}
                      </span>
                      <span className="px-2 py-0.5 rounded-md text-[10px] font-bold bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
                        {currentUser.role === "admin" ? "Admin" : "Clinician"}
                      </span>
                    </div>

                    {currentUser.organization_name && (
                      <div className="flex items-center justify-between text-[11px]">
                        <span className="text-[var(--text-muted)]">
                          {isArabic ? "المؤسسة:" : "Hospital:"}
                        </span>
                        <span className="text-[var(--text-secondary)] font-medium truncate max-w-[130px]">
                          {currentUser.organization_name}
                        </span>
                      </div>
                    )}

                    <div className="flex items-center gap-1.5 text-[10px] text-emerald-600 dark:text-emerald-400 pt-1 font-medium">
                      <CheckCircle2 className="w-3 h-3 shrink-0" />
                      <span>{isArabic ? "جلسة استشارة سريرية موثقة" : "Active Verified Session"}</span>
                    </div>
                  </div>

                  <div className="border-t border-[var(--border-subtle)]" />

                  {/* Developer API Console Link (Before Sign Out) */}
                  {onOpenApiModal && (
                    <button
                      onClick={() => {
                        setIsProfileOpen(false);
                        onOpenApiModal();
                      }}
                      className="w-full flex items-center justify-start gap-2.5 p-2 rounded-xl text-xs font-semibold text-[var(--text-primary)] hover:bg-blue-500/10 hover:text-blue-600 dark:hover:text-blue-400 transition"
                    >
                      <Terminal className="w-4 h-4 text-blue-500 shrink-0" />
                      <span>{isArabic ? "مفاتيح API والتكامل البرمجي" : "API Keys & Developer Console"}</span>
                    </button>
                  )}

                  {/* Logout Action Button */}
                  <button
                    onClick={() => {
                      setIsProfileOpen(false);
                      if (onLogout) onLogout();
                    }}
                    className="w-full flex items-center justify-center gap-2 p-2 rounded-xl text-xs font-semibold text-rose-600 dark:text-rose-400 hover:bg-rose-500/10 transition"
                  >
                    <LogOut className="w-3.5 h-3.5" />
                    <span>{isArabic ? "تسجيل الخروج من المنظومة" : "Sign Out"}</span>
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                href="/login"
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-[var(--border-app)] hover:bg-[var(--bg-subtle)] text-[var(--text-primary)] text-xs font-semibold shadow-2xs transition"
              >
                <User className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
                <span>{isArabic ? "دخول" : "Sign In"}</span>
              </Link>
              <Link
                href="/register"
                className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold shadow-sm transition"
              >
                <span>{isArabic ? "إنشاء حساب" : "Register"}</span>
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
