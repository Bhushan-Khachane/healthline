"use client";

import { useEffect, useState } from "react";
import { Phone, Mail, MapPin, AlertTriangle, Pill, Heart, User } from "lucide-react";
import { api, Patient } from "@/lib/api";

interface PatientCardProps {
  patientId?: string;
}

export default function PatientCard({ patientId }: PatientCardProps) {
  const [patient, setPatient] = useState<Patient | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchPatient() {
      if (!patientId) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.get(`/patients/${patientId}`);
        setPatient(res.data);
      } catch (err) {
        console.error("Failed to fetch patient", err);
      } finally {
        setLoading(false);
      }
    }
    fetchPatient();
  }, [patientId]);

  if (loading) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="text-gray-500">Loading...</div>
      </div>
    );
  }

  if (!patient) {
    return (
      <div className="bg-white rounded-lg shadow p-6 text-center">
        <User className="w-12 h-12 text-gray-300 mx-auto mb-3" />
        <p className="text-gray-500">Select a patient to view details</p>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="p-6 border-b border-gray-100">
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center">
              <User className="w-8 h-8 text-gray-500" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-gray-900">{patient.name}</h2>
              <div className="flex items-center gap-4 mt-1 text-sm text-gray-500">
                <span className="flex items-center gap-1">
                  <Phone className="w-3 h-3" />
                  {patient.phone}
                </span>
                {patient.email && (
                  <span className="flex items-center gap-1">
                    <Mail className="w-3 h-3" />
                    {patient.email}
                  </span>
                )}
              </div>
            </div>
          </div>
          {patient.is_pro && (
            <span className="px-3 py-1 bg-purple-100 text-purple-800 rounded-full text-xs font-medium">
              PRO
            </span>
          )}
        </div>
      </div>

      <div className="p-6 grid grid-cols-2 gap-6">
        <div>
          <h3 className="text-sm font-medium text-gray-500 uppercase mb-3">Health Profile</h3>
          <dl className="space-y-2">
            <div className="flex justify-between">
              <dt className="text-sm text-gray-500">Blood Group</dt>
              <dd className="text-sm text-gray-900 font-medium">{patient.blood_group || "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-sm text-gray-500">Gender</dt>
              <dd className="text-sm text-gray-900">{patient.gender || "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-sm text-gray-500">Height</dt>
              <dd className="text-sm text-gray-900">{patient.height_cm ? `${patient.height_cm} cm` : "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-sm text-gray-500">Weight</dt>
              <dd className="text-sm text-gray-900">{patient.weight_kg ? `${patient.weight_kg} kg` : "—"}</dd>
            </div>
          </dl>
        </div>

        <div>
          <h3 className="text-sm font-medium text-gray-500 uppercase mb-3">Location</h3>
          <div className="flex items-start gap-2 text-sm text-gray-700">
            <MapPin className="w-4 h-4 text-gray-400 mt-0.5" />
            <div>
              {patient.address || "—"}
              <br />
              {patient.city}, {patient.state} {patient.pincode}
            </div>
          </div>
        </div>
      </div>

      <div className="p-6 border-t border-gray-100">
        <h3 className="text-sm font-medium text-gray-500 uppercase mb-3">Medical Information</h3>
        <div className="grid grid-cols-3 gap-4">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <AlertTriangle className="w-4 h-4 text-red-500" />
              <span className="text-sm font-medium text-gray-700">Allergies</span>
            </div>
            {patient.allergies?.length > 0 ? (
              <div className="flex flex-wrap gap-1">
                {patient.allergies.map((a) => (
                  <span key={a} className="px-2 py-1 bg-red-50 text-red-700 rounded text-xs">{a}</span>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">None reported</p>
            )}
          </div>
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Heart className="w-4 h-4 text-yellow-500" />
              <span className="text-sm font-medium text-gray-700">Conditions</span>
            </div>
            {patient.chronic_conditions?.length > 0 ? (
              <div className="flex flex-wrap gap-1">
                {patient.chronic_conditions.map((c) => (
                  <span key={c} className="px-2 py-1 bg-yellow-50 text-yellow-700 rounded text-xs">{c}</span>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">None reported</p>
            )}
          </div>
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Pill className="w-4 h-4 text-blue-500" />
              <span className="text-sm font-medium text-gray-700">Medications</span>
            </div>
            {patient.current_medications?.length > 0 ? (
              <div className="flex flex-wrap gap-1">
                {patient.current_medications.map((m) => (
                  <span key={m} className="px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs">{m}</span>
                ))}
              </div>
            ) : (
              <p className="text-sm text-gray-500">None reported</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
