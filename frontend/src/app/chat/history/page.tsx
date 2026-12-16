"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, MessageSquare, Plus, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { EmptyState, ErrorBanner, TableSkeleton } from "@/components/ui/states";
import { fetchConversations } from "@/lib/api";
import type { ConversationItem } from "@/types/chat";

export default function ChatHistoryPage() {
  const router = useRouter();
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<unknown>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setConversations(await fetchConversations());
    } catch (loadError) {
      setError(loadError);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return conversations;
    return conversations.filter((c) => c.title.toLowerCase().includes(q));
  }, [conversations, search]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="mx-auto max-w-5xl space-y-6 px-6 py-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" asChild>
              <Link href="/dashboard">
                <ArrowLeft className="h-4 w-4" />
                Dashboard
              </Link>
            </Button>
            <div>
              <h1 className="text-2xl font-semibold text-slate-950">Chat History</h1>
              <p className="text-sm text-slate-600">
                Revisit previous AI Project Cost Consultant sessions in your organization.
              </p>
            </div>
          </div>
          <Button asChild>
            <Link href="/chat">
              <Plus className="h-4 w-4" />
              New Consultation
            </Link>
          </Button>
        </div>

        <div className="relative">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter conversations by title..."
            className="bg-white pl-9"
          />
        </div>

        {error !== null && <ErrorBanner error={error} onRetry={() => void load()} />}

        {loading ? (
          <TableSkeleton rows={5} columns={3} />
        ) : error !== null ? (
          <p className="text-sm text-muted-foreground">Conversation history is unavailable until the request succeeds. Retry using the alert above.</p>
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={<MessageSquare className="h-5 w-5" />}
            title={search ? "No conversations match your search" : "No saved conversations"}
            description={search ? "Try another title or clear the search field." : "Start a consultation in the AI Cost Consultant workspace."}
            primaryAction={search ? { label: "Clear search", onClick: () => setSearch("") } : { label: "New consultation", onClick: () => router.push("/chat") }}
          />
        ) : (
          <div className="space-y-3">
            {filtered.map((conv) => (
              <Card key={conv.id}>
                <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                  <div>
                    <div className="font-medium text-slate-900">{conv.title}</div>
                    <div className="text-xs text-slate-500">
                      Updated: {Number.isNaN(Date.parse(conv.updated_at)) ? "Unknown" : new Date(conv.updated_at).toLocaleString()}
                      {conv.project_id ? ` · Linked Project: ${conv.project_id}` : ""}
                    </div>
                  </div>
                  <Button variant="outline" size="sm" asChild>
                    <Link href={`/chat?conversationId=${conv.id}`}>Open Thread</Link>
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
