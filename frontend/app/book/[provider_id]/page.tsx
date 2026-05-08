"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { api } from "@/lib/api";
import {
  Loader2,
  MapPin,
  Phone,
  Calendar,
  Clock,
  User,
  CheckCircle,
  Stethoscope,
} from "lucide-react";

interface ProviderInfo {
  id: string;
  name: string;
  provider_type: string;
  phone: string;
  address_line1: string;
  city: string;
  state: string;
  pincode: string;
}

interface Slot {
  start_time: string;
  end_time: string;
  doctor_name: string;
  specialty: string | null;
  fee: number | null;
}

export default function PublicBookingPage() {
  const params = useParams();
  const router = useRouter();
  const providerId = params.provider_id as string;

  const [provider, setProvider] = useState<ProviderInfo | null>(null);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [selectedSlot, setSelectedSlot] = useState<Slot | null>(null);
  const [loading, setLoading] = useState(true);
  const [booking, setBooking] = useState(false);
  const [step, setStep] = useState<"slots" | "form" | "confirm">("slots");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadData() {
      try {
        const [providerRes, slotsRes] = await Promise.all([
          api.get(`/providers/${providerId}`),
          api.get(`/appointments/slots/available?provider_id=${providerId}`),
        ]);
        setProvider(providerRes.data);
        setSlots(slotsRes.data || []);
      } catch (err) {
        setError("Unable to load provider information.");
      } finally {
        setLoading(false);
      }
    }
    if (providerId) loadData();
  }, [providerId]);

  async function handleBook() {
    if (!selectedSlot || !name || !phone) return;
    setBooking(true);
    setError("");

    try {
      // 1. Create patient
      const patientRes = await api.post("/patients/", {
        provider_id: providerId,
        name,
        phone,
        language: "en",
        consent_granted: true,
      });
      const patientId = patientRes.data.id;

      // 2. Create appointment
      await api.post("/appointments/", {
        patient_id: patientId,
        provider_id: providerId,
        scheduled_at: selectedSlot.start_time,
        doctor_name: selectedSlot.doctor_name,
        specialty: selectedSlot.specialty,
        fee: selectedSlot.fee,
        duration_minutes: 30,
      });

      setStep("confirm");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Booking failed. Please try again.");
    } finally {
      setBooking(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Loader2 className="w-8 h-8 animate-spin text-gray-900" />
      </div>
    );
  }

  if (error && !provider) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="text-center">
          <p className="text-red-600 mb-4">{error}</p>
          <button
            onClick={() => router.push("/")}
            className="text-gray-900 underline"
          >
            Go home
          </button>
        </div>
      </div>
    );
  }

  if (step === "confirm") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
        <div className="max-w-sm w-full text-center">
          <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
            <CheckCircle className="w-8 h-8 text-green-600" />
          </div>
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Booking Confirmed</h1>
          <p className="text-gray-500 mb-2">
            Your appointment with {provider?.name} is scheduled.
          </p>
          {selectedSlot && (
            <p className="text-sm text-gray-600 mb-6">
              {new Date(selectedSlot.start_time).toLocaleString("en-IN", {
                weekday: "long",
                year: "numeric",
                month: "long",
                day: "numeric",
                hour: "2-digit",
                minute: "2-digit",
              })}
            </p>
          )}
          <p className="text-sm text-gray-500">
            A WhatsApp confirmation has been sent to {phone}.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 py-8 px-4">
      <div className="max-w-lg mx-auto">
        {/* Provider Card */}
        <div className="bg-white rounded-xl shadow-sm p-6 mb-6">
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 bg-gray-900 rounded-xl flex items-center justify-center flex-shrink-0">
              <Stethoscope className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-gray-900">{provider?.name}</h1>
              <p className="text-sm text-gray-500 capitalize">{provider?.provider_type}</p>
            </div>
          </div>
          <div className="mt-4 space-y-2 text-sm text-gray-600">
            <div className="flex items-center gap-2">
              <MapPin className="w-4 h-4 text-gray-400" />
              {provider?.address_line1}, {provider?.city}, {provider?.state}{" "}
              {provider?.pincode}
            </div>
            <div className="flex items-center gap-2">
              <Phone className="w-4 h-4 text-gray-400" />
              {provider?.phone}
            </div>
          </div>
        </div>

        {step === "slots" && (
          <div className="bg-white rounded-xl shadow-sm p-6">
            <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
              <Calendar className="w-5 h-5" />
              Select a Time Slot
            </h2>

            {slots.length === 0 ? (
              <p className="text-gray-500 text-center py-8">No slots available today.</p>
            ) : (
              <div className="space-y-3">
                {slots.map((slot, i) => (
                  <button
                    key={i}
                    onClick={() => {
                      setSelectedSlot(slot);
                      setStep("form");
                    }}
                    className="w-full text-left p-4 rounded-lg border border-gray-200 hover:border-gray-900 hover:bg-gray-50 transition-all"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <Clock className="w-4 h-4 text-gray-500" />
                        <span className="font-medium text-gray-900">
                          {new Date(slot.start_time).toLocaleTimeString("en-IN", {
                            hour: "2-digit",
                            minute: "2-digit",
                          })}
                        </span>
                      </div>
                      {slot.fee && (
                        <span className="text-sm font-medium text-gray-700">
                          ₹{slot.fee}
                        </span>
                      )}
                    </div>
                    <div className="text-sm text-gray-500 mt-1">
                      Dr. {slot.doctor_name}
                      {slot.specialty && ` · ${slot.specialty}`}
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>
        )}

        {step === "form" && selectedSlot && (
          <div className="bg-white rounded-xl shadow-sm p-6">
            <button
              onClick={() => setStep("slots")}
              className="text-sm text-gray-500 hover:text-gray-900 mb-4"
            >
              ← Back to slots
            </button>

            <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
              <User className="w-5 h-5" />
              Your Details
            </h2>

            <div className="mb-4 p-3 bg-gray-50 rounded-lg text-sm text-gray-600">
              <div className="flex items-center gap-2 mb-1">
                <Clock className="w-4 h-4" />
                {new Date(selectedSlot.start_time).toLocaleString("en-IN", {
                  weekday: "short",
                  month: "short",
                  day: "numeric",
                  hour: "2-digit",
                  minute: "2-digit",
                })}
              </div>
              <div>Dr. {selectedSlot.doctor_name}</div>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Full Name</label>
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Ramesh Kumar"
                  className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Phone Number</label>
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+91 98765 43210"
                  className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-gray-900"
                />
              </div>
            </div>

            {error && (
              <p className="text-red-600 text-sm mt-4">{error}</p>
            )}

            <button
              onClick={handleBook}
              disabled={booking || !name || !phone}
              className="w-full mt-6 py-3 bg-gray-900 text-white rounded-xl font-semibold hover:bg-gray-800 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex items-center justify-center gap-2"
            >
              {booking ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Booking...
                </>
              ) : (
                "Confirm Booking"
              )}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
