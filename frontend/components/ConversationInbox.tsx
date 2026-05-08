"use client";

import { useEffect, useState } from "react";
import { MessageSquare, Clock, User } from "lucide-react";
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
}

export default function ConversationInbox() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchConversations() {
      try {
        const res = await api.get("/conversations");
        setConversations(res.data || []);
      } catch (err) {
        console.error("Failed to fetch conversations", err);
      } finally {
        setLoading(false);
      }
    }
    fetchConversations();
  }, []);

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-4 border-b border-gray-100 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <MessageSquare className="w-5 h-5 text-gray-700" />
          <h2 className="text-lg font-semibold text-gray-900">
            Live Conversations
          </h2>
        </div>
        <span className="text-sm text-gray-500">
          {conversations.length} active
        </span>
      </div>

      {loading ? (
        <div className="p-8 text-center text-gray-500">Loading...</div>
      ) : conversations.length === 0 ? (
        <div className="p-8 text-center text-gray-500">
          No active conversations
        </div>
      ) : (
        <div className="divide-y divide-gray-100 max-h-[500px] overflow-y-auto">
          {conversations.map((conv) => (
            <div
              key={conv.id}
              className="p-4 hover:bg-gray-50 transition-colors cursor-pointer"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center">
                    <User className="w-5 h-5 text-gray-500" />
                  </div>
                  <div>
                    <p className="font-medium text-gray-900">{conv.patient_name}</p>
                    <p className="text-sm text-gray-500">{conv.patient_phone}</p>
                  </div>
                </div>
                <div className="text-right">
                  <div className="flex items-center gap-1 text-sm text-gray-500">
                    <Clock className="w-3 h-3" />
                    {conv.last_message_time}
                  </div>
                  {conv.unread_count > 0 && (
                    <span className="inline-flex items-center justify-center w-5 h-5 bg-red-500 text-white text-xs rounded-full mt-1">
                      {conv.unread_count}
                    </span>
                  )}
                </div>
              </div>
              <p className="mt-2 text-sm text-gray-600 line-clamp-2">
                {conv.last_message}
              </p>
              {conv.intent && (
                <span className="inline-block mt-2 px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs">
                  {conv.intent}
                </span>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
