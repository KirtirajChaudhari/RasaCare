import { Suspense } from "react";
import { DietChartPage } from "@/components/patient/DietChartPage";

export default function PatientDietChartRoute() {
    return (
        <Suspense fallback={<div className="p-8 text-center text-gray-500">Loading diet chart...</div>}>
            <DietChartPage />
        </Suspense>
    );
}
