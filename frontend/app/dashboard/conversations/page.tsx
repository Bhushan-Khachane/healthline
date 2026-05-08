"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { MessageCircle, Bot, User, Clock, Bell, ArrowUpRight } from "lucide-react";
import { api } from "@/lib/api";

interface Conversation {
  id: string;
  patient_id: string;
  patient_name: string;
  patient_phone: string;
  last_message: string;
  last_message_time: string;
  unread_count: number;
  intent: string | null;
  escalated?: boolean;
}

export default function ConversationsPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<"all" | "ai" | "human" | "escalated">("all");
  const [toasts, setToasts] = useState<Array<{ id: number; message: string }>>([]);
  const [lastCount, setLastCount] = useState(0);

  const fetchConversations = useCallback(async () => {
    try {
      const res = await api.get("/conversations");
      const data = res.data || [];
      setConversations((prev) => {
        const newCount = data.length;
        if (prev.length > 0 && newCount > lastCount) {
          const diff = newCount - lastCount;
          const id = Date.now();
          setToasts((t) => [
            ...t,
            { id, message: `${diff} new message${diff > 1 ? "s" : ""} received` },
          ]);
          setTimeout(() => {
            setToasts((t) => t.filter((x) => x.id !== id));
          }, 4000);
        }
        if (prev.length > 0) {
          setLastCount(newCount);
        } else {
          setLastCount(newCount);
        }
        return data;
      });
    } catch (err) {
      console.error("Failed to fetch conversations", err);
    } finally {
      setLoading(false);
    }
  }, [lastCount]);

  useEffect(() => {
    fetchConversations();
    const interval = setInterval(fetchConversations, 5000);
    return () => clearInterval(interval);
  }, [fetchConversations]);

  async function handleEscalate(conversationId: string) {
    try {
      await api.post(`/conversations/${conversationId}/escalate`);
      setConversations((prev) =>
        prev.map((item) =>
          item.id === conversationId ? { ...item, escalated: true } : item
        )
      );
    } catch (err) {
      console.error("Escalation failed", err);
    }
  }

  const filtered = conversations.filter((c) => {
    if (filter === "ai") return !c.escalated;
    if (filter === "human") return c.escalated;
    if (filter === "escalated") return c.escalated;
    return true;
  });

  function formatTime(iso: string) {
    const d = new Date(iso);
    const now = new Date();
    const diff = Math.floor((now.getTime() - d.getTime()) / 60000);
    if (diff < 1) return "Just now";
    if (diff < 60) return `${diff}m ago`;
    if (diff < 1440) return `${Math.floor(diff / 60)}h ago`;
    return `${Math.floor(diff / 1440)}d ago`;
  }

  return (
    <div className="p-8">
      {/* Toasts */}
      <div className="fixed top-4 right-4 z-50 space-y-2">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className="bg-gray-900 text-white px-4 py-3 rounded-lg shadow-lg flex items-center gap-2 text-sm animate-in slide-in-from-right"
          >
            <Bell className="w-4 h-4" />
            {toast.message}
          </div>
        ))}
      </div>

      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Conversations</h1>
          <p className="text-gray-500 mt-1">Live inbox across all your WhatsApp numbers</p>
        </div>
        <div className="flex gap-2">
          {(["all", "ai", "human", "escalated"] as const).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium capitalize ${
                filter === f
                  ? "bg-gray-900 text-white"
                  : "bg-gray-100 text-gray-600 hover:bg-gray-200"
              }`}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {loading && conversations.length === 0 ? (
        <div className="text-center py-12 text-gray-500">Loading conversations...</div>
      ) : filtered.length === 0 ? (
        <div className="text-center py-12 text-gray-500">No conversations found.</div>
      ) : (
        <div className="bg-white rounded-lg shadow divide-y divide-gray-100">
          {filtered.map((conv) => (
            <div
              key={conv.id}
              className="flex items-center gap-4 p-4 hover:bg-gray-50 transition-colors group"
            >
              <Link
                href={`/dashboard/conversations/${conv.id}`}
                className="flex-1 flex items-center gap-4 min-w-0"
              >
                <div className="flex-shrink-0">
                  <div className="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center">
                    <User className="w-5 h-5 text-gray-600" />
                  </div>
                </div>

                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-0.5">
                    <h3 className="text-sm font-semibold text-gray-900 truncate">
                      {conv.patient_name}
                    </h3>
                    {conv.escalated ? (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-orange-50 text-orange-700 text-xs">
                        <User className="w-3 h-3" />
                        Human
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 text-xs">
                        <Bot className="w-3 h-3" />
                        AI
                      </span>
                    )}
                  </div>
                  <p className="text-sm text-gray-500 truncate">{conv.last_message}</p>
                </div>

                <div className="flex-shrink-0 text-right">
                  <div className="flex items-center gap-1 text-xs text-gray-400 mb-1">
                    <Clock className="w-3 h-3" />
                    {formatTime(conv.last_message_time)}
                  </div>
                  <div className="flex items-center gap-1 text-xs text-gray-400">
                    <MessageCircle className="w-3 h-3" />
                    {conv.unread_count || 0}
                  </div>
                </div>
              </Link>

              {!conv.escalated && (
                <button
                  onClick={() => handleEscalate(conv.id)}
                  className="opacity-0 group-hover:opacity-100 flex-shrink-0 flex items-center gap-1 text-xs font-medium text-gray-700 bg-white border border-gray-200 px-3 py-1.5 rounded-lg hover:bg-gray-50 transition-all"
                >
                  <ArrowUpRight className="w-3 h-3" />
                  Take over
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
