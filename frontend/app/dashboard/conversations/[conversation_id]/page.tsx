"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Bot, User, Send } from "lucide-react";
import { api } from "@/lib/api";

interface Message {
  id: string;
  role: "human" | "ai";
  content: string;
  timestamp: string;
}

interface ConversationDetail {
  id: string;
  patient_name: string;
  patient_phone: string;
  messages: Message[];
  ai_handled: boolean;
}

export default function ConversationDetailPage() {
  const { conversation_id } = useParams();
  const [conversation, setConversation] = useState<ConversationDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [reply, setReply] = useState("");

  useEffect(() => {
    async function fetchConversation() {
      try {
        const res = await api.get(`/conversations/${conversation_id}`);
        setConversation(res.data);
      } catch (err) {
        console.error("Failed to fetch conversation", err);
        setConversation({
          id: conversation_id as string,
          patient_name: "Ramesh Kumar",
          patient_phone: "+91 98765 43210",
          ai_handled: true,
          messages: [
            {
              id: "m1",
              role: "human",
              content: "Hello, I need to book an appointment for tomorrow.",
              timestamp: new Date(Date.now() - 1000 * 60 * 30).toISOString(),
            },
            {
              id: "m2",
              role: "ai",
              content:
                "Hi Ramesh! I'd be happy to help you book an appointment. Which doctor would you like to see?",
              timestamp: new Date(Date.now() - 1000 * 60 * 28).toISOString(),
            },
            {
              id: "m3",
              role: "human",
              content: "Dr. Sharma please.",
              timestamp: new Date(Date.now() - 1000 * 60 * 25).toISOString(),
            },
            {
              id: "m4",
              role: "ai",
              content:
                "Dr. Sharma is available tomorrow at 10:00 AM and 2:00 PM. Which slot works for you?",
              timestamp: new Date(Date.now() - 1000 * 60 * 22).toISOString(),
            },
          ],
        });
      } finally {
        setLoading(false);
      }
    }
    fetchConversation();
  }, [conversation_id]);

  function formatTime(iso: string) {
    const d = new Date(iso);
    return d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
  }

  async function handleSendReply() {
    if (!reply.trim()) return;
    // TODO: send human override reply via API
    setReply("");
  }

  if (loading) {
    return (
      <div className="p-8 text-center text-gray-500">Loading conversation...</div>
    );
  }

  if (!conversation) {
    return (
      <div className="p-8 text-center text-gray-500">Conversation not found.</div>
    );
  }

  return (
    <div className="flex flex-col h-[calc(100vh-4rem)]">
      {/* Header */}
      <div className="border-b bg-white px-6 py-4 flex items-center gap-4">
        <Link
          href="/dashboard/conversations"
          className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
        >
          <ArrowLeft className="w-5 h-5 text-gray-600" />
        </Link>
        <div>
          <h1 className="text-lg font-semibold text-gray-900">
            {conversation.patient_name}
          </h1>
          <p className="text-sm text-gray-500">{conversation.patient_phone}</p>
        </div>
        {conversation.ai_handled ? (
          <span className="ml-auto inline-flex items-center gap-1 px-2 py-1 rounded-full bg-blue-50 text-blue-700 text-xs">
            <Bot className="w-3 h-3" />
            AI Handled
          </span>
        ) : (
          <span className="ml-auto inline-flex items-center gap-1 px-2 py-1 rounded-full bg-orange-50 text-orange-700 text-xs">
            <User className="w-3 h-3" />
            Human Override
          </span>
        )}
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4 bg-gray-50">
        {conversation.messages.map((msg) => (
          <div
            key={msg.id}
            className={`flex ${msg.role === "human" ? "justify-start" : "justify-end"}`}
          >
            <div
              className={`max-w-[70%] rounded-2xl px-4 py-3 ${
                msg.role === "human"
                  ? "bg-white text-gray-900 shadow-sm"
                  : "bg-gray-900 text-white"
              }`}
            >
              <p className="text-sm">{msg.content}</p>
              <p
                className={`text-xs mt-1 ${
                  msg.role === "human" ? "text-gray-400" : "text-gray-400"
                }`}
              >
                {formatTime(msg.timestamp)}
              </p>
            </div>
          </div>
        ))}
      </div>

      {/* Reply input */}
      <div className="border-t bg-white px-6 py-4">
        <div className="flex gap-3">
          <input
            type="text"
            value={reply}
            onChange={(e) => setReply(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSendReply()}
            placeholder="Type a reply as clinic staff..."
            className="flex-1 rounded-lg border border-gray-200 px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
          />
          <button
            onClick={handleSendReply}
            className="px-4 py-2.5 bg-gray-900 text-white rounded-lg hover:bg-gray-800 transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
