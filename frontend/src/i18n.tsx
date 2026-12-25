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
  courses: {
    title: string;
    subtitle: string;
    myCourses: string;
    catalogue: string;
    catalogueHint: string;
    searchCatalogue: string;
    createCourse: string;
    courseName: string;
    courseCode: string;
    description: string;
    create: string;
    creating: string;
    noCourses: string;
    noCoursesHint: string;
    noCatalogue: string;
    topics: string;
    noTopics: string;
    addTopic: string;
    topicTitle: string;
    add: string;
    addSubtopic: string;
    rename: string;
    delete: string;
    save: string;
    cancel: string;
    duplicate: string;
    duplicating: string;
    edit: string;
    overview: string;
    materials: string;
    materialsHint: string;
    personal: string;
    catalogueBadge: string;
    select: string;
    selected: string;
    remove: string;
    studied: string;
    completed: string;
    back: string;
    loading: string;
    notFound: string;
    progress: string;
    confirmDeleteTopic: string;
    confirmDeleteCourse: string;
    statuses: {
      not_started: string;
      learning: string;
      practicing: string;
      needs_revision: string;
      understood: string;
      completed: string;
    };
  };
  chat: {
    title: string;
    subtitle: string;
    conversations: string;
    newChat: string;
    noConversations: string;
    noConversationsHint: string;
    emptyTitle: string;
    emptyHint: string;
    inputPlaceholder: string;
    send: string;
    stop: string;
    stopping: string;
    regenerate: string;
    editingMessage: string;
    edit: string;
    saveEdit: string;
    cancelEdit: string;
    thinking: string;
    statuses: {
      pending: string;
      streaming: string;
      complete: string;
      stopped: string;
      error: string;
    };
    delete: string;
    confirmDelete: string;
    previousBranch: string;
    nextBranch: string;
    power: string;
    powers: {
      auto: string;
      low: string;
      medium: string;
      high: string;
    };
    course: string;
    noCourse: string;
    topic: string;
    noTopic: string;
    loading: string;
    notFound: string;
    notFoundHint: string;
    errorFallback: string;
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
    },
    home: {
      title: "Your academic workspace is live",
      subtitle:
        "Accounts, courses and topic progress are wired together. System health updates below.",
      systemStatus: "System status",
      checking: "Checking…",
      unreachable: "Backend unreachable — start the API with `make dev`.",
      nextTitle: "What's next",
      nextBody:
        "Day 5 adds context-aware chat with streaming, maths rendering and branching.",
      checks: "Subsystem checks",
    },
    courses: {
      title: "Courses",
      subtitle:
        "Your personal courses and the shared course catalogue. Select a catalogue course or create your own.",
      myCourses: "My courses",
      catalogue: "Course catalogue",
      catalogueHint:
        "Official courses already in the system. Select one to track it and your progress.",
      searchCatalogue: "Search catalogue…",
      createCourse: "Create a course",
      courseName: "Course name",
      courseCode: "Course code (optional)",
      description: "Description (optional)",
      create: "Create course",
      creating: "Creating…",
      noCourses: "No courses yet",
      noCoursesHint: "Create a personal course or select one from the catalogue.",
      noCatalogue: "No catalogue courses available yet.",
      topics: "Topics",
      noTopics: "No topics yet. Add the first topic to start building your course structure.",
      addTopic: "Add topic",
      topicTitle: "Topic title",
      add: "Add",
      addSubtopic: "Add subtopic",
      rename: "Rename",
      delete: "Delete",
      save: "Save",
      cancel: "Cancel",
      duplicate: "Duplicate",
      duplicating: "Duplicating…",
      edit: "Edit course",
      overview: "Overview",
      materials: "Materials",
      materialsHint: "Uploads, extracted text and searchable materials arrive on Day 8.",
      personal: "Personal",
      catalogueBadge: "Catalogue",
      select: "Select",
      selected: "Selected",
      remove: "Remove",
      studied: "studied",
      completed: "completed",
      back: "Back to courses",
      loading: "Loading…",
      notFound: "Course not found.",
      progress: "Progress",
      confirmDeleteTopic: "Delete this topic and its subtopics?",
      confirmDeleteCourse: "Delete this course and all its topics?",
      statuses: {
        not_started: "Not started",
        learning: "Learning",
        practicing: "Practicing",
        needs_revision: "Needs revision",
        understood: "Understood",
        completed: "Completed",
      },
    },
    chat: {
      title: "Chat",
      subtitle: "Ask questions, follow worked examples and branch a conversation when you want a different explanation.",
      conversations: "Conversations",
      newChat: "New chat",
      noConversations: "No conversations yet",
      noConversationsHint: "Start a chat and it will appear here.",
      emptyTitle: "Start a conversation",
      emptyHint: "Pick a course if you want context, choose an AI power, and send your first question.",
      inputPlaceholder: "Ask anything about your course…",
      send: "Send",
      stop: "Stop",
      stopping: "Stopping…",
      regenerate: "Regenerate",
      editingMessage: "Editing message",
      edit: "Edit",
      saveEdit: "Save & regenerate",
      cancelEdit: "Cancel",
      thinking: "Thinking…",
      statuses: {
        pending: "Pending",
        streaming: "Streaming",
        complete: "Complete",
        stopped: "Stopped",
        error: "Error",
      },
      delete: "Delete conversation",
      confirmDelete: "Delete this conversation and all its branches?",
      previousBranch: "Previous branch",
      nextBranch: "Next branch",
      power: "AI power",
      powers: {
        auto: "Auto",
        low: "Low",
        medium: "Medium",
        high: "High",
      },
      course: "Course",
      noCourse: "No course",
      topic: "Topic",
      noTopic: "No topic",
      loading: "Loading…",
      notFound: "Conversation not found.",
      notFoundHint: "It may have been deleted, or you may not have access to it.",
      errorFallback: "Request failed",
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
    },
    home: {
      title: "আপনার একাডেমিক ওয়ার্কস্পেস চালু হয়েছে",
      subtitle: "অ্যাকাউন্ট, কোর্স ও টপিকের অগ্রগতি সংযুক্ত হয়েছে। নিচে সিস্টেমের স্বাস্থ্য দেখুন।",
      systemStatus: "সিস্টেম স্ট্যাটাস",
      checking: "যাচাই হচ্ছে…",
      unreachable: "ব্যাকএন্ডে পৌঁছানো যাচ্ছে না — `make dev` চালান।",
      nextTitle: "পরবর্তী ধাপ",
      nextBody: "পঞ্চম দিনে স্ট্রিমিং, গণিত রেন্ডারিং ও শাখাসহ প্রসঙ্গ-সচেতন চ্যাট যোগ হবে।",
      checks: "সাবসিস্টেম যাচাই",
    },
    courses: {
      title: "কোর্স",
      subtitle:
        "আপনার ব্যক্তিগত কোর্স এবং শেয়ার্ড কোর্স ক্যাটালগ। ক্যাটালগ থেকে কোর্স বেছে নিন বা নিজের কোর্স তৈরি করুন।",
      myCourses: "আমার কোর্স",
      catalogue: "কোর্স ক্যাটালগ",
      catalogueHint: "সিস্টেমে থাকা অফিসিয়াল কোর্স। অগ্রগতি ট্র্যাক করতে একটি কোর্স নির্বাচন করুন।",
      searchCatalogue: "ক্যাটালগে খুঁজুন…",
      createCourse: "নতুন কোর্স তৈরি করুন",
      courseName: "কোর্সের নাম",
      courseCode: "কোর্স কোড (ঐচ্ছিক)",
      description: "বিবরণ (ঐচ্ছিক)",
      create: "কোর্স তৈরি করুন",
      creating: "তৈরি হচ্ছে…",
      noCourses: "এখনও কোনো কোর্স নেই",
      noCoursesHint: "একটি ব্যক্তিগত কোর্স তৈরি করুন বা ক্যাটালগ থেকে একটি নির্বাচন করুন।",
      noCatalogue: "এখনও কোনো ক্যাটালগ কোর্স নেই।",
      topics: "টপিক",
      noTopics: "এখনও কোনো টপিক নেই। কোর্সের কাঠামো তৈরি করতে প্রথম টপিক যোগ করুন।",
      addTopic: "টপিক যোগ করুন",
      topicTitle: "টপিকের নাম",
      add: "যোগ করুন",
      addSubtopic: "সাবটপিক যোগ করুন",
      rename: "নাম বদলান",
      delete: "মুছুন",
      save: "সংরক্ষণ",
      cancel: "বাতিল",
      duplicate: "কপি করুন",
      duplicating: "কপি হচ্ছে…",
      edit: "কোর্স সম্পাদনা",
      overview: "পরিক্রমা",
      materials: "ম্যাটেরিয়াল",
      materialsHint: "আপলোড, এক্সট্র্যাক্ট করা টেক্সট ও অনুসন্ধানযোগ্য ম্যাটেরিয়াল অষ্টম দিনে যোগ হবে।",
      personal: "ব্যক্তিগত",
      catalogueBadge: "ক্যাটালগ",
      select: "নির্বাচন করুন",
      selected: "নির্বাচিত",
      remove: "সরান",
      studied: "অধ্যয়ন হয়েছে",
      completed: "সম্পন্ন",
      back: "কোর্স তালিকায় ফিরুন",
      loading: "লোড হচ্ছে…",
      notFound: "কোর্স পাওয়া যায়নি।",
      progress: "অগ্রগতি",
      confirmDeleteTopic: "এই টপিক ও এর সাবটপিক মুছে ফেলবেন?",
      confirmDeleteCourse: "এই কোর্স ও এর সব টপিক মুছে ফেলবেন?",
      statuses: {
        not_started: "শুরু হয়নি",
        learning: "শিখছি",
        practicing: "অনুশীলন",
        needs_revision: "রিভিশন দরকার",
        understood: "বুঝেছি",
        completed: "সম্পন্ন",
      },
    },
    chat: {
      title: "চ্যাট",
      subtitle: "প্রশ্ন করুন, উদাহরণসহ সমাধান দেখুন এবং ভিন্ন ব্যাখ্যা চাইলে কথোপকথনের নতুন শাখা তৈরি করুন।",
      conversations: "কথোপকথন",
      newChat: "নতুন চ্যাট",
      noConversations: "এখনও কোনো কথোপকথন নেই",
      noConversationsHint: "চ্যাট শুরু করুন, এটি এখানে দেখা যাবে।",
      emptyTitle: "কথোপকথন শুরু করুন",
      emptyHint: "প্রসঙ্গ যোগ করতে কোর্স বেছে নিন, AI শক্তি নির্বাচন করুন এবং প্রথম প্রশ্ন পাঠান।",
      inputPlaceholder: "আপনার কোর্স সম্পর্কে যেকোনো কিছু জিজ্ঞাসা করুন…",
      send: "পাঠান",
      stop: "থামান",
      stopping: "থামানো হচ্ছে…",
      regenerate: "পুনরায় তৈরি",
      editingMessage: "বার্তা সম্পাদনা",
      edit: "সম্পাদনা",
      saveEdit: "সংরক্ষণ ও পুনরায় তৈরি",
      cancelEdit: "বাতিল",
      thinking: "ভাবছে…",
      statuses: {
        pending: "অপেক্ষমাণ",
        streaming: "স্ট্রিম হচ্ছে",
        complete: "সম্পন্ন",
        stopped: "থামানো হয়েছে",
        error: "ত্রুটি",
      },
      delete: "কথোপকথন মুছুন",
      confirmDelete: "এই কথোপকথন ও এর সব শাখা মুছে ফেলবেন?",
      previousBranch: "আগের শাখা",
      nextBranch: "পরের শাখা",
      power: "AI শক্তি",
      powers: {
        auto: "স্বয়ংক্রিয়",
        low: "কম",
        medium: "মাঝারি",
        high: "বেশি",
      },
      course: "কোর্স",
      noCourse: "কোর্স নেই",
      topic: "টপিক",
      noTopic: "টপিক নেই",
      loading: "লোড হচ্ছে…",
      notFound: "কথোপকথন পাওয়া যায়নি।",
      notFoundHint: "এটি মুছে ফেলা হতে পারে, অথবা আপনার প্রবেশাধিকার নেই।",
      errorFallback: "অনুরোধ ব্যর্থ হয়েছে",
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
