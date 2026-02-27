import { DietVersionHistory } from "@/components/features/DietVersionHistory";

export default async function DietVersionHistoryPage({ params }: { params: Promise<{ id: string }> }) {
    const { id } = await params;
    return <DietVersionHistory patientId={id} />;
}
