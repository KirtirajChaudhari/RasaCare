import Link from "next/link";
import { ShieldCheck, Lock, Eye, Users, Trash2, Server, KeyRound, AlertCircle } from "lucide-react";

const sections = [
    {
        icon: Eye,
        title: "Data Collection",
        desc: "What we gather",
        points: [
            "Account information: email, name, credentials",
            "Clinical data: constitution type, conditions, prescriptions",
            "System usage: logins, feature access patterns",
            "Technical data: IP, browser, device info"
        ],
    },
    {
        icon: Users,
        title: "Data Usage",
        desc: "Why we use it",
        points: [
            "Generate diet prescriptions",
            "Maintain secure authentication",
            "Comply with HIPAA",
            "Improve system performance",
            "Prevent fraud and unauthorized access"
        ],
    },
    {
        icon: Lock,
        title: "Data Protection",
        desc: "How we secure it",
        points: [
            "Encrypted in transit and at rest",
            "Restricted access to practitioners",
            "Audit logs of all data access",
            "Encrypted database backups"
        ],
    },
    {
        icon: ShieldCheck,
        title: "HIPAA Compliance",
        desc: "Legal compliance",
        points: [
            "Designed to comply with HIPAA regulations",
            "Patient records treated as PHI",
            "No third-party data sharing without consent",
            "Breach notification within required timeframes"
        ],
    },
    {
        icon: Trash2,
        title: "Data Retention",
        desc: "How long we keep it",
        points: [
            "Retained while account is active",
            "Deletion available on request",
            "Secure purge within 30 days of deletion"
        ],
    },
    {
        icon: Server,
        title: "Third-Party Services",
        desc: "External tools we use",
        points: [
            "Supabase for auth and database",
            "All services HIPAA-compliant",
            "All maintain security standards"
        ],
    },
    {
        icon: KeyRound,
        title: "Your Rights",
        desc: "What you control",
        points: [
            "Access your personal data",
            "Correct inaccurate information",
            "Request account deletion",
            "Export data in standard formats",
            "Receive breach notifications"
        ],
    },
    {
        icon: AlertCircle,
        title: "Contact Us",
        desc: "Questions?",
        points: [
            "Email: privacy@rasacare.io"
        ],
    },
];

export default function PrivacyPolicy() {
    return (
        <main className="bg-white" style={{ background: "#FFFFFF" }}>
            {/* Header */}
            <div className="px-6 py-8 sm:px-10 lg:px-16" style={{ background: "#F5F5F5", borderBottom: "1px solid #CCCCCC" }}>
                <Link href="/" className="inline-block text-sm font-bold mb-6" style={{ color: "#1B7D3A" }}>
                    ← Back
                </Link>
                <div className="max-w-6xl mx-auto">
                    <h1 className="text-5xl font-bold mb-2" style={{ fontFamily: "'Courier Prime', monospace", color: "#1B7D3A" }}>
                        Privacy Policy
                    </h1>
                    <p style={{ color: "#666666" }}>How we handle your data</p>
                </div>
            </div>

            {/* Content */}
            <div className="px-6 py-16 sm:px-10 lg:px-16">
                <div className="max-w-6xl mx-auto">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-12">
                        {sections.map((section) => {
                            const Icon = section.icon;
                            return (
                                <div
                                    key={section.title}
                                    className="p-6 border rounded"
                                    style={{ borderColor: "#CCCCCC", background: "#FFFFFF" }}
                                >
                                    <div className="flex items-start gap-4 mb-4">
                                        <div className="p-3 rounded" style={{ background: "#E8F5F0" }}>
                                            <Icon size={24} style={{ color: "#1B7D3A" }} />
                                        </div>
                                        <div>
                                            <h2 className="text-lg font-bold" style={{ color: "#000000" }}>
                                                {section.title}
                                            </h2>
                                            <p className="text-xs" style={{ color: "#666666" }}>
                                                {section.desc}
                                            </p>
                                        </div>
                                    </div>
                                    <ul className="space-y-2">
                                        {section.points.map((point) => (
                                            <li key={point} className="text-sm flex items-start gap-2" style={{ color: "#333333" }}>
                                                <span style={{ color: "#1B7D3A", flexShrink: 0 }}>•</span>
                                                <span>{point}</span>
                                            </li>
                                        ))}
                                    </ul>
                                </div>
                            );
                        })}
                    </div>

                    {/* Summary Box */}
                    <div
                        className="p-8 rounded border"
                        style={{ borderColor: "#1B7D3A", background: "#F0FDF4" }}
                    >
                        <h3 className="font-bold mb-3" style={{ color: "#1B7D3A" }}>
                            Key Takeaway
                        </h3>
                        <p style={{ color: "#333333", lineHeight: "1.6" }}>
                            Your data is encrypted, protected, and only used for clinical decision support. You have full control over your information. Patient records are treated as Protected Health Information under HIPAA. Contact us anytime at privacy@rasacare.io.
                        </p>
                    </div>
                </div>
            </div>

            {/* Footer */}
            <div className="px-6 py-8 sm:px-10 lg:px-16" style={{ background: "#F5F5F5", borderTop: "1px solid #CCCCCC" }}>
                <div className="max-w-6xl mx-auto text-center text-sm" style={{ color: "#666666" }}>
                    <Link href="/terms" className="font-bold" style={{ color: "#1B7D3A" }}>
                        Terms of Service
                    </Link>
                </div>
            </div>
        </main>
    );
}
