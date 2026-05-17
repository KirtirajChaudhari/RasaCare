import { redirect } from "next/navigation";

export default function LogPage() {
    // PENDING: backend — restore when adherence API is ready
    redirect("/patient/diet-chart");
}
