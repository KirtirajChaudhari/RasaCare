import { PatientProfile } from "@/components/features/PatientProfile";
import { PatientDetail } from "@/components/features/PatientDetail";

interface PatientPageProps {
    params: Promise<{ id: string }> | { id: string };
    searchParams?: Promise<{ view?: string }> | { view?: string };
}

export default async function PatientPage({ params, searchParams }: PatientPageProps) {
    const resolvedParams = params instanceof Promise ? await params : params;
    const resolvedSearchParams = searchParams instanceof Promise ? await searchParams : searchParams;
    const view = resolvedSearchParams?.view;

    if (view === "prakriti") {
        return <PatientProfile id={resolvedParams.id} view="prakriti" />;
    }

    return <PatientDetail id={resolvedParams.id} />;
}
