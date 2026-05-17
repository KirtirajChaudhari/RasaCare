import { Mail, Phone, MapPin, HelpCircle, ChevronDown, ChevronUp, Book } from "lucide-react";

export default function ContactPage() {
    return (
        <div className="p-8 max-w-4xl mx-auto space-y-10">
            <div className="text-center">
                <h1 className="text-3xl font-bold text-gray-900 mb-2">Contact &amp; Help</h1>
                <p className="text-gray-500">Need help? Find answers below or reach out to our support team.</p>
            </div>

            {/* Contact Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200 flex flex-col items-center text-center gap-3">
                    <div className="p-3 bg-green-50 rounded-full text-green-600">
                        <Mail size={24} />
                    </div>
                    <h3 className="font-semibold text-gray-900">Email</h3>
                    <a href="mailto:support@rasacare.com" className="text-green-600 hover:underline text-sm">
                        support@rasacare.com
                    </a>
                </div>
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200 flex flex-col items-center text-center gap-3">
                    <div className="p-3 bg-blue-50 rounded-full text-blue-600">
                        <Phone size={24} />
                    </div>
                    <h3 className="font-semibold text-gray-900">Phone</h3>
                    <p className="text-sm text-gray-500">+91 98765 43210</p>
                </div>
                <div className="bg-white p-6 rounded-xl shadow-sm border border-gray-200 flex flex-col items-center text-center gap-3">
                    <div className="p-3 bg-yellow-50 rounded-full text-yellow-600">
                        <MapPin size={24} />
                    </div>
                    <h3 className="font-semibold text-gray-900">Address</h3>
                    <p className="text-sm text-gray-500">Ayurvedic Research Centre, Pune, MH 411001</p>
                </div>
            </div>

            {/* FAQ */}
            <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-6">
                <div className="flex items-center gap-3">
                    <HelpCircle className="text-green-600" size={24} />
                    <h2 className="text-xl font-semibold text-gray-900">Frequently Asked Questions</h2>
                </div>
                <div className="divide-y divide-gray-100">
                    {[
                        {
                            q: "How do I get my Prakriti assessed?",
                            a: "Your doctor will use our ML-powered questionnaire during consultation. You can also self-assess via the Patient Portal.",
                        },
                        {
                            q: "How is my diet plan generated?",
                            a: "RasaCare uses Ayurvedic principles — your dosha, agni type, allergies, and conditions — to generate a personalized meal plan reviewed by your doctor.",
                        },
                        {
                            q: "What is a Patient Code?",
                            a: "It is a unique code (e.g. RC-XXXX) assigned when you register. Share it with your doctor so they can link your profile.",
                        },
                        {
                            q: "Can I edit my prescribed diet?",
                            a: "Patients cannot edit prescriptions. Only your doctor can modify the plan. You can log adherence and notes under the Log Adherence page.",
                        },
                        {
                            q: "How do I download a PDF of my prescription?",
                            a: "Go to My Prescriptions, click the download icon next to any prescription. A PDF will be generated and opened in a new tab.",
                        },
                    ].map(({ q, a }, i) => (
                        <details key={i} className="py-3 group">
                            <summary className="cursor-pointer list-none font-medium text-gray-800 group-open:text-green-700 flex items-center gap-2 [&::-webkit-details-marker]:hidden">
                                <ChevronDown size={16} className="text-gray-400 group-open:hidden flex-shrink-0" />
                                <ChevronUp size={16} className="hidden text-green-600 group-open:block flex-shrink-0" />
                                {q}
                            </summary>
                            <p className="mt-2 text-sm text-gray-600 pl-6">{a}</p>
                        </details>
                    ))}
                </div>
            </div>

            {/* About */}
            <div className="bg-green-50 rounded-xl border border-green-100 p-6 flex items-start gap-4">
                <Book className="text-green-700 flex-shrink-0 mt-1" size={24} />
                <div>
                    <h3 className="font-semibold text-green-900 mb-1">About RasaCare</h3>
                    <p className="text-sm text-green-800">
                        RasaCare is an Ayurveda-integrated clinical decision support system combining traditional wisdom with modern ML. It helps practitioners generate personalized, dosha-aware diet plans, validated by knowledge graphs and Viruddha Ahara checks.
                    </p>
                </div>
            </div>
        </div>
    );
}
