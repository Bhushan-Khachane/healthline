"use client";

import { CreditCard, Users, IndianRupee } from "lucide-react";

export default function CorporateBillingPage() {
  return (
    <div>
      <h2 className="text-lg font-semibold text-gray-900 mb-6">Billing & Usage</h2>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8">
        {[
          {
            label: "Active Employees",
            value: "0",
            icon: Users,
            color: "bg-blue-50 text-blue-700",
          },
          {
            label: "Per Employee Rate",
            value: "₹0",
            icon: IndianRupee,
            color: "bg-green-50 text-green-700",
          },
          {
            label: "Monthly Total",
            value: "₹0",
            icon: CreditCard,
            color: "bg-purple-50 text-purple-700",
          },
        ].map((stat) => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className="bg-white rounded-xl shadow-sm p-6">
              <div className="flex items-center gap-3">
                <div className={`p-3 rounded-lg ${stat.color}`}>
                  <Icon className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">{stat.label}</p>
                  <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div className="bg-white rounded-xl shadow-sm p-6">
        <p className="text-sm text-gray-500">Billing history will appear here once employees are enrolled.</p>
      </div>
    </div>
  );
}
