import { PatientProfile } from "@/components/features/PatientProfile";

interface PatientPageProps {
    params: Promise<{ id: string }> | { id: string };
}

export default async function PatientPage({ params }: PatientPageProps) {
    const resolvedParams = params instanceof Promise ? await params : params;
    return <PatientProfile id={resolvedParams.id} />;
}
