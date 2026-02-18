"use client";

import { useState } from "react";
import { X, Link2 } from "lucide-react";

interface CreatePatientModalProps {
    isOpen: boolean;
    onClose: () => void;
    onSuccess: (patientCode: string) => Promise<void> | void;
}

export function CreatePatientModal({ isOpen, onClose, onSuccess }: CreatePatientModalProps) {
    const [patientCode, setPatientCode] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    if (!isOpen) return null;

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        const formattedCode = patientCode.trim().toUpperCase();
        if (!formattedCode.match(/^RC-\d{6}$/)) {
            setError("Enter a valid patient code (e.g., RC-482917)");
            return;
        }

        try {
            setLoading(true);
            await onSuccess(formattedCode);
            setPatientCode("");
            onClose();
        } catch (err: any) {
            setError(err.message || "Unable to link patient. Try again.");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-2xl w-full max-w-md p-6 relative shadow-2xl">
                <button onClick={onClose} className="absolute top-4 right-4 text-gray-400 hover:text-gray-600">
                    <X size={24} />
                </button>

                <h2 className="text-xl font-bold mb-2">Link patient via RC code</h2>
                <p className="text-sm text-gray-500 mb-6">
                    Enter the code your patient received during registration. Their private UUID remains hidden.
                </p>

                <form onSubmit={handleSubmit} className="space-y-5">
                    <div>
                        <label className="block text-sm font-medium text-gray-700">Patient code</label>
                        <input
                            type="text"
                            required
                            className="mt-1 block w-full rounded-xl border border-gray-300 px-4 py-3 text-sm shadow-sm focus:border-green-600 focus:outline-none focus:ring-2 focus:ring-green-100"
                            placeholder="RC-482917"
                            value={patientCode}
                            onChange={(e) => setPatientCode(e.target.value)}
                        />
                        <p className="mt-2 text-xs text-gray-500">
                            Patients find this inside their app. Codes are single-tenant and cannot be guessed.
                        </p>
                    </div>

                    <div className="rounded-xl border border-dashed border-gray-200 bg-gray-50 px-4 py-3 text-xs text-gray-600">
                        <p className="flex items-center gap-2">
                            <Link2 size={14} className="text-green-600" />
                            Doctor links patient → fills intake → assigns diet.
                        </p>
                    </div>

                    {error && (
                        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                            {error}
                        </div>
                    )}

                    <button
                        type="submit"
                        disabled={loading}
                        className="w-full rounded-xl bg-green-600 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-green-700 disabled:cursor-not-allowed disabled:opacity-70"
                    >
                        {loading ? "Linking patient..." : "Add patient"}
                    </button>
                </form>
            </div>
        </div>
    );
}
