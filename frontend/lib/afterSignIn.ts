// Next page after a provider sign-in, decided by what the API says about the account.
export function afterSignIn(grant: { role?: string; patient_code?: string | null }) {
    if (grant.role?.toUpperCase() === "DOCTOR") return "/doctor/dashboard";
    return grant.patient_code ? "/patient/dashboard" : "/auth/complete-profile";
}
