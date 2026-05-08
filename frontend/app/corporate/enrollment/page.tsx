"use client";

import { useState } from "react";
import { Upload, Users, Send } from "lucide-react";
import { api } from "@/lib/api";

interface EmployeeRow {
  employee_id: string;
  name: string;
  phone: string;
  email: string;
}

export default function CorporateEnrollmentPage() {
  const [employees, setEmployees] = useState<EmployeeRow[]>([]);
  const [uploading, setUploading] = useState(false);
  const [sending, setSending] = useState(false);

  function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;

    setUploading(true);
    const reader = new FileReader();
    reader.onload = (event) => {
      const text = event.target?.result as string;
      const rows = text.split("\n").slice(1); // skip header
      const parsed = rows
        .filter((r) => r.trim())
        .map((row) => {
          const cols = row.split(",");
          return {
            employee_id: cols[0]?.trim() || "",
            name: cols[1]?.trim() || "",
            phone: cols[2]?.trim() || "",
            email: cols[3]?.trim() || "",
          };
        })
        .filter((r) => r.phone);
      setEmployees(parsed);
      setUploading(false);
    };
    reader.readAsText(file);
  }

  async function handleSendInvites() {
    if (employees.length === 0) return;
    setSending(true);
    try {
      await api.post("/corporate/123/enroll", { employees });
      alert(`Invites sent to ${employees.length} employees!`);
    } catch (err) {
      console.error("Failed to send invites", err);
      alert("Failed to send invites.");
    } finally {
      setSending(false);
    }
  }

  return (
    <div>
      <h2 className="text-lg font-semibold text-gray-900 mb-6">Bulk Enrollment</h2>

      <div className="bg-white rounded-xl shadow-sm p-6 mb-6">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          Upload CSV
        </label>
        <p className="text-xs text-gray-500 mb-3">
          Format: employee_id, name, phone, email
        </p>
        <div className="flex items-center gap-4">
          <label className="flex items-center gap-2 px-4 py-2 bg-gray-100 text-gray-700 rounded-lg hover:bg-gray-200 transition-colors cursor-pointer"
          >
            <Upload className="w-4 h-4" />
            {uploading ? "Uploading..." : "Choose File"}
            <input
              type="file"
              accept=".csv"
              onChange={handleFileUpload}
              className="hidden"
            />
          </label>
          {employees.length > 0 && (
            <span className="text-sm text-gray-600">
              {employees.length} employees loaded
            </span>
          )}
        </div>
      </div>

      {employees.length > 0 && (
        <div className="bg-white rounded-xl shadow-sm overflow-hidden mb-6">
          <table className="w-full text-sm">
            <thead className="bg-gray-50">
              <tr>
                <th className="text-left px-4 py-3 font-medium text-gray-700">ID</th>
                <th className="text-left px-4 py-3 font-medium text-gray-700">Name</th>
                <th className="text-left px-4 py-3 font-medium text-gray-700">Phone</th>
                <th className="text-left px-4 py-3 font-medium text-gray-700">Email</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {employees.map((emp, idx) => (
                <tr key={idx}>
                  <td className="px-4 py-3 text-gray-900">{emp.employee_id}</td>
                  <td className="px-4 py-3 text-gray-900">{emp.name}</td>
                  <td className="px-4 py-3 text-gray-600">{emp.phone}</td>
                  <td className="px-4 py-3 text-gray-600">{emp.email}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {employees.length > 0 && (
        <button
          onClick={handleSendInvites}
          disabled={sending}
          className="px-4 py-2 bg-gray-900 text-white rounded-lg hover:bg-gray-800 transition-colors flex items-center gap-2"
        >
          <Send className="w-4 h-4" />
          {sending ? "Sending..." : `Send WhatsApp Invites (${employees.length})`}
        </button>
      )}
    </div>
  );
}
