"use client";

import { useEffect, useState, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Loader2, CreditCard } from "lucide-react";

const RAZORPAY_KEY_ID = process.env.NEXT_PUBLIC_RAZORPAY_KEY_ID || "";

function CheckoutContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const plan = searchParams.get("plan") || "individual_monthly";
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [subscription, setSubscription] = useState<{
    subscription_id: string;
    razorpay_subscription_id: string;
    short_url: string;
  } | null>(null);

  useEffect(() => {
    async function createSubscription() {
      try {
        const res = await api.post("/pro/subscribe", { plan_type: plan });
        setSubscription(res.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || "Failed to create subscription");
      } finally {
        setLoading(false);
      }
    }
    createSubscription();
  }, [plan]);

  useEffect(() => {
    if (!subscription || !RAZORPAY_KEY_ID) return;

    const script = document.createElement("script");
    script.src = "https://checkout.razorpay.com/v1/checkout.js";
    script.async = true;
    script.onload = () => {
      // @ts-ignore
      const rzp = new window.Razorpay({
        key: RAZORPAY_KEY_ID,
        subscription_id: subscription.razorpay_subscription_id,
        name: "HealthLine Pro",
        description: `HealthLine Pro - ${plan}`,
        image: "/logo.png",
        handler: () => {
          router.push("/pro/success");
        },
        modal: {
          ondismiss: () => {
            router.push("/pro/failure");
          },
        },
        theme: { color: "#111827" },
      });
      rzp.open();
    };
    document.body.appendChild(script);
    return () => {
      document.body.removeChild(script);
    };
  }, [subscription, plan, router]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <Loader2 className="w-8 h-8 animate-spin text-gray-900 mx-auto mb-4" />
          <p className="text-gray-600">Preparing checkout...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center max-w-sm mx-auto px-4">
          <p className="text-red-600 mb-4">{error}</p>
          <button
            onClick={() => router.push("/pro")}
            className="bg-gray-900 text-white px-6 py-2 rounded-lg text-sm font-medium hover:bg-gray-800"
          >
            Back to Plans
          </button>
        </div>
      </div>
    );
  }

  if (!RAZORPAY_KEY_ID && subscription?.short_url) {
    // Fallback: redirect to Razorpay short URL
    window.location.href = subscription.short_url;
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="text-center">
          <Loader2 className="w-8 h-8 animate-spin text-gray-900 mx-auto mb-4" />
          <p className="text-gray-600">Redirecting to payment...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50">
      <div className="text-center">
        <CreditCard className="w-12 h-12 text-gray-900 mx-auto mb-4" />
        <h1 className="text-xl font-semibold text-gray-900 mb-2">Complete Payment</h1>
        <p className="text-gray-500">The Razorpay checkout will open shortly.</p>
      </div>
    </div>
  );
}

export default function CheckoutPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Loader2 className="w-8 h-8 animate-spin text-gray-900" />
      </div>
    }>
      <CheckoutContent />
    </Suspense>
  );
}
