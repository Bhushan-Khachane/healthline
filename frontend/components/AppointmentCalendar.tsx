"use client";

import { useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Clock, User } from "lucide-react";
import { api, Appointment, Patient } from "@/lib/api";

export default function AppointmentCalendar() {
  const [currentDate, setCurrentDate] = useState(new Date());
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [patients, setPatients] = useState<Record<string, Patient>>({});
  const [loading, setLoading] = useState(true);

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
        console.error("Failed to fetch calendar data", err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  const year = currentDate.getFullYear();
  const month = currentDate.getMonth();
  const firstDay = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();

  const monthNames = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];

  const getAppointmentsForDay = (day: number) => {
    const dateStr = `${year}-${String(month + 1).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
    return appointments.filter((a) => a.scheduled_date?.startsWith(dateStr));
  };

  const prevMonth = () => setCurrentDate(new Date(year, month - 1, 1));
  const nextMonth = () => setCurrentDate(new Date(year, month + 1, 1));

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-4 border-b border-gray-100 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">
          Appointment Calendar
        </h2>
        <div className="flex items-center gap-2">
          <button
            onClick={prevMonth}
            className="p-1 hover:bg-gray-100 rounded"
          >
            <ChevronLeft className="w-5 h-5" />
          </button>
          <span className="text-sm font-medium w-32 text-center">
            {monthNames[month]} {year}
          </span>
          <button
            onClick={nextMonth}
            className="p-1 hover:bg-gray-100 rounded"
          >
            <ChevronRight className="w-5 h-5" />
          </button>
        </div>
      </div>

      {loading ? (
        <div className="p-8 text-center text-gray-500">Loading...</div>
      ) : (
        <div className="p-4">
          <div className="grid grid-cols-7 gap-1 mb-2">
            {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((d) => (
              <div key={d} className="text-center text-xs font-medium text-gray-500 py-2">
                {d}
              </div>
            ))}
          </div>
          <div className="grid grid-cols-7 gap-1">
            {Array.from({ length: firstDay }).map((_, i) => (
              <div key={`empty-${i}`} className="h-24" />
            ))}
            {Array.from({ length: daysInMonth }).map((_, day) => {
              const dayNum = day + 1;
              const dayAppointments = getAppointmentsForDay(dayNum);
              const isToday =
                new Date().toDateString() === new Date(year, month, dayNum).toDateString();

              return (
                <div
                  key={dayNum}
                  className={`h-24 border border-gray-100 p-1 ${
                    isToday ? "bg-blue-50 border-blue-200" : ""
                  }`}
                >
                  <div className={`text-xs font-medium mb-1 ${isToday ? "text-blue-700" : "text-gray-700"}`}>
                    {dayNum}
                  </div>
                  <div className="space-y-1">
                    {dayAppointments.slice(0, 2).map((appt) => {
                      const patient = patients[appt.patient_id];
                      return (
                        <div
                          key={appt.id}
                          className="text-xs bg-gray-100 rounded px-1 py-0.5 truncate"
                        >
                          <span className="font-medium">{appt.scheduled_time}</span>{" "}
                          {patient?.name || "Patient"}
                        </div>
                      );
                    })}
                    {dayAppointments.length > 2 && (
                      <div className="text-xs text-gray-500">+{dayAppointments.length - 2} more</div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
