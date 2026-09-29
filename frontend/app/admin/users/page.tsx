'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/admin/AuthContext';
import { getUsers, getPatients, searchPatients } from '@/lib/admin/api';
import {
  Users,
  Search,
  ChevronRight,
  Loader,
  RefreshCw,
  AlertCircle,
} from 'lucide-react';

interface User {
  id: string;
  email: string;
  role: string;
  created_at: string;
  is_active?: boolean;
}

interface Patient {
  id: string;
  email: string;
  name: string;
  patient_code: string;
  created_at: string;
}

export default function UsersPage() {
  const [tab, setTab] = useState<'doctors' | 'patients'>('doctors');
  const [users, setUsers] = useState<User[]>([]);
  const [patients, setPatients] = useState<Patient[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const { user, isAdmin } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!user || !isAdmin) {
      router.push('/login');
      return;
    }

    loadUsers();
  }, [user, isAdmin, router, tab]);

  const loadUsers = async () => {
    setLoading(true);
    setError('');
    try {
      if (tab === 'doctors') {
        const data = await getUsers(0, 100);
        setUsers(data || []);
      } else {
        const data = await getPatients(0, 100);
        setPatients(data || []);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load users');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async () => {
    if (!search.trim()) {
      loadUsers();
      return;
    }

    setLoading(true);
    setError('');
    try {
      if (tab === 'patients') {
        const data = await searchPatients(search);
        setPatients(data || []);
      }
    } catch (err: any) {
      setError(err.message || 'Search failed');
    } finally {
      setLoading(false);
    }
  };

  if (!user || !isAdmin) {
    return null;
  }

  const doctorsList = users.filter((u) => u.role === 'doctor');
  const currentList = tab === 'doctors' ? doctorsList : patients;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-3xl font-bold text-black flex items-center gap-2">
          <Users className="w-8 h-8 text-[#1B7D3A]" />
          User Management
        </h1>
        <p className="text-[#4B5563] mt-1">Manage doctors and patients</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b border-[#E5E7EB]">
        {(['doctors', 'patients'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-3 font-medium text-sm border-b-2 transition ${
              tab === t
                ? 'border-[#1B7D3A] text-[#1B7D3A]'
                : 'border-transparent text-[#4B5563] hover:text-black'
            }`}
          >
            {t === 'doctors' ? 'Doctors' : 'Patients'}
            <span className="ml-2 text-xs bg-[#F3F4F6] px-2 py-1 rounded-full">
              {currentList.length}
            </span>
          </button>
        ))}
      </div>

      {/* Search Bar */}
      <div className="flex gap-2">
        <div className="flex-1 relative">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder={
              tab === 'doctors'
                ? 'Search doctors by email...'
                : 'Search patients by name or code...'
            }
            className="w-full pl-10 pr-4 py-2 border border-[#E5E7EB] rounded-lg focus:outline-none focus:ring-2 focus:ring-[#1B7D3A]"
          />
        </div>
        <button
          onClick={handleSearch}
          disabled={loading}
          className="btn-primary disabled:opacity-50"
        >
          {loading ? (
            <Loader className="w-4 h-4 animate-spin" />
          ) : (
            <Search className="w-4 h-4" />
          )}
        </button>
        <button
          onClick={loadUsers}
          disabled={loading}
          className="btn-secondary disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Error Alert */}
      {error && (
        <div className="bg-[#FEF2F2] border border-[#FCA5A5] rounded-lg p-4 flex gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div className="text-sm text-red-700">{error}</div>
        </div>
      )}

      {/* Users List */}
      <div className="card">
        {loading ? (
          <div className="card-body py-12 flex items-center justify-center">
            <Loader className="w-6 h-6 text-gray-400 animate-spin" />
            <p className="text-[#4B5563] ml-2">Loading...</p>
          </div>
        ) : currentList.length === 0 ? (
          <div className="card-body py-12 text-center">
            <p className="text-gray-500">
              {search ? 'No results found' : 'No users to display'}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="border-b border-[#E5E7EB] bg-[#F9FAFB]">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-semibold text-[#4B5563] uppercase tracking-wider">
                    {tab === 'doctors' ? 'Email' : 'Name'}
                  </th>
                  {tab === 'doctors' ? (
                    <th className="px-6 py-3 text-left text-xs font-semibold text-[#4B5563] uppercase tracking-wider">
                      Role
                    </th>
                  ) : (
                    <>
                      <th className="px-6 py-3 text-left text-xs font-semibold text-[#4B5563] uppercase tracking-wider">
                        Patient Code
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-semibold text-[#4B5563] uppercase tracking-wider">
                        Email
                      </th>
                    </>
                  )}
                  <th className="px-6 py-3 text-left text-xs font-semibold text-[#4B5563] uppercase tracking-wider">
                    Joined
                  </th>
                  <th className="px-6 py-3 text-right text-xs font-semibold text-[#4B5563] uppercase tracking-wider">
                    Actions
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {currentList.map((item) => {
                  const isDoctor = tab === 'doctors';
                  const dateStr = new Date(
                    isDoctor ? item.created_at : (item as any).created_at
                  ).toLocaleDateString();

                  return (
                    <tr key={item.id} className="hover:bg-[#F0FDF4] transition">
                      <td className="px-6 py-4 text-sm font-medium text-black">
                        {isDoctor ? item.email : (item as any).name}
                      </td>
                      {isDoctor ? (
                        <td className="px-6 py-4 text-sm text-[#4B5563]">
                          <span className="badge badge-info capitalize">
                            {(item as any).role}
                          </span>
                        </td>
                      ) : (
                        <>
                          <td className="px-6 py-4 text-sm text-[#4B5563]">
                            <code className="bg-[#F3F4F6] px-2 py-1 rounded text-xs font-mono">
                              {(item as any).patient_code}
                            </code>
                          </td>
                          <td className="px-6 py-4 text-sm text-[#4B5563]">
                            {item.email}
                          </td>
                        </>
                      )}
                      <td className="px-6 py-4 text-sm text-[#4B5563]">{dateStr}</td>
                      <td className="px-6 py-4 text-right">
                        <button className="text-[#1B7D3A] hover:text-[#1B7D3A]/80 transition">
                          <ChevronRight className="w-4 h-4" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Pagination Info */}
      <p className="text-sm text-[#4B5563] text-center">
        Showing {currentList.length} {tab} user{currentList.length !== 1 ? 's' : ''}
      </p>
    </div>
  );
}
