'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { ThemeToggle } from '@/components/ui/theme-toggle';
import { 
  CogIcon,
  BellIcon,
  ShieldCheckIcon,
  ServerIcon,
  DocumentTextIcon,
  ChartBarIcon,
  GlobeAltIcon,
  KeyIcon,
  ExclamationTriangleIcon,
  CheckCircleIcon,
  DatabaseIcon
} from '@heroicons/react/24/outline';
import toast from 'react-hot-toast';

interface SystemSettings {
  maxFileSize: number;
  chunkSize: number;
  chunkOverlap: number;
  maxRetries: number;
  timeout: number;
  enableContextual: boolean;
  enableReranking: boolean;
  enableLogging: boolean;
  enableNotifications: boolean;
}

interface ApiSettings {
  baseUrl: string;
  timeout: number;
  retries: number;
  enableCaching: boolean;
}

interface VectorDatabaseSettings {
  persistDirectory: string;
  collectionName: string;
  embeddingModel: string;
  enableMetadataFiltering: boolean;
  enableSimilaritySearch: boolean;
  maxResults: number;
  similarityThreshold: number;
  enableHybridSearch: boolean;
  bm25Weight: number;
  vectorWeight: number;
}

export default function SettingsPage() {
  const [activeTab, setActiveTab] = useState('general');
  const [hasChanges, setHasChanges] = useState(false);

  const [systemSettings, setSystemSettings] = useState<SystemSettings>({
    maxFileSize: 50,
    chunkSize: 800,
    chunkOverlap: 100,
    maxRetries: 3,
    timeout: 30000,
    enableContextual: true,
    enableReranking: true,
    enableLogging: true,
    enableNotifications: true
  });

  const [apiSettings, setApiSettings] = useState<ApiSettings>({
    baseUrl: 'http://localhost:8000',
    timeout: 30000,
    retries: 3,
    enableCaching: true
  });

  const [vectorSettings, setVectorSettings] = useState<VectorDatabaseSettings>({
    persistDirectory: './data/chroma_db_contextual',
    collectionName: 'tau_rag_documents',
    embeddingModel: 'text-embedding-ada-002',
    enableMetadataFiltering: true,
    enableSimilaritySearch: true,
    maxResults: 20,
    similarityThreshold: 0.7,
    enableHybridSearch: true,
    bm25Weight: 0.3,
    vectorWeight: 0.7
  });

  const handleSave = () => {
    setHasChanges(false);
    toast.success('Settings saved successfully');
  };

  const handleReset = () => {
    setHasChanges(false);
    toast.info('Settings reset to defaults');
  };

  const updateSystemSetting = (key: keyof SystemSettings, value: any) => {
    setSystemSettings(prev => ({ ...prev, [key]: value }));
    setHasChanges(true);
  };

  const updateApiSetting = (key: keyof ApiSettings, value: any) => {
    setApiSettings(prev => ({ ...prev, [key]: value }));
    setHasChanges(true);
  };

  const updateVectorSetting = (key: keyof VectorDatabaseSettings, value: any) => {
    setVectorSettings(prev => ({ ...prev, [key]: value }));
    setHasChanges(true);
  };

  const cardVariants = {
    hidden: { opacity: 0, y: 20 },
    visible: (i: number) => ({
      opacity: 1,
      y: 0,
      transition: {
        delay: i * 0.1,
        duration: 0.5,
        ease: "easeOut"
      }
    })
  };

  const tabs = [
    { id: 'general', name: 'General', icon: CogIcon },
    { id: 'indexing', name: 'Indexing', icon: DocumentTextIcon },
    { id: 'vector', name: 'Vector DB', icon: DatabaseIcon },
    { id: 'api', name: 'API', icon: ServerIcon },
    { id: 'notifications', name: 'Notifications', icon: BellIcon },
    { id: 'security', name: 'Security', icon: ShieldCheckIcon }
  ];

  return (
    <DashboardLayout>
      <div className="p-6 space-y-6">
        {/* Header */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col sm:flex-row sm:items-center sm:justify-between"
        >
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">System Settings</h1>
            <p className="text-gray-600 dark:text-gray-400">Configure TAU system preferences and behavior</p>
          </div>
          
          {hasChanges && (
            <div className="mt-4 sm:mt-0 flex space-x-2">
              <Button onClick={handleSave} className="bg-green-600 hover:bg-green-700">
                Save Changes
              </Button>
              <Button onClick={handleReset} variant="outline">
                Reset
              </Button>
            </div>
          )}
        </motion.div>

        {/* Settings Navigation */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.1 }}
        >
          <div className="flex space-x-1 bg-gray-100 dark:bg-gray-800 p-1 rounded-lg overflow-x-auto">
            {tabs.map((tab) => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center space-x-2 px-4 py-2 rounded-md text-sm font-medium transition-colors whitespace-nowrap ${
                    activeTab === tab.id
                      ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white shadow'
                      : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  <span>{tab.name}</span>
                </button>
              );
            })}
          </div>
        </motion.div>

        {/* Settings Content */}
        <div className="grid grid-cols-1 gap-6">
          {/* General Settings */}
          {activeTab === 'general' && (
            <motion.div
              custom={0}
              initial="hidden"
              animate="visible"
              variants={cardVariants}
            >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <CogIcon className="h-5 w-5" />
                    <span>General Settings</span>
                  </CardTitle>
                  <CardDescription>
                    Basic system configuration and preferences
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-4">
                      <div>
                        <Label className="text-base font-medium">Theme</Label>
                        <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">Choose your preferred theme</p>
                        <div className="flex items-center space-x-2">
                          <ThemeToggle />
                          <span className="text-sm text-gray-600 dark:text-gray-400">Toggle between light and dark mode</span>
                        </div>
                      </div>

                      <div>
                        <Label className="text-base font-medium">System Status</Label>
                        <div className="mt-2 flex items-center space-x-2">
                          <Badge variant="default" className="bg-green-100 text-green-800">
                            <CheckCircleIcon className="h-3 w-3 mr-1" />
                            Online
                          </Badge>
                          <span className="text-sm text-gray-600 dark:text-gray-400">All systems operational</span>
                        </div>
                      </div>
                    </div>

                    <div className="space-y-4">
                      <div>
                        <Label className="text-base font-medium">Language & Region</Label>
                        <p className="text-sm text-gray-600 dark:text-gray-400 mb-2">System language and locale settings</p>
                        <div className="flex items-center space-x-2">
                          <GlobeAltIcon className="h-4 w-4 text-gray-500" />
                          <span className="text-sm">English (United States)</span>
                        </div>
                      </div>

                      <div>
                        <Label className="text-base font-medium">Version</Label>
                        <p className="text-sm text-gray-600 dark:text-gray-400">TAU System v1.0.0</p>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* Indexing Settings */}
          {activeTab === 'indexing' && (
            <motion.div
              custom={0}
              initial="hidden"
              animate="visible"
              variants={cardVariants}
              className="space-y-6"
            >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <DocumentTextIcon className="h-5 w-5" />
                    <span>Document Processing</span>
                  </CardTitle>
                  <CardDescription>
                    Configure how documents are processed and indexed
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <Label htmlFor="maxFileSize">Max File Size (MB)</Label>
                      <Input
                        id="maxFileSize"
                        type="number"
                        value={systemSettings.maxFileSize}
                        onChange={(e) => updateSystemSetting('maxFileSize', parseInt(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="chunkSize">Chunk Size (characters)</Label>
                      <Input
                        id="chunkSize"
                        type="number"
                        value={systemSettings.chunkSize}
                        onChange={(e) => updateSystemSetting('chunkSize', parseInt(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="chunkOverlap">Chunk Overlap (characters)</Label>
                      <Input
                        id="chunkOverlap"
                        type="number"
                        value={systemSettings.chunkOverlap}
                        onChange={(e) => updateSystemSetting('chunkOverlap', parseInt(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="maxRetries">Max Retries</Label>
                      <Input
                        id="maxRetries"
                        type="number"
                        value={systemSettings.maxRetries}
                        onChange={(e) => updateSystemSetting('maxRetries', parseInt(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                    </div>
                  </div>

                  <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                    <h4 className="font-medium mb-4">Advanced Features</h4>
                    <div className="space-y-4">
                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          checked={systemSettings.enableContextual}
                          onChange={(e) => updateSystemSetting('enableContextual', e.target.checked)}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span>Enable Contextual RAG</span>
                        <Badge variant="secondary" className="ml-2 text-xs">+6% accuracy</Badge>
                      </label>

                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          checked={systemSettings.enableReranking}
                          onChange={(e) => updateSystemSetting('enableReranking', e.target.checked)}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span>Enable Hybrid Reranking</span>
                        <Badge variant="secondary" className="ml-2 text-xs">Best accuracy</Badge>
                      </label>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* Vector Database Settings */}
          {activeTab === 'vector' && (
            <motion.div
              custom={0}
              initial="hidden"
              animate="visible"
              variants={cardVariants}
              className="space-y-6"
            >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <DatabaseIcon className="h-5 w-5" />
                    <span>Vector Database Configuration</span>
                  </CardTitle>
                  <CardDescription>
                    Configure ChromaDB and BM25 storage settings
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <Label htmlFor="persistDirectory">Persist Directory</Label>
                      <Input
                        id="persistDirectory"
                        value={vectorSettings.persistDirectory}
                        onChange={(e) => updateVectorSetting('persistDirectory', e.target.value)}
                        className="bg-gray-50 dark:bg-gray-800"
                        placeholder="./data/chroma_db_contextual"
                      />
                      <p className="text-xs text-gray-500">Directory where vector databases are stored</p>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="collectionName">Collection Name</Label>
                      <Input
                        id="collectionName"
                        value={vectorSettings.collectionName}
                        onChange={(e) => updateVectorSetting('collectionName', e.target.value)}
                        className="bg-gray-50 dark:bg-gray-800"
                        placeholder="tau_rag_documents"
                      />
                      <p className="text-xs text-gray-500">ChromaDB collection name</p>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="embeddingModel">Embedding Model</Label>
                      <Input
                        id="embeddingModel"
                        value={vectorSettings.embeddingModel}
                        onChange={(e) => updateVectorSetting('embeddingModel', e.target.value)}
                        className="bg-gray-50 dark:bg-gray-800"
                        placeholder="text-embedding-ada-002"
                      />
                      <p className="text-xs text-gray-500">OpenAI embedding model to use</p>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="maxResults">Max Results</Label>
                      <Input
                        id="maxResults"
                        type="number"
                        value={vectorSettings.maxResults}
                        onChange={(e) => updateVectorSetting('maxResults', parseInt(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                      <p className="text-xs text-gray-500">Maximum results to return from search</p>
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="similarityThreshold">Similarity Threshold</Label>
                      <Input
                        id="similarityThreshold"
                        type="number"
                        step="0.1"
                        min="0"
                        max="1"
                        value={vectorSettings.similarityThreshold}
                        onChange={(e) => updateVectorSetting('similarityThreshold', parseFloat(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                      <p className="text-xs text-gray-500">Minimum similarity score (0.0 - 1.0)</p>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                    <h4 className="font-medium mb-4">Search Configuration</h4>
                    <div className="space-y-4">
                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          checked={vectorSettings.enableMetadataFiltering}
                          onChange={(e) => updateVectorSetting('enableMetadataFiltering', e.target.checked)}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span>Enable Metadata Filtering</span>
                      </label>

                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          checked={vectorSettings.enableSimilaritySearch}
                          onChange={(e) => updateVectorSetting('enableSimilaritySearch', e.target.checked)}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span>Enable Similarity Search</span>
                      </label>

                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          checked={vectorSettings.enableHybridSearch}
                          onChange={(e) => updateVectorSetting('enableHybridSearch', e.target.checked)}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span>Enable Hybrid Search (ChromaDB + BM25)</span>
                      </label>
                    </div>
                  </div>

                  {vectorSettings.enableHybridSearch && (
                    <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                      <h4 className="font-medium mb-4">Hybrid Search Weights</h4>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        <div className="space-y-2">
                          <Label htmlFor="bm25Weight">BM25 Weight</Label>
                          <Input
                            id="bm25Weight"
                            type="number"
                            step="0.1"
                            min="0"
                            max="1"
                            value={vectorSettings.bm25Weight}
                            onChange={(e) => updateVectorSetting('bm25Weight', parseFloat(e.target.value))}
                            className="bg-gray-50 dark:bg-gray-800"
                          />
                          <p className="text-xs text-gray-500">Weight for BM25 results (0.0 - 1.0)</p>
                        </div>

                        <div className="space-y-2">
                          <Label htmlFor="vectorWeight">Vector Weight</Label>
                          <Input
                            id="vectorWeight"
                            type="number"
                            step="0.1"
                            min="0"
                            max="1"
                            value={vectorSettings.vectorWeight}
                            onChange={(e) => updateVectorSetting('vectorWeight', parseFloat(e.target.value))}
                            className="bg-gray-50 dark:bg-gray-800"
                          />
                          <p className="text-xs text-gray-500">Weight for vector search results (0.0 - 1.0)</p>
                        </div>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* API Settings */}
          {activeTab === 'api' && (
            <motion.div
              custom={0}
              initial="hidden"
              animate="visible"
              variants={cardVariants}
            >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <ServerIcon className="h-5 w-5" />
                    <span>API Configuration</span>
                  </CardTitle>
                  <CardDescription>
                    Configure API endpoints and connection settings
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <Label htmlFor="baseUrl">API Base URL</Label>
                      <Input
                        id="baseUrl"
                        value={apiSettings.baseUrl}
                        onChange={(e) => updateApiSetting('baseUrl', e.target.value)}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="apiTimeout">Request Timeout (ms)</Label>
                      <Input
                        id="apiTimeout"
                        type="number"
                        value={apiSettings.timeout}
                        onChange={(e) => updateApiSetting('timeout', parseInt(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="apiRetries">Max Retries</Label>
                      <Input
                        id="apiRetries"
                        type="number"
                        value={apiSettings.retries}
                        onChange={(e) => updateApiSetting('retries', parseInt(e.target.value))}
                        className="bg-gray-50 dark:bg-gray-800"
                      />
                    </div>
                  </div>

                  <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                    <label className="flex items-center space-x-2">
                      <input
                        type="checkbox"
                        checked={apiSettings.enableCaching}
                        onChange={(e) => updateApiSetting('enableCaching', e.target.checked)}
                        className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      <span>Enable Response Caching</span>
                    </label>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* Notifications */}
          {activeTab === 'notifications' && (
            <motion.div
              custom={0}
              initial="hidden"
              animate="visible"
              variants={cardVariants}
            >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <BellIcon className="h-5 w-5" />
                    <span>Notification Preferences</span>
                  </CardTitle>
                  <CardDescription>
                    Manage how and when you receive notifications
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="space-y-4">
                    <label className="flex items-center space-x-2">
                      <input
                        type="checkbox"
                        checked={systemSettings.enableNotifications}
                        onChange={(e) => updateSystemSetting('enableNotifications', e.target.checked)}
                        className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      <span>Enable System Notifications</span>
                    </label>

                    <div className="pl-6 space-y-2">
                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          disabled={!systemSettings.enableNotifications}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span className={!systemSettings.enableNotifications ? 'text-gray-400' : ''}>
                          Indexing completion
                        </span>
                      </label>

                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          disabled={!systemSettings.enableNotifications}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span className={!systemSettings.enableNotifications ? 'text-gray-400' : ''}>
                          System errors
                        </span>
                      </label>

                      <label className="flex items-center space-x-2">
                        <input
                          type="checkbox"
                          disabled={!systemSettings.enableNotifications}
                          className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                        />
                        <span className={!systemSettings.enableNotifications ? 'text-gray-400' : ''}>
                          Agent status changes
                        </span>
                      </label>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* Security */}
          {activeTab === 'security' && (
            <motion.div
              custom={0}
              initial="hidden"
              animate="visible"
              variants={cardVariants}
            >
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center space-x-2">
                    <ShieldCheckIcon className="h-5 w-5" />
                    <span>Security Settings</span>
                  </CardTitle>
                  <CardDescription>
                    Configure security preferences and logging
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-6">
                  <div className="space-y-4">
                    <label className="flex items-center space-x-2">
                      <input
                        type="checkbox"
                        checked={systemSettings.enableLogging}
                        onChange={(e) => updateSystemSetting('enableLogging', e.target.checked)}
                        className="rounded border-gray-300 text-indigo-600 focus:ring-indigo-500"
                      />
                      <span>Enable System Logging</span>
                    </label>

                    <div className="p-4 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg border border-yellow-200 dark:border-yellow-800">
                      <div className="flex items-start space-x-2">
                        <ExclamationTriangleIcon className="h-5 w-5 text-yellow-600 dark:text-yellow-400 mt-0.5" />
                        <div>
                          <h4 className="text-sm font-medium text-yellow-800 dark:text-yellow-200">
                            Security Notice
                          </h4>
                          <p className="text-sm text-yellow-700 dark:text-yellow-300 mt-1">
                            This is a development environment. In production, ensure proper authentication, 
                            HTTPS connections, and regular security updates.
                          </p>
                        </div>
                      </div>
                    </div>

                    <div className="pt-4 border-t border-gray-200 dark:border-gray-700">
                      <Button variant="outline" className="flex items-center space-x-2">
                        <KeyIcon className="h-4 w-4" />
                        <span>Generate API Keys</span>
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}