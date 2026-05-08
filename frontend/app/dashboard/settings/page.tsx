"use client";

import { useEffect, useState } from "react";
import { Save, AlertCircle, CheckCircle, Smartphone, Loader2, Link2, ShieldCheck } from "lucide-react";
import { api, Provider } from "@/lib/api";

export default function SettingsPage() {
  const [provider, setProvider] = useState<Partial<Provider>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [provisioning, setProvisioning] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(
    null
  );

  useEffect(() => {
    async function fetchProvider() {
      try {
        const res = await api.get("/providers");
        if (res.data?.length > 0) {
          setProvider(res.data[0]);
        }
      } catch (err) {
        console.error("Failed to fetch provider", err);
      } finally {
        setLoading(false);
      }
    }
    fetchProvider();
  }, []);

  const handleChange = (field: string, value: string | boolean) => {
    setProvider((prev) => ({ ...prev, [field]: value }));
  };

  const handleSave = async () => {
    if (!provider.id) return;
    setSaving(true);
    setMessage(null);
    try {
      await api.put(`/providers/${provider.id}`, provider);
      setMessage({ type: "success", text: "Settings saved successfully" });
    } catch (err) {
      setMessage({ type: "error", text: "Failed to save settings" });
    } finally {
      setSaving(false);
      setTimeout(() => setMessage(null), 3000);
    }
  };

  const handleProvisionWABA = async () => {
    if (!provider.id) return;
    setProvisioning(true);
    setMessage(null);
    try {
      const res = await api.post(`/providers/${provider.id}/provision-waba`);
      setProvider((prev) => ({
        ...prev,
        whatsapp_business_account_id: res.data.waba_id || prev.whatsapp_business_account_id,
        whatsapp_phone_number_id: res.data.phone_number_id || prev.whatsapp_phone_number_id,
      }));
      setMessage({ type: "success", text: res.data.message || "WABA provisioning initiated" });
    } catch (err: any) {
      setMessage({ type: "error", text: err.response?.data?.detail || "WABA provisioning failed" });
    } finally {
      setProvisioning(false);
      setTimeout(() => setMessage(null), 5000);
    }
  };

  const hasWaba = Boolean(
    provider.whatsapp_business_account_id &&
      provider.whatsapp_business_account_id !== "" &&
      provider.whatsapp_business_account_id !== "sandbox"
  );

  if (loading) {
    return (
      <div className="p-8">
        <div className="text-gray-500">Loading...</div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-3xl">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-500 mt-1">Manage clinic profile and preferences</p>
      </div>

      {message && (
        <div
          className={`mb-6 p-4 rounded-lg flex items-center gap-2 ${
            message.type === "success"
              ? "bg-green-50 text-green-800"
              : "bg-red-50 text-red-800"
          }`}
        >
          {message.type === "success" ? (
            <CheckCircle className="w-4 h-4" />
          ) : (
            <AlertCircle className="w-4 h-4" />
          )}
          {message.text}
        </div>
      )}

      {/* WABA Setup Card */}
      <div className="bg-white rounded-lg shadow mb-6">
        <div className="p-6 border-b border-gray-100">
          <div className="flex items-center gap-2">
            <Smartphone className="w-5 h-5 text-gray-700" />
            <h2 className="text-lg font-semibold text-gray-900">WhatsApp Business Account</h2>
          </div>
        </div>

        <div className="p-6">
          {hasWaba ? (
            <div className="space-y-4">
              <div className="flex items-center gap-2 text-green-700 bg-green-50 px-4 py-3 rounded-lg">
                <ShieldCheck className="w-5 h-5" />
                <span className="text-sm font-medium">WhatsApp Business Account connected</span>
              </div>
              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="text-gray-500">WABA ID</span>
                  <p className="font-mono text-gray-900">{provider.whatsapp_business_account_id}</p>
                </div>
                <div>
                  <span className="text-gray-500">Phone Number ID</span>
                  <p className="font-mono text-gray-900">{provider.whatsapp_phone_number_id}</p>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <p className="text-sm text-gray-600">
                Connect your WhatsApp Business Account to start sending messages to patients.
                HealthLine will guide you through the Meta Business verification process.
              </p>

              <div className="bg-gray-50 rounded-lg p-4 space-y-3">
                <div className="flex items-start gap-3">
                  <span className="flex-shrink-0 w-6 h-6 rounded-full bg-gray-900 text-white text-xs flex items-center justify-center">1</span>
                  <div className="text-sm">
                    <p className="font-medium text-gray-900">Verify your business on Meta</p>
                    <p className="text-gray-500">Complete KYC with your GSTIN and business address.</p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <span className="flex-shrink-0 w-6 h-6 rounded-full bg-gray-900 text-white text-xs flex items-center justify-center">2</span>
                  <div className="text-sm">
                    <p className="font-medium text-gray-900">Create WhatsApp Business Account</p>
                    <p className="text-gray-500">HealthLine will create and link the WABA for you.</p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <span className="flex-shrink-0 w-6 h-6 rounded-full bg-gray-900 text-white text-xs flex items-center justify-center">3</span>
                  <div className="text-sm">
                    <p className="font-medium text-gray-900">Verify your phone number</p>
                    <p className="text-gray-500">Enter the OTP sent to your clinic phone.</p>
                  </div>
                </div>
              </div>

              <button
                onClick={handleProvisionWABA}
                disabled={provisioning}
                className="flex items-center gap-2 bg-gray-900 text-white px-4 py-2.5 rounded-lg text-sm font-medium hover:bg-gray-800 disabled:opacity-50 transition-colors"
              >
                {provisioning ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Connecting...
                  </>
                ) : (
                  <>
                    <Link2 className="w-4 h-4" />
                    Connect WhatsApp Business Account
                  </>
                )}
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="bg-white rounded-lg shadow">
        <div className="p-6 border-b border-gray-100">
          <h2 className="text-lg font-semibold text-gray-900">Clinic Information</h2>
        </div>

        <div className="p-6 space-y-6">
          <div className="grid grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Clinic Name</label>
              <input
                type="text"
                value={provider.name || ""}
                onChange={(e) => handleChange("name", e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Specialty</label>
              <input
                type="text"
                value={(provider as any).specialty || ""}
                onChange={(e) => handleChange("specialty", e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Phone Number</label>
              <input
                type="tel"
                value={provider.phone || ""}
                onChange={(e) => handleChange("phone", e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <input
                type="email"
                value={provider.email || ""}
                onChange={(e) => handleChange("email", e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Address</label>
            <textarea
              value={provider.address || ""}
              onChange={(e) => handleChange("address", e.target.value)}
              rows={3}
              className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div className="grid grid-cols-3 gap-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">City</label>
              <input
                type="text"
                value={provider.city || ""}
                onChange={(e) => handleChange("city", e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">State</label>
              <input
                type="text"
                value={provider.state || ""}
                onChange={(e) => handleChange("state", e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Pincode</label>
              <input
                type="text"
                value={provider.pincode || ""}
                onChange={(e) => handleChange("pincode", e.target.value)}
                className="w-full px-3 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          </div>
        </div>

        <div className="p-6 border-t border-gray-100 flex justify-end">
          <button
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-2 bg-gray-900 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-gray-800 disabled:opacity-50"
          >
            <Save className="w-4 h-4" />
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </div>
      </div>
    </div>
  );
}
