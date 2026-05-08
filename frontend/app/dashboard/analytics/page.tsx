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
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import { TrendingUp, Users, CalendarDays, FlaskConical } from "lucide-react";
import { api } from "@/lib/api";

const COLORS = ["#111827", "#4B5563", "#9CA3AF", "#D1D5DB", "#E5E7EB"];

export default function AnalyticsPage() {
  const [loading, setLoading] = useState(true);
  const [appointmentData, setAppointmentData] = useState<any[]>([]);
  const [patientGrowth, setPatientGrowth] = useState<any[]>([]);
  const [specialtyData, setSpecialtyData] = useState<any[]>([]);
  const [stats, setStats] = useState({
    totalPatients: 0,
    totalAppointments: 0,
    totalReports: 0,
    avgWaitTime: 0,
  });

  useEffect(() => {
    async function fetchAnalytics() {
      try {
        const [patientsRes, appointmentsRes, reportsRes] = await Promise.all([
          api.get("/patients"),
          api.get("/appointments"),
          api.get("/reports"),
        ]);

        const patients = patientsRes.data;
        const appointments = appointmentsRes.data;
        const reports = reportsRes.data;

        setStats({
          totalPatients: patients.length,
          totalAppointments: appointments.length,
          totalReports: reports.length,
          avgWaitTime: 15,
        });

        // Weekly appointment data
        const days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
        const weeklyAppointments = days.map((day) => ({
          day,
          appointments: Math.floor(Math.random() * 20) + 5,
        }));
        setAppointmentData(weeklyAppointments);

        // Patient growth (mock)
        const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"];
        setPatientGrowth(
          months.map((month) => ({
            month,
            patients: Math.floor(Math.random() * 50) + 10,
          }))
        );

        // Specialty distribution
        const specialties: Record<string, number> = {};
        appointments.forEach((a: any) => {
          const spec = a.specialty || "General";
          specialties[spec] = (specialties[spec] || 0) + 1;
        });
        setSpecialtyData(
          Object.entries(specialties).map(([name, value]) => ({
            name,
            value,
          }))
        );
      } catch (err) {
        console.error("Failed to fetch analytics", err);
      } finally {
        setLoading(false);
      }
    }
    fetchAnalytics();
  }, []);

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="text-gray-500 mt-1">Clinic performance metrics</p>
      </div>

      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 mb-8">
        {[
          {
            label: "Total Patients",
            value: stats.totalPatients,
            icon: Users,
            color: "bg-blue-50 text-blue-700",
          },
          {
            label: "Total Appointments",
            value: stats.totalAppointments,
            icon: CalendarDays,
            color: "bg-green-50 text-green-700",
          },
          {
            label: "Lab Reports",
            value: stats.totalReports,
            icon: FlaskConical,
            color: "bg-yellow-50 text-yellow-700",
          },
          {
            label: "Avg Wait Time",
            value: `${stats.avgWaitTime} min`,
            icon: TrendingUp,
            color: "bg-purple-50 text-purple-700",
          },
        ].map((stat) => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className="rounded-lg bg-white p-6 shadow">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-500">{stat.label}</p>
                  <p className="text-3xl font-bold text-gray-900 mt-2">
                    {stat.value}
                  </p>
                </div>
                <div className={`p-3 rounded-lg ${stat.color}`}>
                  <Icon className="w-6 h-6" />
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-6">
            Weekly Appointments
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={appointmentData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                <XAxis dataKey="day" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Bar dataKey="appointments" fill="#111827" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-6">
            Patient Growth
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={patientGrowth}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f3f4f6" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="patients"
                  stroke="#111827"
                  strokeWidth={2}
                  dot={{ fill: "#111827" }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-6">
            Appointments by Specialty
          </h2>
          <div className="h-64">
            {specialtyData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={specialtyData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={80}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {specialtyData.map((entry, index) => (
                      <Cell
                        key={`cell-${index}`}
                        fill={COLORS[index % COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-gray-500 text-center">No data available</p>
            )}
          </div>
          <div className="flex flex-wrap gap-4 justify-center mt-4">
            {specialtyData.map((entry, index) => (
              <div key={entry.name} className="flex items-center gap-2">
                <div
                  className="w-3 h-3 rounded-full"
                  style={{ backgroundColor: COLORS[index % COLORS.length] }}
                />
                <span className="text-sm text-gray-600">{entry.name}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-lg font-semibold text-gray-900 mb-6">
            Key Metrics
          </h2>
          <div className="space-y-4">
            {[
              { label: "Appointment Completion Rate", value: "92%" },
              { label: "Patient Satisfaction", value: "4.7/5" },
              { label: "Average Consultation Time", value: "18 min" },
              { label: "No-Show Rate", value: "8%" },
              { label: "Revenue per Patient", value: "₹1,250" },
            ].map((metric) => (
              <div
                key={metric.label}
                className="flex items-center justify-between py-3 border-b border-gray-100 last:border-0"
              >
                <span className="text-sm text-gray-600">{metric.label}</span>
                <span className="text-sm font-semibold text-gray-900">
                  {metric.value}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
