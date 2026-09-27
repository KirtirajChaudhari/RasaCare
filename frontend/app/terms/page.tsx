import Link from "next/link";

const sections = [
    {
        step: "1",
        title: "Acceptance & Use",
        items: [
            "By using RasaCare, you agree to these Terms",
            "Licensed practitioners only",
            "Maintain appropriate credentials"
        ],
    },
    {
        step: "2",
        title: "Clinical Responsibility",
        items: [
            "RasaCare is decision support, not replacement for judgment",
            "Practitioners fully responsible for clinical decisions",
            "Always verify recommendations before prescribing",
            "You bear responsibility for patient outcomes"
        ],
    },
    {
        step: "3",
        title: "Data Handling",
        items: [
            "Obtain patient consent before data entry",
            "Maintain confidentiality",
            "Ensure accuracy of entered data",
            "Comply with privacy regulations",
            "Notify patients of breaches"
        ],
    },
    {
        step: "4",
        title: "Prohibited Actions",
        items: [
            "Do not share credentials",
            "Do not access unauthorized records",
            "Do not reverse-engineer the system",
            "Do not use for non-clinical purposes",
            "Do not interfere with operations"
        ],
    },
    {
        step: "5",
        title: "Account Security",
        items: [
            "You are responsible for credential confidentiality",
            "Report unauthorized access immediately",
            "All activity is logged",
            "Suspicious activity triggers suspension"
        ],
    },
    {
        step: "6",
        title: "Service & Liability",
        items: [
            "Service provided 'as is' with no 100% uptime guarantee",
            "We maintain encrypted backups",
            "We not liable for patient outcomes, data loss, or interruptions",
            "You bear full responsibility for clinical decisions"
        ],
    },
];

export default function TermsOfService() {
    return (
        <main className="bg-white" style={{ background: "#FFFFFF" }}>
            {/* Header */}
            <div className="px-6 py-8 sm:px-10 lg:px-16 border-b" style={{ borderColor: "#CCCCCC", background: "#FFFFFF" }}>
                <Link href="/" className="inline-block text-sm font-bold mb-6" style={{ color: "#1B7D3A" }}>
                    ← Back
                </Link>
                <h1 className="text-5xl font-bold mb-2" style={{ fontFamily: "'Courier Prime', monospace", color: "#000000" }}>
                    Terms of Service
                </h1>
                <p style={{ color: "#666666" }}>What you need to know</p>
            </div>

            {/* Timeline Content */}
            <div className="px-6 py-16 sm:px-10 lg:px-16">
                <div className="max-w-3xl mx-auto">
                    {/* Timeline */}
                    <div className="space-y-8">
                        {sections.map((section, idx) => (
                            <div key={section.step} className="relative pb-8">
                                {/* Timeline line */}
                                {idx !== sections.length - 1 && (
                                    <div
                                        className="absolute left-6 top-16 w-0.5 h-12"
                                        style={{ background: "#CCCCCC" }}
                                    />
                                )}

                                {/* Step content */}
                                <div className="flex gap-6">
                                    {/* Step circle */}
                                    <div
                                        className="w-12 h-12 flex items-center justify-center font-bold rounded-full flex-shrink-0 text-sm"
                                        style={{
                                            background: "#1B7D3A",
                                            color: "#FFFFFF",
                                        }}
                                    >
                                        {section.step}
                                    </div>

                                    {/* Content */}
                                    <div className="flex-1 pt-1">
                                        <h2 className="text-xl font-bold mb-4" style={{ color: "#000000" }}>
                                            {section.title}
                                        </h2>
                                        <ul className="space-y-2">
                                            {section.items.map((item) => (
                                                <li
                                                    key={item}
                                                    className="text-sm flex items-start gap-2"
                                                    style={{ color: "#333333", lineHeight: "1.6" }}
                                                >
                                                    <span style={{ color: "#1B7D3A", flexShrink: 0 }}>→</span>
                                                    <span>{item}</span>
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                </div>
                            </div>
                        ))}
                    </div>

                    {/* Disclaimer Box */}
                    <div
                        className="mt-12 p-6 border-l-4 rounded"
                        style={{
                            borderLeftColor: "#D97706",
                            background: "#FFFBF0",
                            borderTopColor: "#E5E0D8",
                            borderBottomColor: "#E5E0D8",
                            borderRightColor: "#E5E0D8",
                        }}
                    >
                        <h3 className="font-bold mb-2" style={{ color: "#000000" }}>
                            Important
                        </h3>
                        <p style={{ color: "#333333", lineHeight: "1.6", fontSize: "14px" }}>
                            These terms clarify that practitioners retain full responsibility for clinical decisions. RasaCare is a tool to support decision-making, not replace professional judgment. By using this system, you acknowledge and accept these responsibilities.
                        </p>
                        <p style={{ color: "#333333", lineHeight: "1.6", fontSize: "14px", marginTop: "12px" }}>
                            Questions: legal@rasacare.io
                        </p>
                    </div>
                </div>
            </div>

            {/* Footer */}
            <div className="px-6 py-8 sm:px-10 lg:px-16" style={{ background: "#F5F5F5", borderTop: "1px solid #CCCCCC" }}>
                <div className="max-w-3xl mx-auto text-center text-sm" style={{ color: "#666666" }}>
                    <Link href="/privacy" className="font-bold" style={{ color: "#1B7D3A" }}>
                        Privacy Policy
                    </Link>
                </div>
            </div>
        </main>
    );
}
