"use client";

import { useEffect, useState } from "react";
import {
  CalendarDays,
  Clock,
  Search,
  Filter,
  CheckCircle,
  XCircle,
  AlertCircle,
} from "lucide-react";
import { api, Appointment, Patient } from "@/lib/api";

export default function AppointmentsPage() {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [patients, setPatients] = useState<Record<string, Patient>>({});
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("all");

  useEffect(() => {
    async function fetchData() {
      try {
        const [apptRes, patientRes] = await Promise.all([
          api.get("/appointments"),
          api.get("/patients"),
        ]);
        setAppointments(apptRes.data);
        const patientMap: Record<string, Patient> = {};
        patientRes.data.forEach((p: Patient) => {
          patientMap[p.id] = p;
        });
        setPatients(patientMap);
      } catch (err) {
        console.error("Failed to fetch appointments", err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  const filteredAppointments = appointments.filter((appt) => {
    const patient = patients[appt.patient_id];
    const matchesSearch =
      !searchQuery ||
      patient?.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      patient?.phone?.includes(searchQuery) ||
      appt.specialty?.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesStatus =
      statusFilter === "all" || appt.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const handleCancel = async (id: string) => {
    if (!confirm("Cancel this appointment?")) return;
    try {
      await api.delete(`/appointments/${id}`);
      setAppointments((prev) =>
        prev.map((a) => (a.id === id ? { ...a, status: "cancelled" } : a))
      );
    } catch (err) {
      alert("Failed to cancel appointment");
    }
  };

  const statusConfig: Record<
    string,
    { label: string; icon: typeof CheckCircle; color: string }
  > = {
    confirmed: {
      label: "Confirmed",
      icon: CheckCircle,
      color: "text-green-600 bg-green-50",
    },
    pending: {
      label: "Pending",
      icon: Clock,
      color: "text-yellow-600 bg-yellow-50",
    },
    cancelled: {
      label: "Cancelled",
      icon: XCircle,
      color: "text-red-600 bg-red-50",
    },
    completed: {
      label: "Completed",
      icon: CheckCircle,
      color: "text-blue-600 bg-blue-50",
    },
  };

  return (
    <div className="p-8">
      <div className="mb-8 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Appointments</h1>
          <p className="text-gray-500 mt-1">Manage your clinic schedule</p>
        </div>
        <button className="bg-gray-900 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-gray-800">
          + New Appointment
        </button>
      </div>

      <div className="bg-white rounded-lg shadow">
        <div className="p-4 border-b border-gray-100 flex items-center gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              placeholder="Search by patient name, phone, or specialty..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-10 pr-4 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-gray-400" />
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="border border-gray-200 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All Statuses</option>
              <option value="confirmed">Confirmed</option>
              <option value="pending">Pending</option>
              <option value="cancelled">Cancelled</option>
              <option value="completed">Completed</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="p-8 text-center text-gray-500">Loading...</div>
        ) : filteredAppointments.length === 0 ? (
          <div className="p-8 text-center text-gray-500 flex items-center justify-center gap-2">
            <AlertCircle className="w-5 h-5" />
            No appointments found
          </div>
        ) : (
          <table className="w-full">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left text-xs font-medium text-gray-500 uppercase px-4 py-3">
                  Patient
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase px-4 py-3">
                  Specialty
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase px-4 py-3">
                  Date & Time
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase px-4 py-3">
                  Queue #
                </th>
                <th className="text-left text-xs font-medium text-gray-500 uppercase px-4 py-3">
                  Status
                </th>
                <th className="text-right text-xs font-medium text-gray-500 uppercase px-4 py-3">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {filteredAppointments.map((appt) => {
                const patient = patients[appt.patient_id];
                const status = statusConfig[appt.status] || statusConfig.pending;
                const StatusIcon = status.icon;
                return (
                  <tr key={appt.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3">
                      <div className="font-medium text-gray-900">
                        {patient?.name || "Unknown"}
                      </div>
                      <div className="text-sm text-gray-500">
                        {patient?.phone || ""}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-700">
                      {appt.specialty || "General"}
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-700">
                      <div className="flex items-center gap-1">
                        <CalendarDays className="w-3 h-3 text-gray-400" />
                        {appt.scheduled_date}
                      </div>
                      <div className="flex items-center gap-1 text-gray-500">
                        <Clock className="w-3 h-3 text-gray-400" />
                        {appt.scheduled_time}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-sm text-gray-700">
                      {appt.queue_number || "—"}
                    </td>
                    <td className="px-4 py-3">
                      <span
                        className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${status.color}`}
                      >
                        <StatusIcon className="w-3 h-3" />
                        {status.label}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      {appt.status !== "cancelled" && appt.status !== "completed" && (
                        <button
                          onClick={() => handleCancel(appt.id)}
                          className="text-sm text-red-600 hover:text-red-800 font-medium"
                        >
                          Cancel
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
