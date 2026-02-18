import { DietGenerator } from "@/components/features/DietGenerator";

export default async function DietGeneratorPage({ params }: { params: Promise<{ id: string }> }) {
    const { id } = await params;
    return <DietGenerator patientId={id} />;
}
