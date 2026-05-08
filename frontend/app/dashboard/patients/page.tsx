"use client";

import { useEffect, useState } from "react";
import { Search, Phone, Mail, MapPin, AlertCircle, ChevronRight, Users } from "lucide-react";
import { api, Patient } from "@/lib/api";

export default function PatientsPage() {
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedPatient, setSelectedPatient] = useState<Patient | null>(null);

  useEffect(() => {
    async function fetchPatients() {
      try {
        const res = await api.get("/patients");
        setPatients(res.data);
      } catch (err) {
        console.error("Failed to fetch patients", err);
      } finally {
        setLoading(false);
      }
    }
    fetchPatients();
  }, []);

  const filteredPatients = patients.filter((p) => {
    const q = searchQuery.toLowerCase();
    return (
      !searchQuery ||
      p.name?.toLowerCase().includes(q) ||
      p.phone?.includes(q) ||
      p.email?.toLowerCase().includes(q) ||
      p.city?.toLowerCase().includes(q)
    );
  });

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">Patients</h1>
        <p className="text-gray-500 mt-1">View patient records and health wallets</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-1">
          <div className="bg-white rounded-lg shadow">
            <div className="p-4 border-b border-gray-100">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  type="text"
                  placeholder="Search patients..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 border border-gray-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
            </div>

            {loading ? (
              <div className="p-8 text-center text-gray-500">Loading...</div>
            ) : filteredPatients.length === 0 ? (
              <div className="p-8 text-center text-gray-500 flex items-center justify-center gap-2">
                <AlertCircle className="w-5 h-5" />
                No patients found
              </div>
            ) : (
              <div className="divide-y divide-gray-100 max-h-[600px] overflow-y-auto">
                {filteredPatients.map((patient) => (
                  <button
                    key={patient.id}
                    onClick={() => setSelectedPatient(patient)}
                    className={`w-full text-left p-4 flex items-center justify-between hover:bg-gray-50 transition-colors ${
                      selectedPatient?.id === patient.id ? "bg-blue-50" : ""
                    }`}
                  >
                    <div>
                      <p className="font-medium text-gray-900">{patient.name}</p>
                      <p className="text-sm text-gray-500">{patient.phone}</p>
                    </div>
                    <ChevronRight className="w-4 h-4 text-gray-400" />
                  </button>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-2">
          {selectedPatient ? (
            <div className="bg-white rounded-lg shadow">
              <div className="p-6 border-b border-gray-100">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-xl font-bold text-gray-900">
                      {selectedPatient.name}
                    </h2>
                    <div className="flex items-center gap-4 mt-2 text-sm text-gray-500">
                      <span className="flex items-center gap-1">
                        <Phone className="w-3 h-3" />
                        {selectedPatient.phone}
                      </span>
                      {selectedPatient.email && (
                        <span className="flex items-center gap-1">
                          <Mail className="w-3 h-3" />
                          {selectedPatient.email}
                        </span>
                      )}
                    </div>
                  </div>
                  {selectedPatient.is_pro && (
                    <span className="px-3 py-1 bg-purple-100 text-purple-800 rounded-full text-xs font-medium">
                      PRO
                    </span>
                  )}
                </div>
              </div>

              <div className="p-6 grid grid-cols-2 gap-6">
                <div>
                  <h3 className="text-sm font-medium text-gray-500 uppercase mb-3">
                    Demographics
                  </h3>
                  <dl className="space-y-2">
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Date of Birth</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.date_of_birth || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Gender</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.gender || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Blood Group</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.blood_group || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Language</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.language || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Height</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.height_cm
                          ? `${selectedPatient.height_cm} cm`
                          : "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Weight</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.weight_kg
                          ? `${selectedPatient.weight_kg} kg`
                          : "—"}
                      </dd>
                    </div>
                  </dl>
                </div>

                <div>
                  <h3 className="text-sm font-medium text-gray-500 uppercase mb-3">
                    Location
                  </h3>
                  <dl className="space-y-2">
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Address</dt>
                      <dd className="text-sm text-gray-900 text-right">
                        {selectedPatient.address || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">City</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.city || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">State</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.state || "—"}
                      </dd>
                    </div>
                    <div className="flex justify-between">
                      <dt className="text-sm text-gray-500">Pincode</dt>
                      <dd className="text-sm text-gray-900">
                        {selectedPatient.pincode || "—"}
                      </dd>
                    </div>
                  </dl>
                </div>
              </div>

              <div className="p-6 border-t border-gray-100">
                <h3 className="text-sm font-medium text-gray-500 uppercase mb-3">
                  Health Information
                </h3>
                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <p className="text-sm font-medium text-gray-700 mb-1">Allergies</p>
                    {selectedPatient.allergies?.length > 0 ? (
                      <div className="flex flex-wrap gap-1">
                        {selectedPatient.allergies.map((a) => (
                          <span
                            key={a}
                            className="px-2 py-1 bg-red-50 text-red-700 rounded text-xs"
                          >
                            {a}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-500">None reported</p>
                    )}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-700 mb-1">
                      Chronic Conditions
                    </p>
                    {selectedPatient.chronic_conditions?.length > 0 ? (
                      <div className="flex flex-wrap gap-1">
                        {selectedPatient.chronic_conditions.map((c) => (
                          <span
                            key={c}
                            className="px-2 py-1 bg-yellow-50 text-yellow-700 rounded text-xs"
                          >
                            {c}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-500">None reported</p>
                    )}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-700 mb-1">
                      Current Medications
                    </p>
                    {selectedPatient.current_medications?.length > 0 ? (
                      <div className="flex flex-wrap gap-1">
                        {selectedPatient.current_medications.map((m) => (
                          <span
                            key={m}
                            className="px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs"
                          >
                            {m}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-500">None reported</p>
                    )}
                  </div>
                  <div>
                    <p className="text-sm font-medium text-gray-700 mb-1">
                      Emergency Contacts
                    </p>
                    {selectedPatient.emergency_contacts?.length > 0 ? (
                      <div className="space-y-1">
                        {selectedPatient.emergency_contacts.map((ec, i) => (
                          <div key={i} className="text-sm text-gray-700">
                            {ec.name} ({ec.relation}) — {ec.phone}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-gray-500">None reported</p>
                    )}
                  </div>
                </div>
              </div>

              <div className="p-6 border-t border-gray-100">
                <div className="flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-gray-400" />
                  <span className="text-sm text-gray-500">
                    Consent granted: {" "}
                    <span
                      className={
                        selectedPatient.consent_granted
                          ? "text-green-600 font-medium"
                          : "text-red-600 font-medium"
                      }
                    >
                      {selectedPatient.consent_granted ? "Yes" : "No"}
                    </span>
                  </span>
                </div>
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-lg shadow p-12 text-center">
              <Users className="w-12 h-12 text-gray-300 mx-auto mb-4" />
              <p className="text-gray-500">
                Select a patient to view their health wallet
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
