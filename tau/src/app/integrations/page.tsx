
'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { GitHubIntegration } from '@/components/integrations/GitHubIntegration';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { 
  CheckCircleIcon, 
  ExclamationCircleIcon,
  ClockIcon,
  PlusIcon,
  CodeBracketIcon,
  CircleStackIcon,
  CloudIcon,
  CubeIcon
} from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

type IntegrationType = 'sql' | 'mongodb' | 'mcp' | 'contextual';
type IntegrationStatus = 'active' | 'inactive' | 'error';

interface Integration {
  id?: string;
  _id?: string;
  name: string;
  type: IntegrationType;
  connection_string?: string;
  config: Record<string, any>;
  active: boolean;
  status: IntegrationStatus;
  created_at?: string;
  updated_at?: string;
  version?: string;
}

export default function IntegrationsPage() {
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [loading, setLoading] = useState(true);
  const [showAddModal, setShowAddModal] = useState(false);
  const [addType, setAddType] = useState<IntegrationType>('sql');
  const [addForm, setAddForm] = useState<Record<string, any>>({ name: '', config: {}, active: true });
  const [addError, setAddError] = useState<string | null>(null);

  // Fetch integrations from API
  useEffect(() => {
    setLoading(true);
    fetch('/api/integrations')
      .then(res => res.json())
      .then((data: Integration[]) => {
        setIntegrations(data.filter(i => i.type !== 'contextual'));
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);


  const getStatusIcon = (status: IntegrationStatus) => {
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


  // --- Add Integration Modal Logic ---
  const handleAddIntegration = async () => {
    setAddError(null);
    const payload: any = {
      name: addForm.name,
      type: addType,
      config: addForm.config,
      active: addForm.active,
      overwrite_if_exists: false
    };
    // Add type-specific config fields
    if (addType === 'sql' || addType === 'mongodb') {
      payload.config = {
        ...payload.config,
        connection_string: addForm.config.connection_string || '',
        database_name: addForm.config.database_name || '',
        collection_names: addForm.config.collection_names || [],
        config_type: addType
      };
    } else if (addType === 'mcp') {
      payload.config = {
        ...payload.config,
        command: addForm.config.command || '',
        args: addForm.config.args || [],
        env: addForm.config.env || {},
      };
    }
    // Parse fields for correct types
    if (addType === 'sql' || addType === 'mongodb') {
      // Parse collection_names as array
      if (typeof payload.config.collection_names === 'string') {
        payload.config.collection_names = payload.config.collection_names
          .split(',')
          .map((s: string) => s.trim())
          .filter((s: string) => s.length > 0);
      }
    } else if (addType === 'mcp') {
      // Parse args as array
      if (typeof payload.config.args === 'string') {
        payload.config.args = payload.config.args
          .split(',')
          .map((s: string) => s.trim())
          .filter((s: string) => s.length > 0);
      }
      // Parse env as JSON
      if (typeof payload.config.env === 'string' && payload.config.env.trim()) {
        try {
          payload.config.env = JSON.parse(payload.config.env);
        } catch {
          setAddError('Env must be valid JSON');
          return;
        }
      }
    }
    try {
      const res = await fetch('/api/integrations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (!res.ok) throw new Error(await res.text());
      setShowAddModal(false);
      setAddForm({ name: '', config: {}, active: true });
      setAddType('sql');
      // Refresh list
      setLoading(true);
      fetch('/api/integrations')
        .then(res => res.json())
        .then((data: Integration[]) => {
          setIntegrations(data.filter(i => i.type !== 'contextual'));
          setLoading(false);
        });
      toast.success('Integration added!');
    } catch (e: any) {
      setAddError(e.message || 'Failed to add integration');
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
            <Button onClick={() => setShowAddModal(true)} variant="default" size="sm">
              <PlusIcon className="h-4 w-4 mr-1" /> Add Integration
            </Button>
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
                    <div className="text-xs text-gray-500 mb-2">Created: {integration.created_at ? new Date(integration.created_at).toLocaleString() : '-'}</div>
                    <div className="text-xs text-gray-500 mb-2">Updated: {integration.updated_at ? new Date(integration.updated_at).toLocaleString() : '-'}</div>
                    <div className="text-xs text-gray-500">Active: {integration.active ? 'Yes' : 'No'}</div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </motion.div>

        {/* Add Integration Modal */}
        {showAddModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-40">
            <div className="bg-white dark:bg-gray-900 rounded-lg shadow-lg p-6 w-full max-w-md relative">
              <button className="absolute top-2 right-2 text-gray-400 hover:text-gray-600" onClick={() => setShowAddModal(false)}>&times;</button>
              <h3 className="text-lg font-semibold mb-2">Add Integration</h3>
              <div className="mb-4">
                <label className="block text-sm font-medium mb-1">Type</label>
                <select value={addType} onChange={e => setAddType(e.target.value as IntegrationType)} className="w-full border rounded p-2">
                  <option value="sql">SQL</option>
                  <option value="mongodb">MongoDB</option>
                  <option value="mcp">MCP</option>
                </select>
              </div>
              <div className="mb-4">
                <label className="block text-sm font-medium mb-1">Name</label>
                <input type="text" className="w-full border rounded p-2" value={addForm.name} onChange={e => setAddForm(f => ({ ...f, name: e.target.value }))} />
              </div>
              {/* Type-specific fields */}
              {(addType === 'sql' || addType === 'mongodb') && (
                <>
                  <div className="mb-2">
                    <label className="block text-xs font-medium mb-1">Connection String</label>
                    <input type="text" className="w-full border rounded p-2" value={addForm.config.connection_string || ''} onChange={e => setAddForm(f => ({ ...f, config: { ...f.config, connection_string: e.target.value } }))} />
                  </div>
                  <div className="mb-2">
                    <label className="block text-xs font-medium mb-1">Database Name</label>
                    <input type="text" className="w-full border rounded p-2" value={addForm.config.database_name || ''} onChange={e => setAddForm(f => ({ ...f, config: { ...f.config, database_name: e.target.value } }))} />
                  </div>
                  <div className="mb-2">
                    <label className="block text-xs font-medium mb-1">Collections (comma separated)</label>
                    <input type="text" className="w-full border rounded p-2" value={addForm.config.collection_names || ''} onChange={e => setAddForm(f => ({ ...f, config: { ...f.config, collection_names: e.target.value } }))} />
                  </div>
                </>
              )}
              {addType === 'mcp' && (
                <>
                  <div className="mb-2">
                    <label className="block text-xs font-medium mb-1">Command</label>
                    <input type="text" className="w-full border rounded p-2" value={addForm.config.command || ''} onChange={e => setAddForm(f => ({ ...f, config: { ...f.config, command: e.target.value } }))} />
                  </div>
                  <div className="mb-2">
                    <label className="block text-xs font-medium mb-1">Args (comma separated)</label>
                    <input type="text" className="w-full border rounded p-2" value={addForm.config.args || ''} onChange={e => setAddForm(f => ({ ...f, config: { ...f.config, args: e.target.value } }))} />
                  </div>
                  <div className="mb-2">
                    <label className="block text-xs font-medium mb-1">Env (JSON)</label>
                    <input type="text" className="w-full border rounded p-2" value={addForm.config.env || ''} onChange={e => setAddForm(f => ({ ...f, config: { ...f.config, env: e.target.value } }))} />
                  </div>
                </>
              )}
              <div className="mb-4">
                <label className="block text-sm font-medium mb-1">Active</label>
                <input type="checkbox" checked={addForm.active} onChange={e => setAddForm(f => ({ ...f, active: e.target.checked }))} />
              </div>
              {addError && <div className="text-red-500 text-sm mb-2">{addError}</div>}
              <Button onClick={handleAddIntegration} variant="default" className="w-full">Add</Button>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
