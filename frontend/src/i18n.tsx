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
    guestCta: string;
    guestHint: string;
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
    searchPlaceholder: string;
    allFolders: string;
    unfiled: string;
    newFolder: string;
    folderNamePlaceholder: string;
    deleteFolderConfirm: string;
    folder: string;
    noFolder: string;
    explanationStyle: string;
    explanationStyles: {
      default: string;
      simple: string;
      detailed: string;
      faculty: string;
      derivation: string;
      exam: string;
      revision_notes: string;
      analogies: string;
    };
    copy: string;
    copied: string;
    copyError: string;
    bookmark: string;
    bookmarked: string;
    helpful: string;
    notHelpful: string;
    saveNote: string;
    addToCollection: string;
    report: string;
    reportReasonPlaceholder: string;
    submitReport: string;
    reported: string;
    noteTitlePlaceholder: string;
    noteContentPlaceholder: string;
    chooseCollection: string;
    newCollectionName: string;
    createCollection: string;
    save: string;
    saving: string;
    noteSaved: string;
    collected: string;
    library: string;
    cancel: string;
  };
  wallet: {
    title: string;
    subtitle: string;
    available: string;
    total: string;
    freeCredits: string;
    paidCredits: string;
    reservedFree: string;
    reservedPaid: string;
    plan: string;
    renews: string;
    monthlyCredits: string;
    maxPower: string;
    price: string;
    plans: string;
    currentPlan: string;
    retry: string;
    switchPlan: string;
    switching: string;
    switchConfirm: string;
    pricing: string;
    usdRate: string;
    serviceFee: string;
    embeddingModel: string;
    usage: string;
    transactions: string;
    noUsage: string;
    noTransactions: string;
    date: string;
    task: string;
    model: string;
    tokens: string;
    credits: string;
    cost: string;
    status: string;
    kind: string;
    pool: string;
    amount: string;
    balances: string;
    description: string;
    loading: string;
    loadError: string;
    updated: string;
  };
  guest: {
    title: string;
    subtitle: string;
    emptyTitle: string;
    emptyHint: string;
    placeholder: string;
    send: string;
    sending: string;
    remaining: string;
    limitReached: string;
    unavailable: string;
    signUpCta: string;
    signInCta: string;
    style: string;
    replyBy: string;
    errorFallback: string;
  };
  library: {
    title: string;
    subtitle: string;
    collections: string;
    notes: string;
    newCollection: string;
    collectionName: string;
    description: string;
    create: string;
    creating: string;
    emptyCollections: string;
    emptyNotes: string;
    items: string;
    itemsLabel: string;
    deleteCollectionConfirm: string;
    deleteNoteConfirm: string;
    edit: string;
    save: string;
    cancel: string;
    delete: string;
    loading: string;
    noCollection: string;
    noteTitle: string;
    noteContent: string;
    backToChat: string;
    saved: string;
    errorFallback: string;
  };
  documents: {
    title: string;
    subtitle: string;
    fileTab: string;
    urlTab: string;
    chooseFile: string;
    noFile: string;
    titlePlaceholder: string;
    contentHint: string;
    contentHints: {
      auto: string;
      handwriting: string;
      equation: string;
    };
    upload: string;
    uploading: string;
    urlPlaceholder: string;
    addUrl: string;
    addingUrl: string;
    loading: string;
    noDocuments: string;
    errorFallback: string;
    statuses: {
      pending: string;
      processing: string;
      needs_confirmation: string;
      ready: string;
      failed: string;
    };
    jobStatuses: {
      pending: string;
      running: string;
      awaiting_confirmation: string;
      completed: string;
      failed: string;
    };
    stepStatuses: {
      pending: string;
      running: string;
      waiting: string;
      completed: string;
      skipped: string;
      failed: string;
    };
    steps: {
      validate: string;
      store: string;
      fetch: string;
      clean: string;
      snapshot: string;
      extract: string;
      ocr: string;
      vision: string;
      finalize: string;
    };
    progress: string;
    download: string;
    delete: string;
    confirmDelete: string;
    retry: string;
    refetch: string;
    viewPages: string;
    hidePages: string;
    pagesTitle: string;
    pageLabel: string;
    lowConfidence: string;
    lowConfidenceCount: string;
    visionReviewTitle: string;
    visionReviewHint: string;
    visionEstimate: string;
    visionCandidate: string;
    visionApprove: string;
    visionDecline: string;
    visionApproving: string;
    visionDeclining: string;
    visionCompleted: string;
    visionDeclined: string;
    visionPending: string;
    method: string;
    confidence: string;
    noText: string;
    sourceUpload: string;
    sourceUrl: string;
    scopes: {
      personal: string;
      course: string;
      conversation: string;
    };
    visibilities: {
      private: string;
      course: string;
      public: string;
    };
    show: string;
    hide: string;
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
        "Billing, searchable folders, notes, collections and guest chat are live. Materials and uploads arrive on Day 8.",
      checks: "Subsystem checks",
      guestCta: "Try guest chat",
      guestHint: "No account needed — a few questions are on the house.",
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
      materialsHint: "Upload PDFs, images or add a web page. Extracted text and page-level confidence appear here.",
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
      searchPlaceholder: "Search conversations…",
      allFolders: "All folders",
      unfiled: "Unfiled",
      newFolder: "New folder",
      folderNamePlaceholder: "Folder name",
      deleteFolderConfirm: "Delete this folder? Its conversations stay in Unfiled.",
      folder: "Folder",
      noFolder: "No folder",
      explanationStyle: "Explanation style",
      explanationStyles: {
        default: "Default",
        simple: "Simple",
        detailed: "Detailed",
        faculty: "Faculty style",
        derivation: "Derivation",
        exam: "Exam-oriented",
        revision_notes: "Revision notes",
        analogies: "Analogies",
      },
      copy: "Copy",
      copied: "Copied",
      copyError: "Could not copy to clipboard.",
      bookmark: "Bookmark",
      bookmarked: "Bookmarked",
      helpful: "Helpful",
      notHelpful: "Not helpful",
      saveNote: "Save note",
      addToCollection: "Add to collection",
      report: "Report",
      reportReasonPlaceholder: "Why are you reporting this answer?",
      submitReport: "Submit report",
      reported: "Reported",
      noteTitlePlaceholder: "Note title (optional)",
      noteContentPlaceholder: "Note content",
      chooseCollection: "Collection (optional)",
      newCollectionName: "New collection name",
      createCollection: "Create collection",
      save: "Save",
      saving: "Saving…",
      noteSaved: "Note saved",
      collected: "Added to collection",
      library: "Notes & collections",
      cancel: "Cancel",
    },
    wallet: {
      title: "Wallet",
      subtitle: "Credits, usage and your billing plan in one place.",
      available: "Available",
      total: "Total available",
      freeCredits: "Free credits",
      paidCredits: "Paid credits",
      reservedFree: "Reserved free",
      reservedPaid: "Reserved paid",
      plan: "Plan",
      renews: "Current period ends",
      monthlyCredits: "Monthly credits",
      maxPower: "Max AI power",
      price: "Price",
      plans: "Plans",
      currentPlan: "Current plan",
      retry: "Retry",
      switchPlan: "Switch to this plan",
      switching: "Switching…",
      switchConfirm: "Switch to this plan?",
      pricing: "Pricing settings",
      usdRate: "USD to BDT rate",
      serviceFee: "Service fee",
      embeddingModel: "Embedding model",
      usage: "Usage history",
      transactions: "Credit ledger",
      noUsage: "No usage records yet. Start a chat to see usage here.",
      noTransactions: "No credit transactions yet.",
      date: "Date",
      task: "Task",
      model: "Model",
      tokens: "Tokens",
      credits: "Credits",
      cost: "Cost (USD)",
      status: "Status",
      kind: "Kind",
      pool: "Pool",
      amount: "Amount",
      balances: "Balances after",
      description: "Description",
      loading: "Loading wallet…",
      loadError: "Could not load wallet data.",
      updated: "Updated",
    },
    guest: {
      title: "Guest chat",
      subtitle: "Try a few questions without creating an account.",
      emptyTitle: "Ask your first question",
      emptyHint: "Pick an explanation style and send a question. Guest chat has a small daily allowance.",
      placeholder: "Ask a question…",
      send: "Send",
      sending: "Thinking…",
      remaining: "{remaining} of {limit} guest questions remaining today",
      limitReached: "Guest allowance reached. Create a free account to keep chatting.",
      unavailable: "The AI tutor is temporarily unavailable. Please try again.",
      signUpCta: "Create free account",
      signInCta: "Sign in",
      style: "Explanation style",
      replyBy: "Guest answer",
      errorFallback: "Request failed",
    },
    library: {
      title: "Notes & collections",
      subtitle: "Answers you saved and grouped for revision.",
      collections: "Collections",
      notes: "Notes",
      newCollection: "New collection",
      collectionName: "Collection name",
      description: "Description (optional)",
      create: "Create",
      creating: "Creating…",
      emptyCollections: "No collections yet. Create one or add an answer from chat.",
      emptyNotes: "No notes yet. Save any answer from chat to build your revision notes.",
      items: "Items",
      itemsLabel: "{count} items",
      deleteCollectionConfirm: "Delete this collection? Saved notes stay and are unlinked.",
      deleteNoteConfirm: "Delete this note?",
      edit: "Edit",
      save: "Save",
      cancel: "Cancel",
      delete: "Delete",
      loading: "Loading library…",
      noCollection: "No collection",
      noteTitle: "Title",
      noteContent: "Note",
      backToChat: "Back to chat",
      saved: "Saved.",
      errorFallback: "Request failed",
    },
    documents: {
      title: "Materials",
      subtitle: "Upload files or add a web page. Follow each ingestion step and review low-confidence pages.",
      fileTab: "Upload file",
      urlTab: "From URL",
      chooseFile: "Choose file",
      noFile: "No file selected",
      titlePlaceholder: "Title (optional)",
      contentHint: "Content hint",
      contentHints: {
        auto: "Auto-detect",
        handwriting: "Handwriting",
        equation: "Equations / maths",
      },
      upload: "Upload",
      uploading: "Uploading…",
      urlPlaceholder: "https://example.com/lecture-notes",
      addUrl: "Add URL",
      addingUrl: "Adding…",
      loading: "Loading materials…",
      noDocuments: "No materials yet. Upload a PDF, photo or add a URL to get started.",
      errorFallback: "Request failed",
      statuses: {
        pending: "Pending",
        processing: "Processing",
        needs_confirmation: "Needs confirmation",
        ready: "Ready",
        failed: "Failed",
      },
      jobStatuses: {
        pending: "Queued",
        running: "Processing",
        awaiting_confirmation: "Awaiting vision confirmation",
        completed: "Completed",
        failed: "Failed",
      },
      stepStatuses: {
        pending: "Pending",
        running: "Running",
        waiting: "Waiting",
        completed: "Done",
        skipped: "Skipped",
        failed: "Failed",
      },
      steps: {
        validate: "Validate file",
        store: "Store securely",
        fetch: "Fetch URL",
        clean: "Clean content",
        snapshot: "Save snapshot",
        extract: "Extract content",
        ocr: "OCR pages",
        vision: "Vision review",
        finalize: "Finalize",
      },
      progress: "Progress",
      download: "Download",
      delete: "Delete",
      confirmDelete: "Delete this material and its extracted pages?",
      retry: "Retry",
      refetch: "Re-fetch URL",
      viewPages: "View extracted text",
      hidePages: "Hide extracted text",
      pagesTitle: "Extracted pages",
      pageLabel: "Page {page}",
      lowConfidence: "Low confidence",
      lowConfidenceCount: "{count} low-confidence page(s)",
      visionReviewTitle: "Vision review needed",
      visionReviewHint: "Some pages have low OCR confidence or may contain handwriting or equations. Confirm before the vision model transcribes them.",
      visionEstimate: "Estimated cost: {credits} credits (${usd}, ৳{bdt}) for {pages} page(s) using {model}.",
      visionCandidate: "Page {page} · confidence {confidence}% · {reasons}",
      visionApprove: "Approve vision review",
      visionDecline: "Use OCR text as-is",
      visionApproving: "Approving…",
      visionDeclining: "Continuing…",
      visionCompleted: "Vision review completed",
      visionDeclined: "Vision review declined",
      visionPending: "Waiting for your confirmation",
      method: "Method",
      confidence: "Confidence",
      noText: "No text extracted for this page.",
      sourceUpload: "Upload",
      sourceUrl: "URL",
      scopes: {
        personal: "Personal",
        course: "Course",
        conversation: "Conversation",
      },
      visibilities: {
        private: "Private",
        course: "Course",
        public: "Public",
      },
      show: "Show",
      hide: "Hide",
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
      nextBody: "বিলিং, ফোল্ডার, নোট, সংগ্রহ ও অতিথি চ্যাট চালু হয়েছে। ম্যাটেরিয়াল ও আপলোড অষ্টম দিনে যোগ হবে।",
      checks: "সাবসিস্টেম যাচাই",
      guestCta: "অতিথি চ্যাট চেষ্টা করুন",
      guestHint: "অ্যাকাউন্ট ছাড়াই কয়েকটি প্রশ্ন করতে পারেন।",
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
      materialsHint: "PDF, ছবি আপলোড করুন বা ওয়েব পেজ যোগ করুন। নিষ্কাশিত টেক্সট ও প্রতিটি পৃষ্ঠার আস্থা এখানে দেখা যাবে।",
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
      searchPlaceholder: "কথোপকথন খুঁজুন…",
      allFolders: "সব ফোল্ডার",
      unfiled: "ফোল্ডারবিহীন",
      newFolder: "নতুন ফোল্ডার",
      folderNamePlaceholder: "ফোল্ডারের নাম",
      deleteFolderConfirm: "এই ফোল্ডার মুছবেন? এর কথোপকথন ফোল্ডারবিহীন থাকবে।",
      folder: "ফোল্ডার",
      noFolder: "ফোল্ডার নেই",
      explanationStyle: "ব্যাখ্যার ধরন",
      explanationStyles: {
        default: "ডিফল্ট",
        simple: "সহজ",
        detailed: "বিস্তারিত",
        faculty: "শিক্ষকের ধাঁচ",
        derivation: "ডেরিভেশন",
        exam: "পরীক্ষামুখী",
        revision_notes: "রিভিশন নোট",
        analogies: "উদাহরণ ও উপমা",
      },
      copy: "কপি",
      copied: "কপি হয়েছে",
      copyError: "ক্লিপবোর্ডে কপি করা যায়নি।",
      bookmark: "বুকমার্ক",
      bookmarked: "বুকমার্ক করা",
      helpful: "সহায়ক",
      notHelpful: "সহায়ক নয়",
      saveNote: "নোট সংরক্ষণ",
      addToCollection: "সংগ্রহে যোগ করুন",
      report: "রিপোর্ট",
      reportReasonPlaceholder: "কেন এই উত্তর রিপোর্ট করছেন?",
      submitReport: "রিপোর্ট পাঠান",
      reported: "রিপোর্ট করা হয়েছে",
      noteTitlePlaceholder: "নোটের শিরোনাম (ঐচ্ছিক)",
      noteContentPlaceholder: "নোটের বিষয়বস্তু",
      chooseCollection: "সংগ্রহ (ঐচ্ছিক)",
      newCollectionName: "নতুন সংগ্রহের নাম",
      createCollection: "সংগ্রহ তৈরি",
      save: "সংরক্ষণ",
      saving: "সংরক্ষণ হচ্ছে…",
      noteSaved: "নোট সংরক্ষিত",
      collected: "সংগ্রহে যোগ হয়েছে",
      library: "নোট ও সংগ্রহ",
      cancel: "বাতিল",
    },
    wallet: {
      title: "ওয়ালেট",
      subtitle: "ক্রেডিট, ব্যবহার ও বিলিং প্ল্যান এক জায়গায়।",
      available: "উপলব্ধ",
      total: "মোট উপলব্ধ",
      freeCredits: "ফ্রি ক্রেডিট",
      paidCredits: "পেইড ক্রেডিট",
      reservedFree: "সংরক্ষিত ফ্রি",
      reservedPaid: "সংরক্ষিত পেইড",
      plan: "প্ল্যান",
      renews: "বর্তমান সময় শেষ",
      monthlyCredits: "মাসিক ক্রেডিট",
      maxPower: "সর্বোচ্চ AI শক্তি",
      price: "মূল্য",
      plans: "প্ল্যানসমূহ",
      currentPlan: "বর্তমান প্ল্যান",
      retry: "আবার চেষ্টা",
      switchPlan: "এই প্ল্যানে যান",
      switching: "বদলানো হচ্ছে…",
      switchConfirm: "এই প্ল্যানে বদলাবেন?",
      pricing: "মূল্য সেটিংস",
      usdRate: "USD থেকে BDT হার",
      serviceFee: "সেবা ফি",
      embeddingModel: "এমবেডিং মডেল",
      usage: "ব্যবহারের ইতিহাস",
      transactions: "ক্রেডিট লেজার",
      noUsage: "এখনও ব্যবহারের রেকর্ড নেই। চ্যাট শুরু করলে এখানে দেখা যাবে।",
      noTransactions: "এখনও কোনো ক্রেডিট লেনদেন নেই।",
      date: "তারিখ",
      task: "কাজ",
      model: "মডেল",
      tokens: "টোকেন",
      credits: "ক্রেডিট",
      cost: "খরচ (USD)",
      status: "অবস্থা",
      kind: "ধরন",
      pool: "পুল",
      amount: "পরিমাণ",
      balances: "পরবর্তী ব্যালেন্স",
      description: "বিবরণ",
      loading: "ওয়ালেট লোড হচ্ছে…",
      loadError: "ওয়ালেট ডেটা লোড করা যায়নি।",
      updated: "হালনাগাদ",
    },
    guest: {
      title: "অতিথি চ্যাট",
      subtitle: "অ্যাকাউন্ট না বানিয়েই কয়েকটি প্রশ্ন করুন।",
      emptyTitle: "প্রথম প্রশ্ন করুন",
      emptyHint: "ব্যাখ্যার ধরন বেছে প্রশ্ন পাঠান। অতিথিদের জন্য দিনে অল্প কয়েকটি সুযোগ থাকে।",
      placeholder: "একটি প্রশ্ন করুন…",
      send: "পাঠান",
      sending: "ভাবছে…",
      remaining: "আজ আর {remaining}/{limit}টি অতিথি প্রশ্ন বাকি",
      limitReached: "অতিথি সুযোগ শেষ। চ্যাট চালিয়ে যেতে ফ্রি অ্যাকাউন্ট খুলুন।",
      unavailable: "AI শিক্ষক সাময়িকভাবে অনুপলব্ধ। আবার চেষ্টা করুন।",
      signUpCta: "ফ্রি অ্যাকাউন্ট খুলুন",
      signInCta: "সাইন ইন",
      style: "ব্যাখ্যার ধরন",
      replyBy: "অতিথি উত্তর",
      errorFallback: "অনুরোধ ব্যর্থ হয়েছে",
    },
    library: {
      title: "নোট ও সংগ্রহ",
      subtitle: "রিভিশনের জন্য সংরক্ষিত ও সাজানো উত্তর।",
      collections: "সংগ্রহ",
      notes: "নোট",
      newCollection: "নতুন সংগ্রহ",
      collectionName: "সংগ্রহের নাম",
      description: "বিবরণ (ঐচ্ছিক)",
      create: "তৈরি করুন",
      creating: "তৈরি হচ্ছে…",
      emptyCollections: "এখনও সংগ্রহ নেই। নতুন সংগ্রহ তৈরি করুন বা চ্যাট থেকে উত্তর যোগ করুন।",
      emptyNotes: "এখনও নোট নেই। রিভিশন নোট বানাতে চ্যাট থেকে উত্তর সংরক্ষণ করুন।",
      items: "আইটেম",
      itemsLabel: "{count}টি আইটেম",
      deleteCollectionConfirm: "এই সংগ্রহ মুছবেন? সংরক্ষিত নোট থাকবে কিন্তু সংগ্রহ থেকে সরে যাবে।",
      deleteNoteConfirm: "এই নোট মুছবেন?",
      edit: "সম্পাদনা",
      save: "সংরক্ষণ",
      cancel: "বাতিল",
      delete: "মুছুন",
      loading: "লাইব্রেরি লোড হচ্ছে…",
      noCollection: "কোনো সংগ্রহ নেই",
      noteTitle: "শিরোনাম",
      noteContent: "নোট",
      backToChat: "চ্যাটে ফিরুন",
      saved: "সংরক্ষিত হয়েছে।",
      errorFallback: "অনুরোধ ব্যর্থ হয়েছে",
    },
    documents: {
      title: "ম্যাটেরিয়াল",
      subtitle: "ফাইল আপলোড করুন বা ওয়েব পেজ যোগ করুন। প্রতিটি ধাপ দেখুন এবং কম আস্থার পেজ পর্যালোচনা করুন।",
      fileTab: "ফাইল আপলোড",
      urlTab: "URL থেকে",
      chooseFile: "ফাইল বাছাই করুন",
      noFile: "কোনো ফাইল নির্বাচিত হয়নি",
      titlePlaceholder: "শিরোনাম (ঐচ্ছিক)",
      contentHint: "কনটেন্টের ধরন",
      contentHints: {
        auto: "স্বয়ংক্রিয়",
        handwriting: "হাতের লেখা",
        equation: "সমীকরণ / গণিত",
      },
      upload: "আপলোড",
      uploading: "আপলোড হচ্ছে…",
      urlPlaceholder: "https://example.com/lecture-notes",
      addUrl: "URL যোগ করুন",
      addingUrl: "যোগ হচ্ছে…",
      loading: "ম্যাটেরিয়াল লোড হচ্ছে…",
      noDocuments: "এখনও কোনো ম্যাটেরিয়াল নেই। শুরু করতে PDF, ছবি আপলোড করুন বা URL যোগ করুন।",
      errorFallback: "অনুরোধ ব্যর্থ হয়েছে",
      statuses: {
        pending: "অপেক্ষমাণ",
        processing: "প্রক্রিয়াধীন",
        needs_confirmation: "নিশ্চিতকরণ প্রয়োজন",
        ready: "প্রস্তুত",
        failed: "ব্যর্থ",
      },
      jobStatuses: {
        pending: "সারিতে",
        running: "প্রক্রিয়াধীন",
        awaiting_confirmation: "ভিশন নিশ্চিতকরণের অপেক্ষায়",
        completed: "সম্পন্ন",
        failed: "ব্যর্থ",
      },
      stepStatuses: {
        pending: "অপেক্ষমাণ",
        running: "চলছে",
        waiting: "অপেক্ষায়",
        completed: "সম্পন্ন",
        skipped: "বাদ পড়েছে",
        failed: "ব্যর্থ",
      },
      steps: {
        validate: "ফাইল যাচাই",
        store: "নিরাপদে সংরক্ষণ",
        fetch: "URL আনা",
        clean: "কনটেন্ট পরিষ্কার",
        snapshot: "স্ন্যাপশট সংরক্ষণ",
        extract: "কনটেন্ট নিষ্কাশন",
        ocr: "পেজ OCR",
        vision: "ভিশন পর্যালোচনা",
        finalize: "চূড়ান্তকরণ",
      },
      progress: "অগ্রগতি",
      download: "ডাউনলোড",
      delete: "মুছুন",
      confirmDelete: "এই ম্যাটেরিয়াল ও এর নিষ্কাশিত পেজ মুছে ফেলবেন?",
      retry: "আবার চেষ্টা",
      refetch: "URL আবার আনুন",
      viewPages: "নিষ্কাশিত টেক্সট দেখুন",
      hidePages: "নিষ্কাশিত টেক্সট লুকান",
      pagesTitle: "নিষ্কাশিত পেজ",
      pageLabel: "পৃষ্ঠা {page}",
      lowConfidence: "কম আস্থা",
      lowConfidenceCount: "{count}টি কম-আস্থার পৃষ্ঠা",
      visionReviewTitle: "ভিশন পর্যালোচনা প্রয়োজন",
      visionReviewHint: "কিছু পৃষ্ঠায় OCR আস্থা কম বা হাতের লেখা/সমীকরণ থাকতে পারে। ভিশন মডেল দিয়ে ট্রান্সক্রাইব করার আগে নিশ্চিত করুন।",
      visionEstimate: "আনুমানিক খরচ: {pages} পৃষ্ঠার জন্য {model} দিয়ে {credits} ক্রেডিট (${usd}, ৳{bdt})।",
      visionCandidate: "পৃষ্ঠা {page} · আস্থা {confidence}% · {reasons}",
      visionApprove: "ভিশন পর্যালোচনা অনুমোদন",
      visionDecline: "OCR টেক্সট রেখে দিন",
      visionApproving: "অনুমোদন হচ্ছে…",
      visionDeclining: "চলছে…",
      visionCompleted: "ভিশন পর্যালোচনা সম্পন্ন",
      visionDeclined: "ভিশন পর্যালোচনা প্রত্যাখ্যাত",
      visionPending: "আপনার নিশ্চিতকরণের অপেক্ষায়",
      method: "পদ্ধতি",
      confidence: "আস্থা",
      noText: "এই পৃষ্ঠা থেকে কোনো টেক্সট পাওয়া যায়নি।",
      sourceUpload: "আপলোড",
      sourceUrl: "URL",
      scopes: {
        personal: "ব্যক্তিগত",
        course: "কোর্স",
        conversation: "কথোপকথন",
      },
      visibilities: {
        private: "ব্যক্তিগত",
        course: "কোর্স",
        public: "সবার জন্য",
      },
      show: "দেখুন",
      hide: "লুকান",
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
