import { redirect } from "next/navigation";

export default function DailyPlanPage() {
    // PENDING: backend — restore when adherence API is ready
    redirect("/patient/diet-chart");
}
