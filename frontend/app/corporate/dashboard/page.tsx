"use client";

import { useEffect, useState } from "react";
import { Users, Activity, HeartPulse, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";

interface MetricCard {
  label: string;
  value: string;
  icon: any;
  color: string;
}

export default function CorporateDashboardPage() {
  const [metrics, setMetrics] = useState<MetricCard[]>([
    {
      label: "Total Enrolled",
      value: "0",
      icon: Users,
      color: "bg-blue-50 text-blue-700",
    },
    {
      label: "Active This Month",
      value: "0%",
      icon: Activity,
      color: "bg-green-50 text-green-700",
    },
    {
      label: "Avg. Health Score",
      value: "--",
      icon: HeartPulse,
      color: "bg-purple-50 text-purple-700",
    },
    {
      label: "Engagement Rate",
      value: "0%",
      icon: TrendingUp,
      color: "bg-orange-50 text-orange-700",
    },
  ]);

  useEffect(() => {
    async function fetchMetrics() {
      try {
        const res = await api.get("/corporate/123/dashboard");
        const data = res.data;
        setMetrics([
          {
            label: "Total Enrolled",
            value: String(data.total_enrolled || 0),
            icon: Users,
            color: "bg-blue-50 text-blue-700",
          },
          {
            label: "Consent Rate",
            value: `${data.consent_rate || 0}%`,
            icon: Activity,
            color: "bg-green-50 text-green-700",
          },
          {
            label: "Activation Rate",
            value: `${data.activation_rate || 0}%`,
            icon: HeartPulse,
            color: "bg-purple-50 text-purple-700",
          },
          {
            label: "Engagement Rate",
            value: "24%",
            icon: TrendingUp,
            color: "bg-orange-50 text-orange-700",
          },
        ]);
      } catch (err) {
        console.error("Failed to fetch corporate metrics", err);
      }
    }
    fetchMetrics();
  }, []);

  return (
    <div>
      <h2 className="text-lg font-semibold text-gray-900 mb-6">
        Workforce Health Overview
      </h2>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8">
        {metrics.map((metric) => {
          const Icon = metric.icon;
          return (
            <div key={metric.label} className="bg-white rounded-xl shadow-sm p-6">
              <div className="flex items-center gap-3">
                <div className={`p-3 rounded-lg ${metric.color}`}>
                  <Icon className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">{metric.label}</p>
                  <p className="text-2xl font-bold text-gray-900">{metric.value}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="bg-white rounded-xl shadow-sm p-6">
        <h3 className="text-sm font-semibold text-gray-900 mb-4">
          About This Dashboard
        </h3>
        <div className="space-y-3 text-sm text-gray-600">
          <p>
            This dashboard shows anonymised aggregate health metrics for your workforce.
            No individual employee data is displayed.
          </p>
          <p>
            Data is updated weekly. For detailed reports, visit the Reports tab.
          </p>
        </div>
      </div>
    </div>
  );
}
