"use client";

import { FileText, Download } from "lucide-react";

export default function CorporateReportsPage() {
  return (
    <div>
      <h2 className="text-lg font-semibold text-gray-900 mb-6">Monthly Reports</h2>

      <div className="bg-white rounded-xl shadow-sm divide-y divide-gray-100">
        {[
          {
            title: "Workforce Health Summary — May 2026",
            desc: "Aggregate health scores, screening rates, and engagement metrics.",
          },
          {
            title: "Preventive Screening Report — Q2 2026",
            desc: "Completion rates for annual checkups, vaccinations, and chronic care.",
          },
          {
            title: "Utilization Report — May 2026",
            desc: "Appointment bookings, lab tests, and telemedicine usage.",
          },
        ].map((report) => (
          <div key={report.title} className="p-4 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-gray-100 rounded-lg">
                <FileText className="w-5 h-5 text-gray-600" />
              </div>
              <div>
                <p className="text-sm font-medium text-gray-900">{report.title}</p>
                <p className="text-xs text-gray-500">{report.desc}</p>
              </div>
            </div>
            <button className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <Download className="w-4 h-4 text-gray-600" />
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
