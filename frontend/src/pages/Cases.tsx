import React, { useState } from 'react';
import { useQuery } from 'react-query';
import { Link } from 'react-router-dom';
import { caseService } from '../services/api';

export default function Cases() {
  const { data: cases, isLoading, error } = useQuery('cases', caseService.list);
  const [filter, setFilter] = useState('all');

  const filteredCases = cases?.data?.filter((c: any) =>
    filter === 'all' || c.status === filter
  ) || [];

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900">Cases</h1>
        <Link
          to="/cases/new"
          className="bg-indigo-600 text-white px-4 py-2 rounded hover:bg-indigo-700"
        >
          New Case
        </Link>
      </div>

      <div className="mb-4 flex space-x-2">
        {['all', 'intake', 'investigation', 'litigation', 'settlement', 'closed'].map((status) => (
          <button
            key={status}
            onClick={() => setFilter(status)}
            className={`px-4 py-2 rounded ${
              filter === status
                ? 'bg-indigo-600 text-white'
                : 'bg-white text-gray-700 border border-gray-300'
            }`}
          >
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="text-center py-12">Loading cases...</div>
      ) : error ? (
        <div className="text-center py-12 text-red-600">Error loading cases</div>
      ) : (
        <div className="bg-white shadow overflow-hidden sm:rounded-md">
          <ul className="divide-y divide-gray-200">
            {filteredCases.map((case_: any) => (
              <li key={case_.id}>
                <Link
                  to={`/cases/${case_.id}`}
                  className="block hover:bg-gray-50 px-4 py-4"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <p className="text-lg font-medium text-indigo-600 truncate">
                          {case_.title}
                        </p>
                        <div className="ml-2 flex-shrink-0">
                          <span className={`px-2 inline-flex text-xs leading-5 font-semibold rounded-full ${
                            case_.status === 'closed' ? 'bg-gray-100 text-gray-800' :
                            case_.status === 'settlement' ? 'bg-green-100 text-green-800' :
                            'bg-blue-100 text-blue-800'
                          }`}>
                            {case_.status}
                          </span>
                        </div>
                      </div>
                      <div className="mt-2 sm:flex sm:justify-between">
                        <div className="sm:flex">
                          <p className="flex items-center text-sm text-gray-500">
                            Case #: {case_.case_number}
                          </p>
                          <p className="mt-2 flex items-center text-sm text-gray-500 sm:mt-0 sm:ml-6">
                            Type: {case_.case_type?.replace('_', ' ')}
                          </p>
                        </div>
                        <div className="mt-2 flex items-center text-sm text-gray-500 sm:mt-0">
                          <p>Incident: {new Date(case_.incident_date).toLocaleDateString()}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
