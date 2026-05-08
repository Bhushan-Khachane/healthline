"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  CalendarDays,
  Users,
  FlaskConical,
  MessageSquare,
  TrendingUp,
  AlertCircle,
  Orbit,
} from "lucide-react";
import { api, Appointment, Patient, LabReport } from "@/lib/api";

interface DashboardStats {
  totalPatients: number;
  todayAppointments: number;
  pendingReports: number;
  activeConversations: number;
}

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats>({
    totalPatients: 0,
    todayAppointments: 0,
    pendingReports: 0,
    activeConversations: 0,
  });
  const [recentAppointments, setRecentAppointments] = useState<Appointment[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchDashboardData() {
      try {
        const [appointmentsRes, patientsRes, reportsRes] = await Promise.all([
          api.get("/appointments"),
          api.get("/patients"),
          api.get("/reports"),
        ]);

        const appointments: Appointment[] = appointmentsRes.data;
        const patients: Patient[] = patientsRes.data;
        const reports: LabReport[] = reportsRes.data;

        const today = new Date().toISOString().split("T")[0];
        const todayAppointments = appointments.filter((a) =>
          a.scheduled_date?.startsWith(today)
        ).length;

        setStats({
          totalPatients: patients.length,
          todayAppointments,
          pendingReports: reports.filter((r) => !r.ai_analysis).length,
          activeConversations: 0,
        });

        setRecentAppointments(appointments.slice(0, 5));
      } catch (err) {
        console.error("Failed to fetch dashboard data", err);
      } finally {
        setLoading(false);
      }
    }

    fetchDashboardData();
  }, []);

  const statCards = [
    {
      label: "Total Patients",
      value: stats.totalPatients,
      icon: Users,
      href: "/dashboard/patients",
      color: "bg-blue-50 text-blue-700",
    },
    {
      label: "Today's Appointments",
      value: stats.todayAppointments,
      icon: CalendarDays,
      href: "/dashboard/appointments",
      color: "bg-green-50 text-green-700",
    },
    {
      label: "Pending Reports",
      value: stats.pendingReports,
      icon: FlaskConical,
      href: "#",
      color: "bg-yellow-50 text-yellow-700",
    },
    {
      label: "Active Conversations",
      value: stats.activeConversations,
      icon: MessageSquare,
      href: "#",
      color: "bg-purple-50 text-purple-700",
    },
  ];

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 mt-1">
          Overview of your clinic operations
        </p>
      </div>

      {loading ? (
        <div className="text-gray-500">Loading...</div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 mb-8">
            {statCards.map((card) => {
              const Icon = card.icon;
              return (
                <Link
                  key={card.label}
                  href={card.href}
                  className="rounded-lg bg-white p-6 shadow hover:shadow-lg transition-shadow"
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm font-medium text-gray-500">
                        {card.label}
                      </p>
                      <p className="text-3xl font-bold text-gray-900 mt-2">
                        {card.value}
                      </p>
                    </div>
                    <div className={`p-3 rounded-lg ${card.color}`}>
                      <Icon className="w-6 h-6" />
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            <div className="rounded-lg bg-white shadow">
              <div className="p-6 border-b border-gray-100">
                <h2 className="text-lg font-semibold text-gray-900">
                  Recent Appointments
                </h2>
              </div>
              <div className="divide-y divide-gray-100">
                {recentAppointments.length === 0 ? (
                  <div className="p-6 text-gray-500 flex items-center gap-2">
                    <AlertCircle className="w-4 h-4" />
                    No appointments yet
                  </div>
                ) : (
                  recentAppointments.map((appt) => (
                    <div
                      key={appt.id}
                      className="p-4 flex items-center justify-between hover:bg-gray-50"
                    >
                      <div>
                        <p className="font-medium text-gray-900">
                          {appt.specialty || "General"}
                        </p>
                        <p className="text-sm text-gray-500">
                          {appt.scheduled_date} at {appt.scheduled_time}
                        </p>
                      </div>
                      <span
                        className={`px-2 py-1 rounded-full text-xs font-medium ${
                          appt.status === "confirmed"
                            ? "bg-green-100 text-green-800"
                            : appt.status === "pending"
                            ? "bg-yellow-100 text-yellow-800"
                            : "bg-gray-100 text-gray-800"
                        }`}
                      >
                        {appt.status}
                      </span>
                    </div>
                  ))
                )}
              </div>
              <div className="p-4 border-t border-gray-100">
                <Link
                  href="/dashboard/appointments"
                  className="text-sm font-medium text-blue-600 hover:text-blue-800"
                >
                  View all appointments →
                </Link>
              </div>
            </div>

            <div className="rounded-lg bg-white shadow">
              <div className="p-6 border-b border-gray-100">
                <h2 className="text-lg font-semibold text-gray-900">
                  Quick Actions
                </h2>
              </div>
              <div className="p-6 grid grid-cols-2 gap-4">
                <Link
                  href="/dashboard/appointments"
                  className="flex flex-col items-center justify-center p-4 rounded-lg border border-gray-200 hover:border-blue-500 hover:bg-blue-50 transition-colors"
                >
                  <CalendarDays className="w-8 h-8 text-blue-600 mb-2" />
                  <span className="text-sm font-medium text-gray-900">
                    Schedule Appointment
                  </span>
                </Link>
                <Link
                  href="/dashboard/patients"
                  className="flex flex-col items-center justify-center p-4 rounded-lg border border-gray-200 hover:border-blue-500 hover:bg-blue-50 transition-colors"
                >
                  <Users className="w-8 h-8 text-blue-600 mb-2" />
                  <span className="text-sm font-medium text-gray-900">
                    Add Patient
                  </span>
                </Link>
                <Link
                  href="/dashboard/analytics"
                  className="flex flex-col items-center justify-center p-4 rounded-lg border border-gray-200 hover:border-blue-500 hover:bg-blue-50 transition-colors"
                >
                  <TrendingUp className="w-8 h-8 text-blue-600 mb-2" />
                  <span className="text-sm font-medium text-gray-900">
                    View Analytics
                  </span>
                </Link>
                <Link
                  href="/dashboard/settings"
                  className="flex flex-col items-center justify-center p-4 rounded-lg border border-gray-200 hover:border-blue-500 hover:bg-blue-50 transition-colors"
                >
                  <FlaskConical className="w-8 h-8 text-blue-600 mb-2" />
                  <span className="text-sm font-medium text-gray-900">
                    Clinic Settings
                  </span>
                </Link>
                <Link
                  href="/dashboard/cosmos"
                  className="flex flex-col items-center justify-center p-4 rounded-lg border border-gray-200 hover:border-purple-500 hover:bg-purple-50 transition-colors col-span-2"
                >
                  <Orbit className="w-8 h-8 text-purple-600 mb-2" />
                  <span className="text-sm font-medium text-gray-900">
                    Enter HealthLine Cosmos
                  </span>
                  <span className="text-xs text-gray-500 mt-1">
                    3D Medical Intelligence Network
                  </span>
                </Link>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
