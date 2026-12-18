import { FileText, Mail, MessageCircle, NotebookPen } from "lucide-react";

import type { ContextApp } from "@/types";

const CHAT_APP: ContextApp = {
  id: "chat",
  label: "Chat",
  sampleId: "mixed",
  windowTitle: "Team chat",
  icon: MessageCircle,
  hint: "Mixed Hindi and English, typed together in one natural sentence.",
};

const EDITOR_APP: ContextApp = {
  id: "editor",
  label: "Editor",
  sampleId: "english",
  windowTitle: "Project brief",
  icon: FileText,
  hint: "Spoken English, automatically punctuated and formatted before it pastes.",
};

const EMAIL_APP: ContextApp = {
  id: "email",
  label: "Email",
  sampleId: "hindi",
  windowTitle: "New message",
  icon: Mail,
  hint: "A formal Hindi reply, typed offline straight into your draft.",
};

const NOTES_APP: ContextApp = {
  id: "notes",
  label: "Notes",
  sampleId: "bengali",
  windowTitle: "Daily journal",
  icon: NotebookPen,
  hint: "A quick journal entry in your own voice, saved offline.",
};

export const CONTEXT_APPS: ContextApp[] = [CHAT_APP, EDITOR_APP, EMAIL_APP, NOTES_APP];

export function getContextApp(id: ContextApp["id"]): ContextApp {
  if (id === "editor") {
    return EDITOR_APP;
  }
  if (id === "email") {
    return EMAIL_APP;
  }
  if (id === "notes") {
    return NOTES_APP;
  }
  return CHAT_APP;
}

export function getNextContextAppId(id: ContextApp["id"]): ContextApp["id"] {
  if (id === "chat") {
    return "editor";
  }
  if (id === "editor") {
    return "email";
  }
  if (id === "email") {
    return "notes";
  }
  return "chat";
}
