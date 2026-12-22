import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Lang = "en" | "bn";

interface Messages {
  brand: string;
  tagline: string;
  nav: {
    home: string;
    chat: string;
    courses: string;
    materials: string;
    assignments: string;
    exams: string;
    activity: string;
    wallet: string;
    settings: string;
  };
  common: {
    signIn: string;
    signUp: string;
    email: string;
    password: string;
    fullName: string;
    continueWithGoogle: string;
    forgotPassword: string;
  };
  auth: {
    welcomeBack: string;
    loginSubtitle: string;
    createAccount: string;
    registerSubtitle: string;
    noAccount: string;
    haveAccount: string;
    day2Note: string;
  };
  home: {
    title: string;
    subtitle: string;
    systemStatus: string;
    checking: string;
    unreachable: string;
    nextTitle: string;
    nextBody: string;
    checks: string;
  };
  placeholder: {
    comingSoon: string;
  };
}

const messages: Record<Lang, Messages> = {
  en: {
    brand: "VibeStudyAI",
    tagline: "Personal Academic Intelligence",
    nav: {
      home: "Dashboard",
      chat: "Chat",
      courses: "Courses",
      materials: "Materials",
      assignments: "Assignments",
      exams: "Exam Prep",
      activity: "AI Activity",
      wallet: "Wallet",
      settings: "Settings",
    },
    common: {
      signIn: "Sign in",
      signUp: "Sign up",
      email: "Email",
      password: "Password",
      fullName: "Full name",
      continueWithGoogle: "Continue with Google",
      forgotPassword: "Forgot password?",
    },
    auth: {
      welcomeBack: "Welcome back",
      loginSubtitle: "Sign in to continue your study workspace.",
      createAccount: "Create your account",
      registerSubtitle: "Start studying on your own terms — no university required.",
      noAccount: "New to VibeStudyAI?",
      haveAccount: "Already have an account?",
      day2Note: "Account authentication lands on Day 2. This is a UI preview.",
    },
    home: {
      title: "Day 1 scaffold is live",
      subtitle: "Backend, worker, beat and frontend are wired together. System health updates below.",
      systemStatus: "System status",
      checking: "Checking…",
      unreachable: "Backend unreachable — start the API with `make dev`.",
      nextTitle: "What's next",
      nextBody: "Day 2 adds accounts, roles and the full auth flow. Use the sidebar to explore the app shell.",
      checks: "Subsystem checks",
    },
    placeholder: {
      comingSoon: "This module is scaffolded and arrives in a later day of the plan.",
    },
  },
  bn: {
    brand: "VibeStudyAI",
    tagline: "ব্যক্তিগত একাডেমিক বুদ্ধিমত্তা",
    nav: {
      home: "ড্যাশবোর্ড",
      chat: "চ্যাট",
      courses: "কোর্স",
      materials: "ম্যাটেরিয়াল",
      assignments: "অ্যাসাইনমেন্ট",
      exams: "পরীক্ষা প্রস্তুতি",
      activity: "AI কার্যকলাপ",
      wallet: "ওয়ালেট",
      settings: "সেটিংস",
    },
    common: {
      signIn: "সাইন ইন",
      signUp: "সাইন আপ",
      email: "ইমেইল",
      password: "পাসওয়ার্ড",
      fullName: "পুরো নাম",
      continueWithGoogle: "Google দিয়ে চালিয়ে যান",
      forgotPassword: "পাসওয়ার্ড ভুলে গেছেন?",
    },
    auth: {
      welcomeBack: "আবার স্বাগতম",
      loginSubtitle: "আপনার পড়াশোনার ওয়ার্কস্পেসে প্রবেশ করুন।",
      createAccount: "অ্যাকাউন্ট তৈরি করুন",
      registerSubtitle: "বিশ্ববিদ্যালয় ছাড়াই নিজের মতো পড়াশোনা শুরু করুন।",
      noAccount: "VibeStudyAI-তে নতুন?",
      haveAccount: "আগেই অ্যাকাউন্ট আছে?",
      day2Note: "অ্যাকাউন্ট অথেন্টিকেশন দ্বিতীয় দিনে যোগ হবে। এটি একটি UI প্রিভিউ।",
    },
    home: {
      title: "প্রথম দিনের কাঠামো চালু হয়েছে",
      subtitle: "ব্যাকএন্ড, ওয়ার্কার, বিট ও ফ্রন্টএন্ড সংযুক্ত। নিচে সিস্টেমের স্বাস্থ্য দেখুন।",
      systemStatus: "সিস্টেম স্ট্যাটাস",
      checking: "যাচাই হচ্ছে…",
      unreachable: "ব্যাকএন্ডে পৌঁছানো যাচ্ছে না — `make dev` চালান।",
      nextTitle: "পরবর্তী ধাপ",
      nextBody: "দ্বিতীয় দিনে অ্যাকাউন্ট, রোল ও সম্পূর্ণ অথেন্টিকেশন ফ্লো যোগ হবে।",
      checks: "সাবসিস্টেম যাচাই",
    },
    placeholder: {
      comingSoon: "এই মডিউলের কাঠামো তৈরি হয়েছে, প্ল্যানের পরবর্তী দিনে এটি যুক্ত হবে।",
    },
  },
};

interface I18nContextValue {
  lang: Lang;
  setLang: (lang: Lang) => void;
  toggleLang: () => void;
  t: Messages;
}

const I18nContext = createContext<I18nContextValue | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(() => {
    const stored = localStorage.getItem("vs_lang");
    return stored === "bn" ? "bn" : "en";
  });

  useEffect(() => {
    localStorage.setItem("vs_lang", lang);
    document.documentElement.lang = lang;
  }, [lang]);

  const value: I18nContextValue = {
    lang,
    setLang,
    toggleLang: () => setLang((current) => (current === "en" ? "bn" : "en")),
    t: messages[lang],
  };

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nContextValue {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used within I18nProvider");
  return ctx;
}
