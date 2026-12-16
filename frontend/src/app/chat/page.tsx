"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowLeft,
  Building2,
  Calculator,
  Copy,
  Download,
  Menu,
  MessageSquarePlus,
  Paperclip,
  Send,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  apiFetch,
  attachQuotationInChat,
  createConversation,
  deleteConversation,
  fetchConversationDetail,
  fetchConversations,
  fetchProjects,
} from "@/lib/api";
import type { Project } from "@/types/auth";
import type { ChatMessageItem, ConversationItem } from "@/types/chat";

const SUGGESTED_PROMPTS = [
  "Estimate the cost of building this project in Bengaluru with an agency team.",
  "Break down the WBS scope and tasks for my project.",
  "Show relevant IT and AI companies from the database.",
  "Analyze my uploaded vendor quotation for missing deliverables or overpricing.",
];

export default function ChatbotWorkspacePage() {
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<string>("");
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [llmConsent, setLlmConsent] = useState(false);
  const [input, setInput] = useState("");
  const [streamingText, setStreamingText] = useState("");
  const [sending, setSending] = useState(false);
  const [attaching, setAttaching] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loadingWorkspace, setLoadingWorkspace] = useState(true);
  const [lastFailedText, setLastFailedText] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement | null>(null);

  async function refreshList(selectId?: string) {
    const list = await fetchConversations();
    setConversations(list);
    if (selectId) {
      setActiveId(selectId);
      const detail = await fetchConversationDetail(selectId);
      setMessages(detail.messages);
      setSelectedProjectId(detail.project_id || "");
      setActiveProjectId(detail.project_id);
      setLlmConsent(detail.llm_consent_given);
    }
  }

  useEffect(() => {
    async function loadWorkspace() {
      try {
        const [convs, projs] = await Promise.all([fetchConversations(), fetchProjects()]);
        setConversations(convs);
        setProjects(projs);
        const requestedId = typeof window !== "undefined"
          ? new URLSearchParams(window.location.search).get("conversationId")
          : null;
        const selectedConversation = convs.find((conversation) => conversation.id === requestedId) || convs[0];
        if (selectedConversation) {
          setActiveId(selectedConversation.id);
          const detail = await fetchConversationDetail(selectedConversation.id);
          setMessages(detail.messages);
          setSelectedProjectId(detail.project_id || "");
          setActiveProjectId(detail.project_id);
          setLlmConsent(detail.llm_consent_given);
        } else if (projs.length > 0) {
          setSelectedProjectId(projs[0].id);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to load chat");
      } finally {
        setLoadingWorkspace(false);
      }
    }
    void loadWorkspace();
  }, []);

  async function handleNewChat() {
    setError(null);
    try {
      const created = await createConversation({
        project_id: selectedProjectId || null,
        llm_consent_given: llmConsent,
      });
      await refreshList(created.id);
      setSidebarOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create conversation");
    }
  }

  async function handleSelectConversation(id: string) {
    setError(null);
    try {
      const detail = await fetchConversationDetail(id);
      setActiveId(id);
      setMessages(detail.messages);
      setSelectedProjectId(detail.project_id || "");
      setActiveProjectId(detail.project_id);
      setLlmConsent(detail.llm_consent_given);
      setSidebarOpen(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not open conversation");
    }
  }

  async function handleSend(textOverride?: string) {
    const msgText = (textOverride ?? input).trim();
    if (!msgText || sending) return;
    setError(null);
    setLastFailedText(null);
    setSending(true);
    setStreamingText("");
    let streamCompleted = false;

    try {
      let convId = activeId;
      if (!convId) {
        const created = await createConversation({
          project_id: selectedProjectId || null,
          llm_consent_given: llmConsent,
        });
        convId = created.id;
        setActiveId(convId);
        setActiveProjectId(created.project_id);
      }

      const optimisticUser: ChatMessageItem = {
        id: `temp-${Date.now()}`,
        conversation_id: convId,
        role: "user",
        content: msgText,
        intent: null,
        tool_calls: [],
        sources: [],
        cards: {},
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, optimisticUser]);
      if (!textOverride) setInput("");

      const res = await apiFetch(`/api/v1/conversations/${convId}/messages?stream=true`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ content: msgText, llm_consent_given: llmConsent }),
      });

      if (!res.ok || !res.body) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body?.detail || `Chat error (${res.status})`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let receivedDone = false;
      const processEvent = async (eventText: string) => {
        const lines = eventText.split(/\r?\n/);
        const evType = lines.find((line) => line.startsWith("event:"))?.slice(6).trim();
        const dataLine = lines.filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trim()).join("\n");
        if (!dataLine) return;
        const parsed = JSON.parse(dataLine);
        if (evType === "token") {
          setStreamingText((previous) => previous + String(parsed.text || ""));
        } else if (evType === "meta") {
          if (parsed.conversation_title) {
            setConversations((previous) => previous.map((conversation) => conversation.id === convId
              ? { ...conversation, title: parsed.conversation_title }
              : conversation));
          }
        } else if (evType === "error") {
          throw new Error(typeof parsed.detail === "string" ? parsed.detail : "The assistant could not complete this response.");
        } else if (evType === "done") {
          streamCompleted = true;
          receivedDone = true;
          await refreshList(convId || undefined);
          setStreamingText("");
        }
      };
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split(/\r?\n\r?\n/);
        buffer = events.pop() || "";
        for (const ev of events) {
          await processEvent(ev);
        }
      }
      if (buffer.trim()) await processEvent(buffer);
      if (!receivedDone) throw new Error("The response stream ended before completion. Retry to get a complete answer.");
    } catch (err) {
      setError(streamCompleted
        ? "The answer completed, but the conversation history could not be refreshed. Your response is shown below."
        : err instanceof Error ? err.message : "Failed to send message");
      if (!streamCompleted) setLastFailedText(msgText);
    } finally {
      if (!streamCompleted) setStreamingText("");
      setSending(false);
    }
  }

  async function handleAttachFile(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file || !activeId) return;
    setError(null);
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!ext || !["pdf", "docx", "xlsx", "csv", "png", "jpg", "jpeg"].includes(ext)) {
      setError("Choose a PDF, DOCX, XLSX, CSV, PNG, JPG, or JPEG quotation.");
      e.target.value = "";
      return;
    }
    if (file.size > 10 * 1024 * 1024) {
      setError("Quotation attachments must be 10 MB or smaller.");
      e.target.value = "";
      return;
    }
    setAttaching(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("use_llm", String(llmConsent));
      fd.append("llm_consent", String(llmConsent));
      await attachQuotationInChat(activeId, fd);
      await refreshList(activeId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "File attachment failed");
    } finally {
      setAttaching(false);
      e.target.value = "";
    }
  }

  function handleExportTranscript() {
    const md = messages
      .map((message) => {
        const citations = message.sources.length
          ? `\n\n**Sources**\n${message.sources.map((source) => `- ${source.label}${source.verification_status ? ` (${source.verification_status})` : ""}${source.is_demo ? " [DEMO]" : ""}${source.source_url ? ` — ${source.source_url}` : ""}`).join("\n")}`
          : "";
        const cards = Object.keys(message.cards || {}).length
          ? `\n\n**Structured cards**\n\`\`\`json\n${JSON.stringify(message.cards, null, 2)}\n\`\`\``
          : "";
        return `### ${message.role.toUpperCase()}\n\n${message.content}${citations}${cards}\n`;
      })
      .join("\n---\n\n");
    const blob = new Blob([md], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `costintel-consultation-${activeId || "export"}.md`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <div className="flex h-screen bg-slate-50 text-slate-900">
      {/* Sidebar */}
      <aside
        className={`${
          sidebarOpen ? "fixed inset-y-0 left-0 z-40 flex" : "hidden"
        } w-72 flex-col border-r border-slate-200 bg-white md:flex`}
      >
        <div className="flex items-center justify-between border-b px-4 py-3">
          <Button variant="ghost" size="sm" asChild>
            <Link href="/dashboard">
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </Button>
          <Button size="sm" onClick={handleNewChat}>
            <MessageSquarePlus className="h-4 w-4" />
            New Chat
          </Button>
        </div>

        <div className="flex-1 space-y-1 overflow-y-auto p-3">
          {!loadingWorkspace && conversations.length === 0 && (
            <div className="rounded-md border border-dashed p-4 text-center text-xs text-muted-foreground">
              No conversations yet. Create a new chat to start.
            </div>
          )}
          {loadingWorkspace && <p className="px-3 py-2 text-xs text-muted-foreground">Loading conversation history...</p>}
          {conversations.map((c) => (
            <div
              key={c.id}
              className={`flex items-center justify-between rounded-md px-3 py-2 text-sm ${
                c.id === activeId ? "bg-slate-900 text-white" : "hover:bg-slate-100"
              }`}
            >
              <button
                type="button"
                disabled={sending}
                className="flex-1 truncate text-left"
                onClick={() => handleSelectConversation(c.id)}
              >
                {c.title}
              </button>
              <button
                type="button"
                aria-label="Delete conversation"
                disabled={sending}
                className="ml-2 opacity-70 hover:opacity-100 disabled:opacity-30"
                onClick={async () => {
                  setError(null);
                  try {
                    await deleteConversation(c.id);
                    if (activeId === c.id) {
                      setActiveId(null);
                      setActiveProjectId(null);
                      setMessages([]);
                    }
                    await refreshList();
                  } catch (err) {
                    setError(err instanceof Error ? err.message : "Could not delete conversation");
                  }
                }}
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>

        {/* Project Context Panel */}
        <div className="space-y-3 border-t bg-slate-50 p-4 text-xs">
          <div className="font-semibold uppercase tracking-wide text-slate-500">
            Project Context
          </div>
          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            className="flex h-9 w-full rounded-md border border-input bg-white px-2.5 text-xs"
          >
            <option value="">No project linked</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))}
          </select>
          {activeId && <p className="text-[11px] text-slate-500">Current chat remains linked to {activeProjectId ? "its saved project" : "no project"}. This selection is used for the next new chat.</p>}

          <label className="flex items-start gap-2 text-slate-600">
            <input
              type="checkbox"
              checked={llmConsent}
              onChange={(e) => setLlmConsent(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              Consent to free-tier Gemini phrasing (off = local deterministic rules only)
            </span>
          </label>
        </div>
      </aside>

      {/* Main Chat Interface */}
      <div className="flex flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3">
          <div className="flex items-center gap-3">
            <Button
              variant="ghost"
              size="sm"
              className="md:hidden"
              onClick={() => setSidebarOpen(!sidebarOpen)}
            >
              <Menu className="h-4 w-4" />
            </Button>
            <div>
              <h1 className="text-sm font-semibold text-slate-900">AI Project Cost Consultant</h1>
              <p className="text-xs text-slate-500">
                LangGraph orchestrator · All numbers grounded in deterministic tools &amp; DB records
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={messages.length === 0}
              onClick={() =>
                navigator.clipboard?.writeText(messages.map((m) => m.content).join("\n\n"))
              }
            >
              <Copy className="h-3.5 w-3.5" />
              Copy
            </Button>
            <Button variant="outline" size="sm" onClick={handleExportTranscript} disabled={messages.length === 0}>
              <Download className="h-3.5 w-3.5" />
              Export
            </Button>
          </div>
        </header>

        <div className="flex items-center gap-2 border-b border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">
          <ShieldAlert className="h-3.5 w-3.5 shrink-0" />
          <span>
            Confidentiality notice: Avoid pasting credentials. Free-tier LLM phrasing is only used
            when consent is enabled in the Project Context panel.
          </span>
        </div>

        {error && (
          <div className="mx-4 mt-3">
            <div className="rounded-md border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700" role="alert">
              <p>{error}</p>
              {lastFailedText && (
                <Button type="button" size="sm" variant="outline" className="mt-2" onClick={() => void handleSend(lastFailedText)} disabled={sending}>
                  Retry message
                </Button>
              )}
            </div>
          </div>
        )}

        <main className="flex-1 space-y-4 overflow-y-auto p-4 md:p-6">
          {messages.length === 0 && !streamingText && (
            <div className="mx-auto max-w-2xl space-y-4 py-10 text-center">
              <h2 className="text-lg font-semibold text-slate-900">
                Independent IT Cost &amp; Vendor Consultation
              </h2>
              <p className="text-sm text-slate-600">
                Ask about project scope, deterministic cost estimates, company benchmarks, or vendor
                quotations.
              </p>
              {!activeId && <p className="text-xs text-muted-foreground">Your first message creates a conversation linked to the selected project, if any.</p>}
              <div className="grid gap-2 text-left sm:grid-cols-2">
                {SUGGESTED_PROMPTS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => handleSend(q)}
                    className="rounded-md border bg-white p-3 text-xs text-slate-700 hover:border-slate-400"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => (
            <div
              key={m.id}
              className={`mx-auto max-w-3xl rounded-lg border p-4 text-sm ${
                m.role === "user"
                  ? "border-slate-800 bg-slate-900 text-white"
                  : "border-slate-200 bg-white text-slate-900"
              }`}
            >
              <div className="mb-1.5 flex items-center justify-between text-xs opacity-70">
                <span className="font-semibold uppercase">{m.role}</span>
                {m.intent && <span className="font-mono">node: {m.intent}</span>}
              </div>
              <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>

              {m.cards?.estimate_card && (
                <Card className="mt-3 border-slate-200 bg-slate-50">
                  <CardHeader className="py-3">
                    <CardTitle className="flex items-center gap-2 text-xs uppercase text-slate-700">
                      <Calculator className="h-3.5 w-3.5" />
                      Deterministic Cost Estimate Card
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="grid grid-cols-3 gap-2 pb-3 text-xs">
                    <div>
                      Min: <strong>{String(m.cards.estimate_card.currency)} {Number(m.cards.estimate_card.minimum_cost || 0).toLocaleString()}</strong>
                    </div>
                    <div>
                      Expected: <strong>{String(m.cards.estimate_card.currency)} {Number(m.cards.estimate_card.expected_cost || 0).toLocaleString()}</strong>
                    </div>
                    <div>
                      Premium: <strong>{String(m.cards.estimate_card.currency)} {Number(m.cards.estimate_card.premium_cost || 0).toLocaleString()}</strong>
                    </div>
                  </CardContent>
                </Card>
              )}

              {m.cards?.company_cards && m.cards.company_cards.length > 0 && (
                <div className="mt-3 grid gap-2 sm:grid-cols-3">
                  {m.cards.company_cards.map((cc, i) => (
                    <div key={i} className="rounded border bg-slate-50 p-2.5 text-xs">
                      <div className="flex items-center gap-1 font-semibold">
                        <Building2 className="h-3.5 w-3.5" />
                        {String(cc.raw_name || cc.name)}
                      </div>
                      <div className="mt-1 text-slate-600">
                        Score: {String(cc.overall_score)}/100 · {String(cc.verification_status)}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {m.cards?.quotation_card && (
                <Card className="mt-3 border-slate-200 bg-slate-50">
                  <CardHeader className="py-3">
                    <CardTitle className="text-xs uppercase text-slate-700">Quotation analysis</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-2 pb-3 text-xs">
                    {m.cards.quotation_card.available === false ? (
                      <p className="text-slate-600">{String(m.cards.quotation_card.message || "Quotation analysis is unavailable.")}</p>
                    ) : (
                      <>
                        <p className="font-medium">
                          {String(m.cards.quotation_card.vendor_name_untrusted || "Vendor")}
                          {m.cards.quotation_card.quoted_amount != null
                            ? ` · ${String(m.cards.quotation_card.currency || "")} ${String(m.cards.quotation_card.quoted_amount)}`
                            : ""}
                        </p>
                        <p className="text-slate-600">
                          Status: {String(m.cards.quotation_card.status || "Not available")} · Findings: {Array.isArray(m.cards.quotation_card.findings) ? m.cards.quotation_card.findings.length : 0}
                        </p>
                        {activeProjectId && m.cards.quotation_card.quotation_id && (
                          <Link className="inline-block underline" href={`/projects/${activeProjectId}/quotations/${String(m.cards.quotation_card.quotation_id)}`}>
                            Open quotation review
                          </Link>
                        )}
                      </>
                    )}
                  </CardContent>
                </Card>
              )}

              {m.sources && m.sources.length > 0 && (
                <div className="mt-3 space-y-1 border-t pt-2 text-xs text-slate-500">
                  <div className="font-semibold text-slate-600">Source Citations:</div>
                  <div className="flex flex-wrap gap-2">
                    {m.sources.map((s, idx) => (
                      <span
                        key={idx}
                        className="inline-flex items-center gap-1.5 rounded border bg-slate-50 px-2 py-0.5 text-slate-700"
                      >
                        <span>{s.label}</span>
                        {s.is_demo && (
                          <span className="rounded bg-amber-100 px-1 text-[10px] font-semibold text-amber-800">
                            DEMO
                          </span>
                        )}
                        {s.verification_status && (
                          <span className="text-[10px] uppercase text-slate-500">
                            [{s.verification_status}]
                          </span>
                        )}
                        {s.retrieved_at && (
                          <span className="text-[10px] text-slate-400">({s.retrieved_at})</span>
                        )}
                        {s.source_url && (
                          <a
                            href={s.source_url}
                            target="_blank"
                            rel="noreferrer"
                            className="underline"
                          >
                            source
                          </a>
                        )}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}

          {streamingText && (
            <div className="mx-auto max-w-3xl rounded-lg border border-slate-200 bg-white p-4 text-sm">
              <div className="mb-1 flex items-center gap-2 text-xs font-semibold uppercase text-slate-500">
                <span className={`h-2 w-2 rounded-full bg-blue-600 ${sending ? "animate-pulse" : ""}`} />{sending ? "Assistant is responding" : "Completed response"}
              </div>
              <div className="whitespace-pre-wrap">{streamingText}</div>
            </div>
          )}
          {sending && !streamingText && (
            <div className="mx-auto flex max-w-3xl items-center gap-2 rounded-lg border border-slate-200 bg-white p-4 text-sm text-slate-600" role="status">
              <span className="h-2 w-2 animate-pulse rounded-full bg-blue-600" />Preparing response and checking project sources...
            </div>
          )}
        </main>

        <footer className="border-t border-slate-200 bg-white p-4">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend();
            }}
            className="mx-auto flex max-w-3xl items-center gap-2"
          >
            <input
              ref={fileRef}
              type="file"
              className="hidden"
              accept=".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg"
              onChange={handleAttachFile}
            />
            <Button
              type="button"
              variant="outline"
              size="sm"
              disabled={!activeId || !activeProjectId || attaching || sending}
              title={activeProjectId ? "Attach vendor quotation to this project-linked conversation" : "Start a chat linked to a project before attaching"}
              onClick={() => fileRef.current?.click()}
            >
              <Paperclip className={`h-4 w-4 ${attaching ? "animate-pulse" : ""}`} />
            </Button>
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about project cost, scope, companies, or uploaded quotations..."
              disabled={sending}
            />
            <Button type="submit" disabled={sending || !input.trim()}>
              <Send className="h-4 w-4" />
              {sending ? "..." : "Send"}
            </Button>
          </form>
        </footer>
      </div>
    </div>
  );
}
