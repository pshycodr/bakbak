import type { DemoScriptId, LocalizedAppCopy } from "@/types";

const DEFAULT_COPY: LocalizedAppCopy = {
  chat: {
    workspace: "Studio",
    channel: "design-review",
    firstAuthor: "Priya · 10:42 AM",
    firstMessage: "Are we still on for tomorrow morning's review?",
    secondAuthor: "Arjun · 10:44 AM",
    secondMessage: "Works for me if we keep it short.",
    placeholder: "Message #design-review",
  },
  editor: {
    title: "Autumn campaign brief",
    badge: "Draft",
    lead: "Key talking points for Friday's editorial kickoff.",
    placeholder: "Start speaking to add a paragraph...",
    footer: "Share the updated schedule with the regional leads before noon.",
  },
  email: {
    to: "priya@studio.in",
    subject: "Tomorrow's design review",
    placeholder: "Write your reply...",
  },
  notes: {
    title: "Thursday, Dec 17",
    badge: "Personal",
    lead: "Afternoon walk and quick thoughts for the week.",
    placeholder: "Capture a thought in your own voice...",
  },
};

const HINDI_COPY: LocalizedAppCopy = {
  chat: {
    workspace: "टीम",
    channel: "design-review",
    firstAuthor: "प्रिया · 10:42 AM",
    firstMessage: "क्या हम कल सुबह की review के लिए ready हैं?",
    secondAuthor: "अर्जुन · 10:44 AM",
    secondMessage: "हाँ, बस टाइम थोड़ा confirm कर लेते हैं।",
    placeholder: "Message #design-review",
  },
  editor: {
    title: "साप्ताहिक रिपोर्ट",
    badge: "ड्राफ्ट",
    lead: "शुक्रवार की मीटिंग के मुख्य बिंदु और अगले कदम।",
    placeholder: "बोलकर नया पैराग्राफ जोड़ें...",
    footer: "दोपहर से पहले पूरी टीम के साथ अपडेट शेयर करें।",
  },
  email: {
    to: "priya@studio.in",
    subject: "आज की release notes और review",
    placeholder: "अपना जवाब लिखें...",
  },
  notes: {
    title: "गुरुवार, 17 दिसंबर",
    badge: "निजी",
    lead: "शाम की वॉक और इस हफ्ते के ज़रूरी काम।",
    placeholder: "अपने विचार बोलकर लिखें...",
  },
};

const BENGALI_COPY: LocalizedAppCopy = {
  chat: {
    workspace: "স্টুডিও",
    channel: "product-launch",
    firstAuthor: "প্রিয়া · 10:42 AM",
    firstMessage: "আজকের build টা কি test করা হয়েছে?",
    secondAuthor: "অর্জুন · 10:44 AM",
    secondMessage: "হ্যাঁ, সব ঠিক থাকলে দুপুরে পাঠিয়ে দেব।",
    placeholder: "Message #product-launch",
  },
  editor: {
    title: "প্রজেক্ট নোটস",
    badge: "খসড়া",
    lead: "শুক্রবারের লঞ্চের আগে শেষ মুহূর্তের প্রস্তুতি।",
    placeholder: "কথা বলে নতুন লাইন যোগ করুন...",
    footer: "দুপুরের আগে সবার সাথে আপডেটটা শেয়ার করে নিও।",
  },
  email: {
    to: "priya@studio.in",
    subject: "আজকের আপডেট ও রিভিউ",
    placeholder: "আপনার উত্তর লিখুন...",
  },
  notes: {
    title: "বৃহস্পতিবার, ১৭ ডিসেম্বর",
    badge: "ডায়েরি",
    lead: "সকালের চা আর আজকের কাজের তালিকা।",
    placeholder: "মনের কথা বলে ফেলুন...",
  },
};

const MIXED_COPY: LocalizedAppCopy = {
  chat: {
    workspace: "Studio",
    channel: "design-review",
    firstAuthor: "Priya · 10:42 AM",
    firstMessage: "कल की design review किस time पर रखें?",
    secondAuthor: "Arjun · 10:44 AM",
    secondMessage: "Morning में रख लो, afternoon थोड़ा packed है।",
    placeholder: "Message #design-review",
  },
  editor: {
    title: "Launch checklist",
    badge: "Draft",
    lead: "Friday release से पहले ये तीन items final करने हैं।",
    placeholder: "Speak naturally in Hindi + English...",
    footer: "सब कुछ ready होते ही team channel पर ping कर देना।",
  },
  email: {
    to: "priya@studio.in",
    subject: "Design review timing update",
    placeholder: "Type or speak your reply...",
  },
  notes: {
    title: "Thursday, Dec 17",
    badge: "Notes",
    lead: "कल के demo के लिए quick points और reminders।",
    placeholder: "Speak your note...",
  },
};

export function getLocalizedAppCopy(sampleId: DemoScriptId): LocalizedAppCopy {
  if (sampleId === "hindi") {
    return HINDI_COPY;
  }
  if (sampleId === "bengali") {
    return BENGALI_COPY;
  }
  if (sampleId === "mixed") {
    return MIXED_COPY;
  }
  return DEFAULT_COPY;
}
