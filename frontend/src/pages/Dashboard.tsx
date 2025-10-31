import React from 'react';
import { useQuery } from 'react-query';
import { caseService } from '../services/api';
import { useAuth } from '../contexts/AuthContext';

export default function Dashboard() {
  const { user } = useAuth();
  const { data: cases, isLoading } = useQuery('cases', caseService.list);

  const stats = {
    totalCases: cases?.data?.length || 0,
    activeCases: cases?.data?.filter((c: any) => c.status !== 'closed').length || 0,
    urgentCases: cases?.data?.filter((c: any) => c.priority === 'high').length || 0,
  };

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-900 mb-8">
        Welcome back, {user?.first_name}!
      </h1>

      <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 mb-8">
        <StatCard title="Total Cases" value={stats.totalCases} color="blue" />
        <StatCard title="Active Cases" value={stats.activeCases} color="green" />
        <StatCard title="Urgent Cases" value={stats.urgentCases} color="red" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-semibold mb-4">Recent Cases</h2>
          {isLoading ? (
            <p>Loading...</p>
          ) : (
            <div className="space-y-3">
              {cases?.data?.slice(0, 5).map((case_: any) => (
                <div key={case_.id} className="flex justify-between items-center border-b pb-2">
                  <div>
                    <p className="font-medium">{case_.title}</p>
                    <p className="text-sm text-gray-500">{case_.case_number}</p>
                  </div>
                  <span className="px-2 py-1 text-xs rounded-full bg-blue-100 text-blue-800">
                    {case_.status}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white shadow rounded-lg p-6">
          <h2 className="text-lg font-semibold mb-4">AI Assistant</h2>
          <p className="text-gray-600 mb-4">
            Get AI-powered insights and recommendations for your cases
          </p>
          <button className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700">
            Open AI Assistant
          </button>
        </div>
      </div>
    </div>
  );
}

function StatCard({ title, value, color }: { title: string; value: number; color: string }) {
  const colors = {
    blue: 'bg-blue-500',
    green: 'bg-green-500',
    red: 'bg-red-500',
  };

  return (
    <div className="bg-white overflow-hidden shadow rounded-lg">
      <div className="p-5">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <div className={`${colors[color as keyof typeof colors]} rounded-md p-3`}>
              <svg className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd className="text-3xl font-semibold text-gray-900">{value}</dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );
}
