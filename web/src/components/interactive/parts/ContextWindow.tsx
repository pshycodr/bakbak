import { Hash, Send } from "lucide-react";
import type { ReactElement } from "react";

import { ScriptText } from "@/components/ui/ScriptText";
import { getLocalizedAppCopy } from "@/constants/appContexts";
import { DEMO_SAMPLES } from "@/constants/scripts";
import type { ContextWindowProps, DemoScriptId, DictationSample } from "@/types";

function getActiveSampleId(props: ContextWindowProps): DemoScriptId {
  return props.sampleId ?? props.app.sampleId;
}

function getActiveFont(props: ContextWindowProps): DictationSample["font"] {
  return props.font ?? DEMO_SAMPLES[getActiveSampleId(props)].font;
}

function renderChat(props: ContextWindowProps): ReactElement {
  const { finalText } = props;
  const sampleId = getActiveSampleId(props);
  const copy = getLocalizedAppCopy(sampleId).chat;
  const font = getActiveFont(props);
  const composerText = finalText;
  return (
    <div className="aw-body aw-body--chat">
      <div className="aw-chat-layout">
        <aside className="aw-chat-rail" aria-hidden="true">
          <div className="aw-chat-workspace">
            <ScriptText font={font}>{copy.workspace}</ScriptText>
          </div>
          <div className="aw-chat-channel aw-chat-channel--active">
            <Hash className="h-3 w-3" />
            {copy.channel}
          </div>
          <div className="aw-chat-channel">
            <Hash className="h-3 w-3" />
            editorial
          </div>
          <div className="aw-chat-channel">
            <Hash className="h-3 w-3" />
            general
          </div>
        </aside>
        <div className="aw-chat-main">
          <div className="aw-bubble aw-bubble--them">
            <span className="aw-bubble-name">{copy.firstAuthor}</span>
            <ScriptText font={font}>{copy.firstMessage}</ScriptText>
          </div>
          <div className="aw-bubble aw-bubble--them">
            <span className="aw-bubble-name">{copy.secondAuthor}</span>
            <ScriptText font={font}>{copy.secondMessage}</ScriptText>
          </div>
          <div className="aw-composer">
            <span className="aw-composer-text">
              {composerText.length > 0 ? (
                <>
                  <ScriptText font={font}>{composerText}</ScriptText>
                  <span className="text-caret text-caret--green" aria-hidden="true" />
                </>
              ) : (
                <span className="aw-placeholder">{copy.placeholder}</span>
              )}
            </span>
            <span className="aw-send" aria-hidden="true">
              <Send />
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

function renderDocument(options: {
  font: DictationSample["font"];
  title: string;
  badge: string;
  lead: string;
  placeholder: string;
  text: string;
  footer?: string;
}): ReactElement {
  return (
    <div className="aw-body aw-body--editor">
      <div className="aw-doc-header">
        <p className="aw-doc-title">
          <ScriptText font={options.font}>{options.title}</ScriptText>
        </p>
        <span className="aw-doc-pill">{options.badge}</span>
      </div>
      <p className="aw-doc-line aw-doc-line--faint">
        <ScriptText font={options.font}>{options.lead}</ScriptText>
      </p>
      <p className="aw-doc-line">
        {options.text.length > 0 ? (
          <>
            <ScriptText font={options.font}>{options.text}</ScriptText>
            <span className="text-caret text-caret--green" aria-hidden="true" />
          </>
        ) : (
          <>
            <span className="aw-placeholder">{options.placeholder}</span>
            <span className="text-caret text-caret--green" aria-hidden="true" />
          </>
        )}
      </p>
      {options.footer ? (
        <p className="aw-doc-line aw-doc-line--faint">
          <ScriptText font={options.font}>{options.footer}</ScriptText>
        </p>
      ) : null}
    </div>
  );
}

function renderEditor(props: ContextWindowProps): ReactElement {
  const sampleId = getActiveSampleId(props);
  const copy = getLocalizedAppCopy(sampleId).editor;
  return renderDocument({ ...copy, font: getActiveFont(props), text: props.finalText });
}

function renderEmail(props: ContextWindowProps): ReactElement {
  const { finalText } = props;
  const sampleId = getActiveSampleId(props);
  const copy = getLocalizedAppCopy(sampleId).email;
  const font = getActiveFont(props);
  const bodyText = finalText;
  return (
    <div className="aw-body aw-body--email">
      <div className="aw-mail-field">
        <span>To</span>
        <span className="aw-mail-chip">{copy.to}</span>
      </div>
      <div className="aw-mail-field">
        <span>Subject</span>
        <strong>
          <ScriptText font={font}>{copy.subject}</ScriptText>
        </strong>
      </div>
      <div className="aw-mail-content">
        {bodyText.length > 0 ? (
          <ScriptText font={font}>{bodyText}</ScriptText>
        ) : (
          <span className="aw-placeholder">{copy.placeholder}</span>
        )}
        <span className="text-caret text-caret--green" aria-hidden="true" />
      </div>
    </div>
  );
}

function renderNotes(props: ContextWindowProps): ReactElement {
  const sampleId = getActiveSampleId(props);
  const copy = getLocalizedAppCopy(sampleId).notes;
  return renderDocument({ ...copy, font: getActiveFont(props), text: props.finalText });
}

export function ContextWindow(props: ContextWindowProps): ReactElement {
  const { app } = props;
  return (
    <div className="aw-window" data-app={app.id}>
      <div className="aw-bar">
        <span className="aw-title">
          <app.icon className="aw-title-icon" aria-hidden="true" />
          {app.windowTitle}
        </span>
      </div>
      {app.id === "chat" ? renderChat(props) : null}
      {app.id === "editor" ? renderEditor(props) : null}
      {app.id === "email" ? renderEmail(props) : null}
      {app.id === "notes" ? renderNotes(props) : null}
      <span className="sr-only">
        {DEMO_SAMPLES[getActiveSampleId(props)].englishName} sample, simulated dictation.
      </span>
    </div>
  );
}
