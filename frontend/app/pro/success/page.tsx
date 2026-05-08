"use client";

import { useRouter } from "next/navigation";
import { CheckCircle, Users, ArrowRight } from "lucide-react";

export default function SuccessPage() {
  const router = useRouter();

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
      <div className="max-w-md w-full text-center">
        <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
          <CheckCircle className="w-8 h-8 text-green-600" />
        </div>

        <h1 className="text-2xl font-bold text-gray-900 mb-2">
          Welcome to HealthLine Pro
        </h1>
        <p className="text-gray-500 mb-8">
          Your subscription is active. You now have unlimited access to AI health insights,
          family care, and priority emergency services.
        </p>

        <div className="space-y-3">
          <button
            onClick={() => router.push("/pro/family")}
            className="w-full flex items-center justify-center gap-2 bg-gray-900 text-white px-6 py-3 rounded-xl font-medium hover:bg-gray-800 transition-colors"
          >
            <Users className="w-4 h-4" />
            Manage Family
            <ArrowRight className="w-4 h-4" />
          </button>

          <button
            onClick={() => router.push("/dashboard")}
            className="w-full flex items-center justify-center gap-2 bg-white text-gray-700 border border-gray-200 px-6 py-3 rounded-xl font-medium hover:bg-gray-50 transition-colors"
          >
            Go to Dashboard
          </button>
        </div>
      </div>
    </div>
  );
}
