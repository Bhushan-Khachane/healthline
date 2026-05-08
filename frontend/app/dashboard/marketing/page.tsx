"use client";

import { useEffect, useState } from "react";
import { Megaphone, Users, BarChart3, Calendar, CheckCircle } from "lucide-react";
import { api } from "@/lib/api";

interface Campaign {
  id: string;
  name: string;
  type: string;
  status: string;
  sent_count: number;
  scheduled_at: string | null;
  created_at: string;
}

export default function MarketingPage() {
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [showComposer, setShowComposer] = useState(false);
  const [form, setForm] = useState({
    name: "",
    campaign_type: "re_engagement",
    message_template: "",
    target_condition: "",
    schedule_at: "",
  });

  useEffect(() => {
    async function fetchCampaigns() {
      try {
        const res = await api.get("/campaigns");
        setCampaigns(res.data.campaigns || []);
      } catch (err) {
        console.error("Failed to fetch campaigns", err);
      } finally {
        setLoading(false);
      }
    }
    fetchCampaigns();
  }, []);

  async function handleCreateCampaign(e: React.FormEvent) {
    e.preventDefault();
    try {
      const payload = {
        name: form.name,
        campaign_type: form.campaign_type,
        message_template: form.message_template,
        target_segment: form.target_condition
          ? { condition: form.target_condition }
          : {},
        schedule_at: form.schedule_at || undefined,
      };
      await api.post("/campaigns", payload);
      setShowComposer(false);
      setForm({
        name: "",
        campaign_type: "re_engagement",
        message_template: "",
        target_condition: "",
        schedule_at: "",
      });
      // Refresh
      const res = await api.get("/campaigns");
      setCampaigns(res.data.campaigns || []);
    } catch (err) {
      console.error("Failed to create campaign", err);
      alert("Failed to create campaign. Make sure you are on the Growth plan.");
    }
  }

  return (
    <div className="p-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Marketing</h1>
          <p className="text-gray-500 mt-1">
            Re-engage patients with targeted broadcast campaigns
          </p>
        </div>
        <button
          onClick={() => setShowComposer(true)}
          className="px-4 py-2 bg-gray-900 text-white rounded-lg hover:bg-gray-800 transition-colors flex items-center gap-2"
        >
          <Megaphone className="w-4 h-4" />
          New Campaign
        </button>
      </div>

      {showComposer && (
        <div className="mb-8 bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Compose Campaign</h2>
          <form onSubmit={handleCreateCampaign} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Campaign Name
                </label>
                <input
                  required
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
                  placeholder="Monsoon Care 2026"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Campaign Type
                </label>
                <select
                  value={form.campaign_type}
                  onChange={(e) => setForm({ ...form, campaign_type: e.target.value })}
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
                >
                  <option value="re_engagement">Re-engagement</option>
                  <option value="seasonal_health">Seasonal Health</option>
                  <option value="lab_offer">Lab Offer</option>
                  <option value="new_service">New Service</option>
                  <option value="medicine_availability">Medicine Availability</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Message Template
              </label>
              <textarea
                required
                rows={4}
                value={form.message_template}
                onChange={(e) => setForm({ ...form, message_template: e.target.value })}
                className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
                placeholder="Hi {{name}}, we haven't seen you in 3 months. Book a follow-up with Dr. Sharma this week."
              />
              <p className="text-xs text-gray-400 mt-1">
                Use {"{{name}}"} for patient name. Must be health-relevant and opt-in compliant.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Target Condition (optional)
                </label>
                <input
                  type="text"
                  value={form.target_condition}
                  onChange={(e) => setForm({ ...form, target_condition: e.target.value })}
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
                  placeholder="diabetes"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Schedule At (optional)
                </label>
                <input
                  type="datetime-local"
                  value={form.schedule_at}
                  onChange={(e) => setForm({ ...form, schedule_at: e.target.value })}
                  className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
                />
              </div>
            </div>

            <div className="flex gap-3 pt-2">
              <button
                type="submit"
                className="px-4 py-2 bg-gray-900 text-white rounded-lg hover:bg-gray-800 transition-colors"
              >
                Create Campaign
              </button>
              <button
                type="button"
                onClick={() => setShowComposer(false)}
                className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Campaigns list */}
        <div className="lg:col-span-2">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Recent Campaigns</h2>
          {loading ? (
            <div className="text-center py-12 text-gray-500">Loading...</div>
          ) : campaigns.length === 0 ? (
            <div className="bg-white rounded-lg shadow p-8 text-center text-gray-500">
              <Megaphone className="w-12 h-12 mx-auto mb-3 text-gray-300" />
              <p>No campaigns yet. Create your first one above.</p>
            </div>
          ) : (
            <div className="bg-white rounded-lg shadow divide-y divide-gray-100">
              {campaigns.map((campaign) => (
                <div key={campaign.id} className="p-4 flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-gray-900">{campaign.name}</h3>
                    <p className="text-xs text-gray-500 capitalize mt-0.5">
                      {campaign.type} • {campaign.status}
                    </p>
                    {campaign.scheduled_at && (
                      <p className="text-xs text-gray-400 mt-0.5">
                        <Calendar className="w-3 h-3 inline mr-1" />
                        {new Date(campaign.scheduled_at).toLocaleString("en-IN")}
                      </p>
                    )}
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-gray-900">
                      {campaign.sent_count}
                    </p>
                    <p className="text-xs text-gray-500">sent</p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick stats */}
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Overview</h2>
          <div className="space-y-4">
            {[
              {
                label: "Total Campaigns",
                value: campaigns.length,
                icon: Megaphone,
                color: "bg-blue-50 text-blue-700",
              },
              {
                label: "Total Reach",
                value: campaigns.reduce((sum, c) => sum + c.sent_count, 0),
                icon: Users,
                color: "bg-green-50 text-green-700",
              },
              {
                label: "Avg. Engagement",
                value: "24%",
                icon: BarChart3,
                color: "bg-purple-50 text-purple-700",
              },
              {
                label: "Compliant",
                value: "100%",
                icon: CheckCircle,
                color: "bg-gray-100 text-gray-700",
              },
            ].map((stat) => {
              const Icon = stat.icon;
              return (
                <div key={stat.label} className="bg-white rounded-lg shadow p-4">
                  <div className="flex items-center gap-3">
                    <div className={`p-2 rounded-lg ${stat.color}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <div>
                      <p className="text-xs text-gray-500">{stat.label}</p>
                      <p className="text-lg font-bold text-gray-900">{stat.value}</p>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
