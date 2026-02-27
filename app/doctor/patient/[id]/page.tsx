import { PatientProfile } from "@/components/features/PatientProfile";

interface PatientPageProps {
    params: Promise<{ id: string }> | { id: string };
    searchParams?: Promise<{ view?: string }> | { view?: string };
}

export default async function PatientPage({ params, searchParams }: PatientPageProps) {
    const resolvedParams = params instanceof Promise ? await params : params;
    const resolvedSearchParams = searchParams instanceof Promise ? await searchParams : searchParams;
    const view = resolvedSearchParams?.view === "prakriti" ? "prakriti" : "profile";
    return <PatientProfile id={resolvedParams.id} view={view} />;
}
