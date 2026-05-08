"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Crown, Users, Zap } from "lucide-react";
import { api } from "@/lib/api";

const PRO_FEATURES = [
  "Unlimited report analysis",
  "Family health wallet (5 members)",
  "Priority ambulance dispatch",
  "Monthly health score dashboard",
  "AI proactive coaching",
  "Annual health summary PDF",
  "15% off lab bookings",
  "Unlimited AI queries",
  "Auto medicine refill",
];

const PLANS = [
  {
    id: "individual_monthly",
    name: "Individual",
    price: 249,
    period: "/month",
    icon: Zap,
  },
  {
    id: "individual_annual",
    name: "Individual Annual",
    price: 2299,
    period: "/year",
    savings: "Save ₹689",
    icon: Crown,
  },
  {
    id: "family_monthly",
    name: "Family",
    price: 599,
    period: "/month",
    icon: Users,
  },
  {
    id: "family_annual",
    name: "Family Annual",
    price: 5499,
    period: "/year",
    savings: "Save ₹1,689",
    icon: Users,
  },
];

export default function ProPage() {
  const router = useRouter();
  const [selectedPlan, setSelectedPlan] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubscribe() {
    if (!selectedPlan) return;
    router.push(`/pro/checkout?plan=${selectedPlan}`);
  }

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="text-center mb-12">
          <div className="inline-flex items-center gap-2 px-4 py-2 bg-yellow-100 text-yellow-800 rounded-full text-sm font-medium mb-4">
            <Crown className="w-4 h-4" />
            HealthLine Pro
          </div>
          <h1 className="text-3xl font-bold text-gray-900 mb-3">
            Unlock Your Full Health Potential
          </h1>
          <p className="text-gray-500 max-w-xl mx-auto">
            Upgrade to HealthLine Pro for unlimited AI health insights, family care,
            and priority emergency services.
          </p>
        </div>

        {/* Features */}
        <div className="bg-white rounded-xl shadow-sm p-6 mb-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Pro Features</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {PRO_FEATURES.map((feature) => (
              <div key={feature} className="flex items-center gap-3">
                <div className="w-5 h-5 rounded-full bg-green-100 flex items-center justify-center flex-shrink-0">
                  <Check className="w-3 h-3 text-green-700" />
                </div>
                <span className="text-sm text-gray-700">{feature}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Plans */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-8">
          {PLANS.map((plan) => {
            const Icon = plan.icon;
            const isSelected = selectedPlan === plan.id;
            return (
              <button
                key={plan.id}
                onClick={() => setSelectedPlan(plan.id)}
                className={`relative text-left p-6 rounded-xl border-2 transition-all ${
                  isSelected
                    ? "border-gray-900 bg-gray-900 text-white"
                    : "border-gray-200 bg-white hover:border-gray-300"
                }`}
              >
                <div className="flex items-center justify-between mb-4">
                  <div className="flex items-center gap-3">
                    <div
                      className={`p-2 rounded-lg ${
                        isSelected ? "bg-white/10" : "bg-gray-100"
                      }`}
                    >
                      <Icon className="w-5 h-5" />
                    </div>
                    <span className="font-semibold">{plan.name}</span>
                  </div>
                  {plan.savings && (
                    <span
                      className={`text-xs font-medium px-2 py-1 rounded-full ${
                        isSelected ? "bg-white/20" : "bg-green-100 text-green-700"
                      }`}
                    >
                      {plan.savings}
                    </span>
                  )}
                </div>
                <div className="flex items-baseline gap-1">
                  <span className="text-3xl font-bold">₹{plan.price}</span>
                  <span
                    className={`text-sm ${
                      isSelected ? "text-gray-300" : "text-gray-500"
                    }`}
                  >
                    {plan.period}
                  </span>
                </div>
              </button>
            );
          })}
        </div>

        <button
          onClick={handleSubscribe}
          disabled={!selectedPlan || loading}
          className="w-full py-3 bg-gray-900 text-white rounded-xl font-semibold hover:bg-gray-800 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? "Processing..." : selectedPlan ? "Subscribe Now" : "Select a Plan"}
        </button>

        <p className="text-center text-xs text-gray-400 mt-4">
          Cancel anytime. Subscription managed via Razorpay.
        </p>
      </div>
    </div>
  );
}
