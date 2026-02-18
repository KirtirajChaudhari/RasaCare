"use client";

import { useEffect, useState } from "react";
import { Search } from "lucide-react";

import { api, Herb } from "@/lib/api";

export function HerbsExplorer() {
    const [search, setSearch] = useState("");
    const [herbs, setHerbs] = useState<Herb[]>([]);
    const [selectedHerbId, setSelectedHerbId] = useState<string | null>(null);
    const [selectedHerb, setSelectedHerb] = useState<Herb | null>(null);
    const [loading, setLoading] = useState(true);
    const [detailLoading, setDetailLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        let active = true;
        const timer = setTimeout(async () => {
            setLoading(true);
            setError(null);
            try {
                const data = search.trim()
                    ? await api.searchHerbs(search.trim())
                    : await api.getHerbs();
                if (active) {
                    setHerbs(data);
                }
            } catch (err) {
                if (active) {
                    setError(err instanceof Error ? err.message : "Failed to load herbs");
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }, 300);

        return () => {
            active = false;
            clearTimeout(timer);
        };
    }, [search]);

    const openDetailsPopup = async (id: string) => {
        setSelectedHerbId(id);
        setSelectedHerb(null);
        setDetailLoading(true);
        setError(null);
        try {
            const herb = await api.getHerb(id);
            setSelectedHerb(herb);
        } catch (err) {
            setError(err instanceof Error ? err.message : "Failed to load herb details");
            setSelectedHerbId(null);
        } finally {
            setDetailLoading(false);
        }
    };

    const closeDetailsPopup = () => {
        setSelectedHerbId(null);
        setSelectedHerb(null);
    };

    const joinValues = (values: string[]) => (values.length ? values.join(", ") : "-");

    return (
        <div className="space-y-6">
            <h1 className="text-2xl font-bold text-gray-900">Herbs Explorer</h1>

            <div className="bg-white p-4 rounded-xl shadow-sm border border-gray-200 flex flex-col md:flex-row gap-4 justify-between">
                <div className="relative flex-1 max-w-md">
                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" size={20} />
                    <input
                        type="text"
                        placeholder="Search herbs..."
                        className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-green-500"
                        value={search}
                        onChange={(e) => setSearch(e.target.value)}
                    />
                </div>
            </div>

            {error && <div className="text-sm text-red-600">{error}</div>}

            {loading ? (
                <div className="text-sm text-gray-600">Loading herbs...</div>
            ) : herbs.length === 0 ? (
                <div className="text-sm text-gray-600">No herbs found.</div>
            ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {herbs.map((herb) => (
                        <button
                            key={herb.id}
                            type="button"
                            onClick={() => openDetailsPopup(herb.id)}
                            className="text-left bg-white p-6 rounded-xl shadow-sm border border-gray-200 hover:shadow-md transition"
                        >
                            <h3 className="text-xl font-bold text-green-800 mb-2">{herb.name}</h3>
                            <p className="text-sm text-gray-700 mb-3 line-clamp-3">{herb.preview || "-"}</p>
                            <div className="space-y-2 text-sm">
                                <div className="flex justify-between gap-2">
                                    <span className="text-gray-500">Rasa:</span>
                                    <span className="font-medium text-gray-900 text-right">{joinValues(herb.rasa)}</span>
                                </div>
                                <div className="flex justify-between gap-2">
                                    <span className="text-gray-500">Virya:</span>
                                    <span className="font-medium text-gray-900 text-right">{herb.virya || "-"}</span>
                                </div>
                            </div>
                        </button>
                    ))}
                </div>
            )}

            {selectedHerbId && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
                    <div className="w-full max-w-2xl max-h-[85vh] overflow-y-auto bg-white rounded-xl shadow-sm border border-gray-200 p-6 space-y-3">
                        <div className="flex items-center justify-between gap-4">
                            <h2 className="text-xl font-bold text-gray-900">
                                {selectedHerb?.name || "Herb details"}
                            </h2>
                            <button
                                type="button"
                                onClick={closeDetailsPopup}
                                className="text-sm text-gray-600 hover:text-gray-900"
                            >
                                Close
                            </button>
                        </div>

                        {detailLoading ? (
                            <div className="text-sm text-gray-600">Loading details...</div>
                        ) : selectedHerb ? (
                            <>
                                <p className="text-sm text-gray-700">{selectedHerb.preview || "-"}</p>
                                {selectedHerb.link ? (
                                    <a href={selectedHerb.link} target="_blank" rel="noreferrer" className="text-sm text-green-700 hover:underline break-all">
                                        {selectedHerb.link}
                                    </a>
                                ) : (
                                    <p className="text-sm text-gray-700">-</p>
                                )}
                                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                                    <p><span className="text-gray-500">Rasa:</span> {joinValues(selectedHerb.rasa)}</p>
                                    <p><span className="text-gray-500">Guna:</span> {joinValues(selectedHerb.guna)}</p>
                                    <p><span className="text-gray-500">Virya:</span> {selectedHerb.virya || "-"}</p>
                                    <p><span className="text-gray-500">Vipaka:</span> {selectedHerb.vipaka || "-"}</p>
                                    <p><span className="text-gray-500">Pacify:</span> {joinValues(selectedHerb.pacify)}</p>
                                    <p><span className="text-gray-500">Aggravate:</span> {joinValues(selectedHerb.aggravate)}</p>
                                    <p><span className="text-gray-500">Tridosha:</span> {selectedHerb.tridosha ? "Yes" : "No"}</p>
                                    <p><span className="text-gray-500">Prabhav:</span> {joinValues(selectedHerb.prabhav)}</p>
                                </div>
                            </>
                        ) : (
                            <div className="text-sm text-gray-600">No details available.</div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}
