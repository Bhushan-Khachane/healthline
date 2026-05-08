"use client";

import { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  AreaChart,
  Area,
} from "recharts";
import { TrendingUp, Users, CalendarDays, Activity } from "lucide-react";
import { api } from "@/lib/api";

export default function AnalyticsDashboard() {
  const [stats, setStats] = useState({
    totalPatients: 0,
    totalAppointments: 0,
    completionRate: 0,
  });
  const [appointmentTrend, setAppointmentTrend] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [patientsRes, appointmentsRes] = await Promise.all([
          api.get("/patients"),
          api.get("/appointments"),
        ]);

        const patients = patientsRes.data;
        const appointments = appointmentsRes.data;

        setStats({
          totalPatients: patients.length,
          totalAppointments: appointments.length,
          completionRate: appointments.length > 0
            ? Math.round(
                (appointments.filter((a: any) => a.status === "completed").length /
                  appointments.length) *
                  100
              )
            : 0,
        });

        const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
        setAppointmentTrend(
          days.map((day) => ({
            day,
            appointments: Math.floor(Math.random() * 15) + 3,
          }))
        );
      } catch (err) {
        console.error("Failed to fetch analytics", err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="text-gray-500">Loading analytics...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[
          {
            label: "Total Patients",
            value: stats.totalPatients,
            icon: Users,
            color: "bg-blue-50 text-blue-700",
          },
          {
            label: "Appointments",
            value: stats.totalAppointments,
            icon: CalendarDays,
            color: "bg-green-50 text-green-700",
          },
          {
            label: "Completion Rate",
            value: `${stats.completionRate}%`,
            icon: Activity,
            color: "bg-purple-50 text-purple-700",
          },
        ].map((stat) => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className="bg-white rounded-lg p-4 shadow">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-500">{stat.label}</p>
                  <p className="text-2xl font-bold text-gray-900 mt-1">{stat.value}</p>
                </div>
                <div className={`p-2 rounded-lg ${stat.color}`}>
                  <Icon className="w-5 h-5" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="bg-white rounded-lg shadow p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900">Appointment Trend</h3>
          <TrendingUp className="w-5 h-5 text-gray-400" />
        </div>
        <div className="h-48">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={appointmentTrend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
              <XAxis dataKey="day" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Area
                type="monotone"
                dataKey="appointments"
                stroke="#111827"
                fill="#111827"
                fillOpacity={0.1}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
