"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/lib/api";
import { RasaCareLogo } from "@/components/shared/RasaCareLogo";
import { Copy, Check, ArrowRight } from "lucide-react";

export default function CompleteProfilePage() {
    const router = useRouter();
    const { user, role, patientCode } = useAuth();
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [copied, setCopied] = useState(false);
    const [formData, setFormData] = useState<any>({});
    const [completionPercent, setCompletionPercent] = useState(0);

    // Patient fields
    const [name, setName] = useState("");
    const [phone, setPhone] = useState("");
    const [dob, setDob] = useState("");
    const [gender, setGender] = useState("");
    const [prakriti, setPrakriti] = useState("");
    const [vikriti, setVikriti] = useState("");

    // Doctor fields
    const [doctorName, setDoctorName] = useState("");
    const [clinicName, setClinicName] = useState("");
    const [ugDegree, setUgDegree] = useState("");
    const [pgDegree, setPgDegree] = useState("");
    const [registrationNumber, setRegistrationNumber] = useState("");

    useEffect(() => {
        if (!user) {
            router.push("/login");
            return;
        }
        if (!role) {
            router.push("/");
            return;
        }
    }, [user, role, router]);

    // Calculate completion % based on role
    useEffect(() => {
        if (role === "patient") {
            const fields = [name, phone, dob, gender, prakriti];
            const filled = fields.filter((f) => f?.trim()).length;
            setCompletionPercent(Math.round((filled / fields.length) * 100));
        } else if (role === "doctor") {
            const fields = [doctorName, clinicName, ugDegree];
            const filled = fields.filter((f) => f?.trim()).length;
            setCompletionPercent(Math.round((filled / fields.length) * 100));
        }
    }, [name, phone, dob, gender, prakriti, doctorName, clinicName, ugDegree, role]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError("");
        setLoading(true);

        try {
            if (role === "patient") {
                if (!name.trim() || !phone.trim() || !dob || !gender) {
                    throw new Error("Name, phone, DOB, and gender are required");
                }

                await api.syncPatientProfile({
                    name: name.trim(),
                    phone: phone.trim(),
                    patient_code: patientCode || "",
                    dob,
                    gender,
                });
            } else if (role === "doctor") {
                if (!doctorName.trim() || !clinicName.trim() || !ugDegree) {
                    throw new Error("Name, clinic, and degree are required");
                }

                // Would need backend endpoint to update doctor profile
                // For now, just validate and proceed
            }

            router.replace(role === "doctor" ? "/doctor/dashboard" : "/patient/dashboard");
        } catch (err: any) {
            setError(err.message || "Failed to complete profile");
        } finally {
            setLoading(false);
        }
    };

    const copyRcCode = () => {
        if (patientCode) {
            navigator.clipboard.writeText(patientCode);
            setCopied(true);
            setTimeout(() => setCopied(false), 2000);
        }
    };

    return (
        <div className="bg-white min-h-screen flex flex-col" style={{ background: "#FFFFFF" }}>
            {/* Header */}
            <div className="px-6 py-6 border-b sm:px-10 lg:px-16" style={{ borderColor: "#E5E7EB" }}>
                <div className="flex items-center gap-2">
                    <RasaCareLogo size="md" onDark={false} showTagline={false} />
                </div>
            </div>

            {/* Main */}
            <div className="flex-1 flex items-center justify-center px-6 py-12 sm:px-10 lg:px-16">
                <div className="w-full max-w-2xl">
                    {/* Header */}
                    <div className="mb-8">
                        <h1
                            className="text-4xl font-bold mb-2 tracking-tight"
                            style={{ fontFamily: "'Courier Prime', monospace", color: "#000000" }}
                        >
                            Complete Your Profile
                        </h1>
                        <p style={{ color: "#4B5563", fontSize: "15px" }}>
                            Help us know you better. This information helps us provide better care recommendations.
                        </p>
                    </div>

                    {/* Completion Bar */}
                    <div className="mb-8 p-4 rounded" style={{ background: "#F5F5F5" }}>
                        <div className="flex items-center justify-between mb-2">
                            <span className="text-sm font-semibold" style={{ color: "#000000" }}>
                                Profile Completion
                            </span>
                            <span className="text-sm font-bold" style={{ color: "#1B7D3A" }}>
                                {completionPercent}%
                            </span>
                        </div>
                        <div className="w-full h-2 bg-gray-200 rounded-full overflow-hidden">
                            <div
                                className="h-full transition-all"
                                style={{
                                    width: `${completionPercent}%`,
                                    background: "#1B7D3A",
                                }}
                            />
                        </div>
                    </div>

                    {/* RC Code Popup (Patients Only) */}
                    {role === "patient" && patientCode && (
                        <div className="mb-8 p-4 border rounded" style={{ borderColor: "#D97706", background: "#FFFBF0" }}>
                            <p className="text-sm font-semibold mb-3" style={{ color: "#000000" }}>
                                Your Patient Code
                            </p>
                            <div className="flex items-center gap-2">
                                <code
                                    className="flex-1 p-3 rounded font-mono font-bold text-lg"
                                    style={{ background: "#FFFFFF", color: "#1B7D3A", borderColor: "#D97706", border: "1px solid" }}
                                >
                                    {patientCode}
                                </code>
                                <button
                                    type="button"
                                    onClick={copyRcCode}
                                    className="p-3 rounded transition-colors"
                                    style={{
                                        background: "#1B7D3A",
                                        color: "#FFFFFF",
                                        cursor: "pointer",
                                    }}
                                >
                                    {copied ? <Check size={20} /> : <Copy size={20} />}
                                </button>
                            </div>
                            <p className="text-xs mt-3" style={{ color: "#4B5563" }}>
                                Share this code with your doctor to link your account. Keep it safe!
                            </p>
                        </div>
                    )}

                    {/* Form */}
                    <form className="space-y-4" onSubmit={handleSubmit}>
                        {role === "patient" ? (
                            <>
                                {/* Patient Form */}
                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Full Name *
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        placeholder="Your full name"
                                        value={name}
                                        onChange={(e) => setName(e.target.value)}
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Phone Number *
                                    </label>
                                    <input
                                        type="tel"
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        placeholder="+91 XXXXX XXXXX"
                                        value={phone}
                                        onChange={(e) => setPhone(e.target.value)}
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Date of Birth *
                                    </label>
                                    <input
                                        type="date"
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        value={dob}
                                        onChange={(e) => setDob(e.target.value)}
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Gender *
                                    </label>
                                    <select
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        value={gender}
                                        onChange={(e) => setGender(e.target.value)}
                                    >
                                        <option value="">Select gender</option>
                                        <option value="Male">Male</option>
                                        <option value="Female">Female</option>
                                        <option value="Other">Other</option>
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Prakriti (Constitution) *
                                    </label>
                                    <select
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        value={prakriti}
                                        onChange={(e) => setPrakriti(e.target.value)}
                                    >
                                        <option value="">Select Prakriti</option>
                                        <option value="Vata">Vata</option>
                                        <option value="Pitta">Pitta</option>
                                        <option value="Kapha">Kapha</option>
                                        <option value="Vata-Pitta">Vata-Pitta</option>
                                        <option value="Pitta-Kapha">Pitta-Kapha</option>
                                        <option value="Vata-Kapha">Vata-Kapha</option>
                                        <option value="Tridoshic">Tridoshic</option>
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Vikriti (Current Imbalance)
                                    </label>
                                    <input
                                        type="text"
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        placeholder="e.g. Pitta aggravation"
                                        value={vikriti}
                                        onChange={(e) => setVikriti(e.target.value)}
                                    />
                                </div>
                            </>
                        ) : (
                            <>
                                {/* Doctor Form */}
                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Full Name *
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        placeholder="Your full name"
                                        value={doctorName}
                                        onChange={(e) => setDoctorName(e.target.value)}
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Clinic Name *
                                    </label>
                                    <input
                                        type="text"
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        placeholder="Your clinic name"
                                        value={clinicName}
                                        onChange={(e) => setClinicName(e.target.value)}
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        UG Degree *
                                    </label>
                                    <select
                                        required
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        value={ugDegree}
                                        onChange={(e) => setUgDegree(e.target.value)}
                                    >
                                        <option value="">Select degree</option>
                                        <option value="BAMS">BAMS (Ayurveda)</option>
                                        <option value="MBBS">MBBS</option>
                                        <option value="BHMS">BHMS (Homeopathy)</option>
                                        <option value="BUMS">BUMS (Unani)</option>
                                        <option value="BDS">BDS (Dentistry)</option>
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        PG Degree
                                    </label>
                                    <input
                                        type="text"
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        placeholder="e.g. MD, MS, DNB"
                                        value={pgDegree}
                                        onChange={(e) => setPgDegree(e.target.value)}
                                    />
                                </div>

                                <div>
                                    <label className="block text-sm font-semibold mb-2" style={{ color: "#000000" }}>
                                        Registration Number
                                    </label>
                                    <input
                                        type="text"
                                        className="w-full h-11 px-3 border rounded focus:outline-none"
                                        style={{ borderColor: "#E5E7EB", color: "#000000" }}
                                        placeholder="Medical registration number"
                                        value={registrationNumber}
                                        onChange={(e) => setRegistrationNumber(e.target.value)}
                                    />
                                </div>
                            </>
                        )}

                        {error && (
                            <div className="p-3 border text-sm rounded" style={{ borderColor: "#FCA5A5", background: "#FEF2F2", color: "#DC2626" }}>
                                {error}
                            </div>
                        )}

                        <button
                            type="submit"
                            disabled={loading || completionPercent < 60}
                            className="w-full h-11 font-semibold border rounded flex items-center justify-center gap-2 transition-colors mt-6"
                            style={{
                                background: completionPercent < 60 ? "#CCCCCC" : loading ? "#A5A5A5" : "#1B7D3A",
                                color: "#FFFFFF",
                                borderColor: "#1B7D3A",
                                cursor: completionPercent < 60 || loading ? "not-allowed" : "pointer",
                            }}
                        >
                            {loading ? "Saving..." : "Continue to Dashboard"}
                            {!loading && <ArrowRight size={16} />}
                        </button>
                        {completionPercent < 60 && (
                            <p className="text-xs text-center" style={{ color: "#4B5563" }}>
                                Complete at least 60% to continue
                            </p>
                        )}
                    </form>
                </div>
            </div>
        </div>
    );
}
