'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { 
  CheckCircleIcon, 
  ExclamationCircleIcon,
  ClockIcon,
} from '@heroicons/react/24/outline';
import { fetchIntegrations } from '@/lib/api-client';
import type { Integration } from '@/app/integrations/models/integrationTypes';

export default function IntegrationsPage() {
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [loading, setLoading] = useState(true);

  // Fetch integrations from API
  useEffect(() => {
    setLoading(true);
    fetchIntegrations()
      .then((data) => {
        setIntegrations(data);
      })
      .catch((error) => {
        console.error('Failed to fetch integrations:', error);
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);


  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active':
        return <CheckCircleIcon className="h-5 w-5 text-green-500" />;
      case 'inactive':
        return <ClockIcon className="h-5 w-5 text-yellow-500" />;
      case 'error':
      default:
        return <ExclamationCircleIcon className="h-5 w-5 text-red-500" />;
    }
  };

  return (
    <DashboardLayout>
      <div className="p-6 space-y-6">
        <motion.div initial={{ opacity: 0, y: -20 }} animate={{ opacity: 1, y: 0 }}>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Integrations</h1>
          <p className="text-gray-600 dark:text-gray-400">Manage your integrations with databases and MCP servers. Contextual integrations are hidden.</p>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-semibold">Available Integrations</h2>
          </div>
          {loading ? (
            <div className="text-center text-gray-500">Loading integrations...</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {integrations.length === 0 && <div className="col-span-full text-gray-400">No integrations found.</div>}
              {integrations.map((integration) => (
                <Card key={integration.id || integration._id}>
                  <CardHeader className="flex flex-row items-center justify-between">
                    <div>
                      <CardTitle>{integration.name}</CardTitle>
                      <CardDescription className="capitalize">{integration.type}</CardDescription>
                    </div>
                    <div>{getStatusIcon(integration.status)}</div>
                  </CardHeader>
                  <CardContent>
                    <div className="text-xs text-gray-500">Active: {integration.active ? 'Yes' : 'No'}</div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </motion.div>
      </div>
    </DashboardLayout>
  );
}
